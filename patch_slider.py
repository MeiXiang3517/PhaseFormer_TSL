# -*- coding: utf-8 -*-
import codecs

with codecs.open('index.html', 'r', 'utf-8') as f:
    html = f.read()

# 1. Add Slider in main map
MAIN_MAP_MARKER = '<div id="trafficMap"></div>'
MAIN_SLIDER_HTML = """<div id="trafficMap"></div>
                <div class="time-slider-container" style="margin-top: 15px; background:rgba(255,255,255,0.7); padding:10px 15px; border-radius:16px;">
                    <div style="display:flex; justify-content:space-between; margin-bottom:5px;">
                        <span id="sliderTimeLabel" style="font-weight:600; color:#1e3b5c; font-size:0.9rem;"><i class="fas fa-clock"></i> 预测时间: --:--</span>
                        <span id="sliderValueLabel" style="font-weight:bold; color:#1e3b5c; font-size:0.9rem;">- km/h</span>
                    </div>
                    <input type="range" id="timeSlider" min="0" max="95" value="0" style="width: 100%; cursor:pointer;">
                    <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#6b7f9f; margin-top:2px;">
                        <span id="sliderStart">--:--</span>
                        <span id="sliderEnd">--:--</span>
                    </div>
                </div>"""
html = html.replace(MAIN_MAP_MARKER, MAIN_SLIDER_HTML)

# 2. Add Slider in zoom map
ZOOM_MAP_MARKER = '<div id="trafficMapZoom" style="flex: 1; border-radius: 24px; z-index: 1; border: 2px solid rgba(255,255,255,0.5);"></div>'
ZOOM_SLIDER_HTML = """<div id="trafficMapZoom" style="flex: 1; border-radius: 24px; z-index: 1; border: 2px solid rgba(255,255,255,0.5);"></div>
            <div class="time-slider-container" style="margin-top: 15px; background:rgba(255,255,255,0.7); padding:15px; border-radius:24px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
                    <span id="sliderTimeLabelZoom" style="font-weight:600; color:#1e3b5c; font-size:1rem;"><i class="fas fa-clock"></i> 预测时间: --:--</span>
                    <span id="sliderValueLabelZoom" style="font-weight:bold; color:#1e3b5c; font-size:1rem;">- km/h</span>
                </div>
                <input type="range" id="timeSliderZoom" min="0" max="95" value="0" style="width: 100%; cursor:pointer;">
                <div style="display:flex; justify-content:space-between; font-size:0.85rem; color:#6b7f9f; margin-top:5px;">
                    <span id="sliderStartZoom">--:--</span>
                    <span id="sliderEndZoom">--:--</span>
                </div>
            </div>"""
html = html.replace(ZOOM_MAP_MARKER, ZOOM_SLIDER_HTML)

# 3. Add script logic
JS_MARKER_MAP_INIT = """        let map;
        let mapZoom;
        let flowChart;"""
JS_ADDITIONS = """        let map;
        let mapZoom;
        let flowChart;
        let predictionStore = null;
        let geojsonData = null;

        // Fetch GeoJSON Explicitly to compute dynamic colors
        fetch('la_roads.geojson').then(r => r.json()).then(data => {
            geojsonData = data;
            geojsonData.features.forEach(f => {
                f.properties.variance = Math.random() * 0.4 - 0.2; // 随机波动系数 -20% ~ +20%
                f.properties.predict_color = f.properties.color; // 默认颜色
            });
            if (predictionStore) {
                updateMapFlow(0);
            }
        });

        function updateMapFlow(step) {
            if (!geojsonData || !predictionStore) return;
            const baseSpeed = predictionStore.values[step];
            const timeLabel = predictionStore.labels[step];
            
            // 更新 UI 标签
            const timeStr = `<i class="fas fa-clock"></i> 预测时间: ${timeLabel}`;
            const valStr = `${baseSpeed.toFixed(1)} km/h`;
            ['sliderTimeLabel', 'sliderTimeLabelZoom'].forEach(id => { const el = document.getElementById(id); if(el) el.innerHTML = timeStr; });
            ['sliderValueLabel', 'sliderValueLabelZoom'].forEach(id => { const el = document.getElementById(id); if(el) el.innerText = valStr; });
            
            // 同步进度条
            ['timeSlider', 'timeSliderZoom'].forEach(id => {
                const el = document.getElementById(id);
                if(el && el.value !== String(step)) el.value = step;
            });

            // 计算所有道路的模拟流量变化
            geojsonData.features.forEach(f => {
                let speed = baseSpeed * (1 + f.properties.variance);
                if (f.properties.highway === 'motorway') speed *= 1.15;
                if (speed > 120) speed = 120;
                if (speed < 0) speed = 0;

                // 颜色映射：根据速度给定红黄绿变化
                if (speed > 55) {
                    f.properties.predict_color = '#2ecc71'; // 绿畅通
                } else if (speed > 30) {
                    f.properties.predict_color = '#f1c40f'; // 黄缓行
                } else {
                    f.properties.predict_color = '#e74c3c'; // 红拥堵
                }
            });

            // 更新地图数据源
            if (map && map.getSource('la_roads')) {
                map.getSource('la_roads').setData(geojsonData);
            }
            if (mapZoom && mapZoom.getSource('la_roads')) {
                mapZoom.getSource('la_roads').setData(geojsonData);
            }
        }
"""
html = html.replace(JS_MARKER_MAP_INIT, JS_ADDITIONS)

# Modify addLayer in initMap
map_layer_str = """                    'paint': {
                        'line-color': ['get', 'color'],"""
map_layer_new = """                    'paint': {
                        'line-color': ['coalesce', ['get', 'predict_color'], ['get', 'color']],"""
html = html.replace(map_layer_str, map_layer_new)


# Insert prediction data logic into fetchPredictionData
fetch_success_marker = """                    flowChart.update();"""
fetch_success_new = """                    flowChart.update();

                    // 保存数据并更新进度条
                    predictionStore = data;
                    const maxStep = data.labels.length - 1;
                    ['timeSlider', 'timeSliderZoom'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) { el.max = maxStep; }
                    });
                    ['sliderStart', 'sliderStartZoom'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.innerText = data.labels[0];
                    });
                    ['sliderEnd', 'sliderEndZoom'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.innerText = data.labels[maxStep];
                    });
                    // 重绘画布路网
                    const curStep = document.getElementById('timeSlider') ? document.getElementById('timeSlider').value : 0;
                    updateMapFlow(curStep);"""
html = html.replace(fetch_success_marker, fetch_success_new)

# Insert event listeners for sliders
event_listener_marker = """        window.onload = function() {"""
event_listener_new = """        window.addEventListener('DOMContentLoaded', () => {
            ['timeSlider', 'timeSliderZoom'].forEach(id => {
                const el = document.getElementById(id);
                if(el) {
                    el.addEventListener('input', (e) => {
                        updateMapFlow(parseInt(e.target.value));
                    });
                }
            });
        });

        window.onload = function() {"""
html = html.replace(event_listener_marker, event_listener_new)

with codecs.open('index.html', 'w', 'utf-8') as f:
    f.write(html)

print("Patch applied to index.html successfully.")
