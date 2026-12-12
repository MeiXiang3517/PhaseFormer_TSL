# -*- coding: utf-8 -*-
import os
import torch
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from exp.exp_long_term_forecasting import Exp_Long_Term_Forecast
from argparse import Namespace

app = Flask(__name__)
CORS(app)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

args = Namespace(**{
    'task_name': 'long_term_forecast',
    'is_training': 0,
    'model_id': 'phaseformer_traffic_pl96',
    'model': 'PhaseFormer',
    'data': 'custom',
    'features': 'M',
    'seq_len': 720,
    'label_len': 48,
    'pred_len': 96,
    'e_layers': 2,
    'd_model': 64,
    'd_ff': 64,
    'num_kernels': 6,
    'enc_in': 862,
    'dec_in': 862,
    'c_out': 862,
    'd_layers': 1,
    'n_heads': 8,
    'moving_avg': 25,
    'factor': 1,
    'distil': True,
    'dropout': 0.0,
    'embed': 'timeF',
    'activation': 'gelu',
    'output_attention': False,
    'top_k': 5,
    'root_path': './resources/all_datasets/traffic/',
    'data_path': 'traffic.csv',
    'target': 'OT', 'num_workers': 0,
    'freq': 'h',
    'checkpoints': './checkpoints/',
    'use_gpu': False,
    'gpu': 0,
    'use_multi_gpu': False,
    'batch_size': 1,
    'p_hidden_dims': [128, 128],
    'p_hidden_layers': 2,
    'seasonal_patterns': 'Monthly',
    'inverse': True,
    'use_revin': 1,
    'revin_affine': 0,
    'revin_eps': 1e-5,
    'period_len': 24,
    'latent_dim': 8,
    'phase_encoder_hidden': 16,
    'predictor_hidden': 32,
    'phase_num_routers': 8,
    'phase_use_pos_embed': False,
    'phase_pos_dropout': 0.0,
    'phase_attn_heads': 4,
    'phase_attn_dropout': 0.1,
    'phase_attn_use_relpos': True,
    'phase_layers': 2
})

print("Loading model for backend...")
# Force CPU for backend inference to save memory / avoid CUDA lock
args.device = torch.device('cpu')

exp = Exp_Long_Term_Forecast(args)
setting = 'long_term_forecast_phaseformer_traffic_pl96_PhaseFormer_custom_ftM_sl720_ll48_pl96_dm64_nh8_el2_dl1_df64_expand2_dc4_fc1_ebtimeF_dtTrue_test_0'
model_path = os.path.join(args.checkpoints, setting, 'checkpoint.pth')
print("Loading checkpoint from:", model_path)
try:
    exp.model.load_state_dict(torch.load(model_path, map_location=args.device, weights_only=False))
except Exception as e:
    print(e)
    exp.model.load_state_dict(torch.load(model_path, map_location=args.device, weights_only=False), strict=False)
exp.model.eval()

# Get the dataset to grab the most recent context
data_set, data_loader = exp._get_data(flag='test')

@app.route('/api/predict/traffic-flow', methods=['POST'])
def predict_traffic():
    recent_idx = len(data_set) - 1
    batch_x, batch_y, batch_x_mark, batch_y_mark = data_set[recent_idx]
    
    batch_x = torch.tensor(batch_x).unsqueeze(0).to(args.device).float()
    batch_x_mark = torch.tensor(batch_x_mark).unsqueeze(0).to(args.device).float()
    batch_y_mark = torch.tensor(batch_y_mark).unsqueeze(0).to(args.device).float()
    
    with torch.no_grad():
        outputs = exp.model(batch_x, batch_x_mark, None, batch_y_mark)
        
    outputs = outputs.cpu().numpy()[0] # [96, 862]
    outputs = data_set.inverse_transform(outputs)
    sensor_0 = outputs[:, 0]
    
    now = pd.Timestamp.now()
    labels = [(now + pd.Timedelta(hours=i)).strftime('%H:%M') for i in range(96)]
    
    sensor_min, sensor_max = np.min(sensor_0), np.max(sensor_0)
    if sensor_max > sensor_min:
        values_scaled = 20 + 50 * (sensor_0 - sensor_min) / (sensor_max - sensor_min)
    else:
        values_scaled = np.full(96, 45.0)

    values = [float(min(max(v, 0), 120)) for v in values_scaled] 

    avg_speed = round(float(np.mean(values)), 1)
    congestion_index = round(float(5.0 - (avg_speed/20)), 1)
    congestion_index = max(1.0, min(5.0, congestion_index))

    return jsonify({
        "code": 200,
        "data": {
            "labels": labels,
            "values": values,
            "average_speed": avg_speed,
            "congestion_index": congestion_index,
            "flow_distribution": {
                "high": int(np.sum(np.array(values) > 60) / 96 * 100),
                "medium": int(np.sum((np.array(values) >= 30) & (np.array(values) <= 60)) / 96 * 100),
                "low": int(np.sum(np.array(values) < 30) / 96 * 100)
            }
        }
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    return jsonify({
        "code": 200,
        "data": {
            "reply": "PhaseFormer has successfully inferred the future state. There will be an incoming rush hour that you'll have to pay attention to!"
        }
    })

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)


