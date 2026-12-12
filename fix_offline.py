# -*- coding: utf-8 -*-
import codecs

with codecs.open('index.html', 'r', 'utf-8') as f:
    html = f.read()

# Fix the broken syntax from previous PowerShell expansion
broken_str = "document.getElementById('sliderCurrentInfo').innerText = Time:  | Speed: km/h ();"
fixed_str = "document.getElementById('sliderCurrentInfo').innerText = \Time: \ | Speed: \km/h (\)\;"
html = html.replace(broken_str, fixed_str)

# Add fallback generation logic in fetchPredictionData
old_catch = '''            } catch (error) {
                console.error('调用预测接口失败:', error);
            }'''

new_catch = '''            } catch (error) {
                console.error('调用预测接口失败，转为离线回退模式(Mock数据):', error);
                
                // 离线状态下生成 Mock 数据供前端演示
                let mockLabels = [];
                let mockValues = [];
                let now = new Date();
                for(let i=0; i<96; i++) {
                    let t = new Date(now.getTime() + i*60*60*1000);
                    mockLabels.push(t.getFullYear() + "-" + (t.getMonth()+1).toString().padStart(2,'0') + "-" + t.getDate().toString().padStart(2,'0') + " " + t.getHours().toString().padStart(2,'0') + ":00");
                    // 模拟早晚高峰波动
                    let hour = t.getHours();
                    let baseSpeed = 65;
                    if(hour >= 7 && hour <= 9) baseSpeed = 25 + Math.random()*15; // 早高峰
                    else if(hour >= 17 && hour <= 19) baseSpeed = 20 + Math.random()*20; // 晚高峰
                    else if(hour >= 0 && hour <= 5) baseSpeed = 90 + Math.random()*10; // 夜间
                    else baseSpeed = 50 + Math.random()*20; // 平峰
                    mockValues.push(baseSpeed);
                }
                
                const data = {
                    labels: mockLabels,
                    values: mockValues,
                    average_speed: 48,
                    congestion_index: 2.8,
                    flow_distribution: { high: 45, medium: 35, low: 20 }
                };

                // 更新前端UI
                flowChart.data.labels = data.labels;
                flowChart.data.datasets[0].data = data.values;
                flowChart.update();

                predictionStore = data;
                const slider = document.getElementById('timeSlider');
                if(slider) {
                    slider.disabled = false;
                    slider.max = data.labels.length - 1;
                    document.getElementById('sliderStartTime').innerText = data.labels[0].split(' ')[1];
                    document.getElementById('sliderEndTime').innerText = data.labels[data.labels.length - 1].split(' ')[1];
                    updateMapByTimeStep(slider.value); // Initial apply
                }
                
                // 更新左侧指标
                document.getElementById('avgSpeed').innerHTML = data.average_speed + ' <small>km/h</small>';
                document.getElementById('congestionIndex').innerHTML = data.congestion_index + ' <small>/5</small>';
                document.getElementById('flowTags').innerHTML = 
                    <span class="tag high">>60 km/h %</span>
                    <span class="tag medium">30-60 km/h %</span>
                    <span class="tag low"><30 km/h %</span>
                ;
            }'''

html = html.replace(old_catch, new_catch)

with codecs.open('index.html', 'w', 'utf-8') as f:
    f.write(html)
print("Offline fallback logic added.")
