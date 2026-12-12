# -*- coding: utf-8 -*-
import codecs
import re

with codecs.open('index.html', 'r', 'utf-8') as f:
    html = f.read()

# 1. Update the Map snippet
html = html.replace('<div id="trafficMap"></div>', '''<div id="trafficMap"></div>
                    <div style="margin-top: 15px; background: #f8f9fc; padding: 12px; border-radius: 16px;">
                        <input type="range" id="timeSlider" min="0" max="95" value="0" style="width: 100%; cursor: pointer;" disabled>
                        <div style="display: flex; justify-content: space-between; font-size: 0.85rem; color: #4f658d; margin-top: 5px;">
                            <span id="sliderStartTime">Now</span>
                            <span id="sliderCurrentInfo" style="font-weight: 600; color: #1e3b5c; background: #eef3fc; padding: 2px 10px; border-radius: 20px;">Drag slider to see prediction</span>
                            <span id="sliderEndTime">+96Hs</span>
                        </div>
                    </div>''')

init_map_new = '''        let mainRoutes = [];
        let predictionStore = null;

        function getSpeedColor(speed, offset) {
            let s = speed + offset;
            if (s > 60) return '#1f7a1f'; // Green
            if (s > 30) return '#f0b429'; // Yellow
            return '#b13e3e'; // Red
        }

        function initMap() {
            if (map) return;
            map = L.map('trafficMap').setView([34.0522, -118.2437], 12);        
            L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
                attribution: '&copy; OpenStreetMap & CARTO'
            }).addTo(map);
            L.marker([34.0522, -118.2437]).addTo(map).bindPopup('LA Downtown');
            L.marker([34.065, -118.225]).addTo(map).bindPopup('Main St. Junction'); 
            L.marker([34.075, -118.260]).addTo(map).bindPopup('Lincoln Heights Hub');

            // I-110 North / South (Main)
            mainRoutes.push({
                offset: 0,
                line: L.polyline([[34.01, -118.28], [34.0522,-118.2437], [34.08, -118.22]], {color:'#f0b429', weight:6, opacity: 0.8}).addTo(map)
            });
            // East / West
            mainRoutes.push({
                offset: -15, // Usually slightly slower
                line: L.polyline([[34.0522,-118.2437], [34.065,-118.225], [34.075,-118.260], [34.06, -118.3]], {color:'#1f7a1f', weight:5, opacity: 0.8}).addTo(map)
            });
            // US-101
            mainRoutes.push({
                offset: 5,
                line: L.polyline([[34.03,-118.2], [34.045, -118.23], [34.05, -118.2437], [34.08, -118.3]], {color:'#b13e3e', weight:5, opacity: 0.8}).addTo(map)
            });
        }

        function updateMapByTimeStep(idx) {
            if (!predictionStore) return;
            const speed = predictionStore.values[idx];
            const timeLabel = predictionStore.labels[idx];
            
            // Update route colors
            mainRoutes.forEach(r => {
                r.line.setStyle({ color: getSpeedColor(speed, r.offset) });
            });
            
            // Update Text
            let dispSpeed = Math.round(speed);
            let stateStr = dispSpeed > 60 ? "Smooth" : (dispSpeed > 30 ? "Slow" : "Congested");
            document.getElementById('sliderCurrentInfo').innerText = Time:  | Speed: km/h ();
        }
        
        // Bind slider event
        document.addEventListener('DOMContentLoaded', () => {
            const timeSlider = document.getElementById('timeSlider');
            if (timeSlider) {
                timeSlider.addEventListener('input', (e) => {
                    updateMapByTimeStep(e.target.value);
                });
            }
        });
'''
html = re.sub(r'function initMap\(\) \{.*?\n        \}', init_map_new, html, flags=re.DOTALL)

# 3. Update fetch hooks
html = html.replace('flowChart.update();', '''flowChart.update();

                    // Init Slider Data
                    predictionStore = data;
                    const slider = document.getElementById('timeSlider');
                    if(slider) {
                        slider.disabled = false;
                        slider.max = data.labels.length - 1;
                        document.getElementById('sliderStartTime').innerText = data.labels[0].split(' ')[1];
                        document.getElementById('sliderEndTime').innerText = data.labels[data.labels.length - 1].split(' ')[1];
                        updateMapByTimeStep(slider.value); // Initial apply
                    }''')

with codecs.open('index.html', 'w', 'utf-8') as f:
    f.write(html)

print("HTML updated successfully.")
