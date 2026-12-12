import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

query = """
[out:json][timeout:60];
(
  way["highway"="motorway"](34.00,-118.30,34.10,-118.20);
  way["highway"="trunk"](34.00,-118.30,34.10,-118.20);
  way["highway"="primary"](34.00,-118.30,34.10,-118.20);
);
out geom;
"""

print("Fetching OSM road data from Overpass API... (this may take a few seconds)")
url = "https://overpass-api.de/api/interpreter"
req = urllib.request.Request(url, data=query.encode('utf-8'), headers={'User-Agent': 'Mozilla/5.0'})
try:
    response = urllib.request.urlopen(req, context=ctx)
    data = json.loads(response.read().decode('utf-8'))
    print(f"Data received: {len(data.get('elements', []))} elements.")
except Exception as e:
    print(f"Error fetching data: {e}")
    exit(1)

features = []
for element in data['elements']:
    if element['type'] == 'way':
        coords = [[node['lon'], node['lat']] for node in element['geometry']]
        hw_type = element['tags'].get('highway', 'unknown')
        name = element['tags'].get('name', 'Unknown')
        
        if hw_type == 'motorway':
            color = "#ff4d4d"
        elif hw_type == 'trunk':
            color = "#ffa64d"
        else:
            color = "#4d94ff"

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": coords
            },
            "properties": {
                "highway": hw_type,
                "name": name,
                "color": color
            }
        })

geojson = {
    "type": "FeatureCollection",
    "features": features
}

with open('la_roads.geojson', 'w', encoding='utf-8') as f:
    json.dump(geojson, f)

print(f"GeoJSON downloaded and saved to la_roads.geojson. Total features: {len(features)}")
