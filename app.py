"""
GeoGuessr ligero - Capitán Sarmiento, Provincia de Buenos Aires, Argentina.
Cuna de la Bandera Bonaerense.

Backend: Flask + endpoints API.
Cliente: una sola página embebida con Leaflet.js y OpenStreetMap.

Ejecutar:
    python app.py
Luego abrir en el navegador: http://127.0.0.1:5000

Requisitos:
    pip install flask
"""

import math
import random

from flask import Flask, jsonify, request, render_template, send_from_directory

app = Flask(__name__)


@app.get("/staticimg/<path:filename>")
def staticimg(filename):
    """Sirve las imágenes guardadas en la carpeta staticimg/."""
    return send_from_directory("staticimg", filename)

# ---------------------------------------------------------------------------
# Configuración del juego
# ---------------------------------------------------------------------------
MAX_SCORE = 5000
DISTANCE_SCALE_KM = 5.0  # a mayor valor, el puntaje decae más lentamente

# Ubicaciones reales de Capitán Sarmiento (coordenadas aproximadas).
# Las coordenadas lat/lng NO se envían al cliente en /api/location para evitar trampas.
# image_url apunta a las imágenes guardadas en la carpeta staticimg/.
LOCATIONS = [
    {
        "id": "plaza_san_martin",
        "name": "Plaza San Martín",
        "lat": -34.1660,
        "lng": -59.7830,
        "image_url": "/staticimg/plaza san martin.jpg",
        "description": "Plaza principal y corazón de Capitán Sarmiento, cuna de la Bandera Bonaerense.",
    },
    {
        "id": "estacion",
        "name": "Ex Estación de Tren",
        "lat": -34.1680,
        "lng": -59.7810,
        "image_url": "/staticimg/estacion.jpg",
        "description": "Antigua estación del Ferrocarril General Belgrano.",
    },
    {
        "id": "iglesia",
        "name": "Parroquia local",
        "lat": -34.1650,
        "lng": -59.7840,
        "image_url": "/staticimg/iglesia.jpg",
        "description": "Iglesia del pueblo, cercana a la plaza principal.",
    },
    {
        "id": "casa_de_cultura",
        "name": "Casa de Cultura",
        "lat": -34.1670,
        "lng": -59.7820,
        "image_url": "/staticimg/casa de cultura.jpg",
        "description": "Espacio cultural y artístico de Capitán Sarmiento.",
    },
    {
        "id": "hospital",
        "name": "Hospital local",
        "lat": -34.1640,
        "lng": -59.7850,
        "image_url": "/staticimg/hospital.jpg",
        "description": "Hospital del pueblo, centro de salud de la comunidad.",
    },
    {
        "id": "monumento_perro",
        "name": "Monumento al Perro",
        "lat": -34.1690,
        "lng": -59.7800,
        "image_url": "/staticimg/monumento perro.jpg",
        "description": "Monumento emblemático del pueblo de Capitán Sarmiento.",
    },
]


def haversine(lat1, lon1, lat2, lon2):
    """
    Calcula la distancia en kilómetros entre dos coordenadas geográficas
    usando la fórmula de Haversine.
    """
    R = 6371.0  # Radio promedio de la Tierra en kilómetros

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def compute_score(distance_km):
    """
    Devuelve un puntaje de 0 a 5000 según la distancia estimada.
    - Distancia 0 km -> 5000 puntos.
    - El puntaje decae exponencialmente a medida que crece la distancia.
    """
    score = MAX_SCORE * math.exp(-distance_km / DISTANCE_SCALE_KM)
    return max(0, min(MAX_SCORE, round(score)))


# ---------------------------------------------------------------------------
# Endpoints API
# ---------------------------------------------------------------------------
@app.get("/api/location")
def get_random_location():
    """
    Envía una ubicación al azar al cliente SIN revelar latitud ni longitud.
    El cliente recibe solo el id, nombre, descripción y la URL panorámica pública.
    """
    location = random.choice(LOCATIONS)
    return jsonify(
        {
            "id": location["id"],
            "name": location["name"],
            "description": location["description"],
            "image_url": location["image_url"],
        }
    )


@app.post("/api/guess")
def submit_guess():
    """
    Recibe { location_id, lat, lng }, calcula la distancia real con Haversine
    y devuelve la distancia en kilómetros y un puntaje de 0 a 5000.
    """
    data = request.get_json(silent=True) or {}

    location_id = data.get("location_id")
    try:
        guess_lat = float(data.get("lat"))
        guess_lng = float(data.get("lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "lat y lng deben ser números válidos"}), 400

    location = next((l for l in LOCATIONS if l["id"] == location_id), None)
    if location is None:
        return jsonify({"error": "location_id no válido"}), 404

    distance_km = haversine(guess_lat, guess_lng, location["lat"], location["lng"])
    score = compute_score(distance_km)

    return jsonify(
        {
            "distance_km": round(distance_km, 2),
            "score": score,
            "location": {
                "id": location["id"],
                "name": location["name"],
                "lat": location["lat"],
                "lng": location["lng"],
                "description": location["description"],
                "image_url": location["image_url"],
            },
        }
    )


# ---------------------------------------------------------------------------
# Cliente embebido (HTML + Leaflet.js + OpenStreetMap)
# ---------------------------------------------------------------------------
INDEX_HTML = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GeoGuessr Ligero · Capitán Sarmiento</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
  body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: #f4f6f8; color: #111; }
  header { background: #0b3d62; color: #fff; padding: 12px 16px; text-align: center; }
  header h1 { margin: 0; font-size: 1.1rem; }
  header p { margin: 4px 0 0; font-size: 0.8rem; opacity: 0.9; }
  #map { height: 70vh; width: 100%; background: #cfe0ee; }
  .panel { padding: 14px 16px; max-width: 720px; margin: 0 auto; }
  .row { display: flex; gap: 10px; margin-bottom: 12px; align-items: center; flex-wrap: wrap; }
  .meta { flex: 1; min-width: 220px; }
  .meta h2 { margin: 0 0 4px; font-size: 1.15rem; }
  .meta p { margin: 0; font-size: 0.9rem; color: #444; }
  .pano-card { border: 2px solid #0b3d62; border-radius: 8px; background: #ddd; width: 260px; height: 160px; display: flex; flex-direction: column; align-items: center; justify-content: center; font-size: 0.8rem; color: #0b3d62; text-align: center; padding: 6px; }
  button { background: #0b3d62; color: #fff; border: none; padding: 10px 18px; border-radius: 6px; font-size: 0.95rem; cursor: pointer; }
  button:hover { background: #093452; }
  button.secondary { background: #8a9aa8; }
  button.secondary:hover { background: #7a8a98; }
  button:disabled { opacity: 0.6; cursor: not-allowed; }
  .result { margin-top: 14px; padding: 12px; border-radius: 8px; display: none; background: #fff; border: 1px solid #d8e2ea; }
  .result.show { display: block; }
  .distance, .score { font-size: 1.25rem; font-weight: 700; }
  .distance { color: #0b3d62; }
  .score { color: #166534; }
  .reveal { margin-top: 10px; font-size: 0.9rem; color: #444; }
  .reveal b { color: #0b3d62; }
  .hint { font-size: 0.85rem; color: #666; margin-top: 6px; }
</style>
</head>
<body>
<header>
  <h1>GeoGuessr Ligero · Capitán Sarmiento</h1>
  <p>Provincia de Buenos Aires, Argentina · Cuna de la Bandera Bonaerense · 145 km de Buenos Aires por la RN 8</p>
</header>

<div id="map"></div>

<div class="panel">
  <div class="row">
    <div class="meta">
      <h2 id="loc-name">Cargando ubicación...</h2>
      <p id="loc-desc"></p>
    </div>
    <div class="pano-card" id="pano-card">
      <div>Vista panorámica pública</div>
      <a id="pano-link" href="#" target="_blank" rel="noopener">Abrir en Street View / Google Maps</a>
    </div>
  </div>

  <div class="row">
    <button id="btn-guess">Hacer mi apuesta</button>
    <button class="secondary" id="btn-next">Siguiente ronda</button>
  </div>

  <div id="result" class="result">
    <div><span class="distance" id="dist-text">0 km</span> de distancia</div>
    <div><span class="score" id="score-text">0</span> / 5000 puntos</div>
    <div class="reveal" id="reveal"></div>
  </div>

  <p class="hint">Hacé clic en el mapa para marcar dónde creés que está la imagen. Luego presioná "Hacer mi apuesta".</p>
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const map = L.map('map').setView([-34.4478, -59.3005], 14);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19,
  attribution: '© OpenStreetMap contributors'
}).addTo(map);

let marker = null;
let currentLocation = null;

async function loadLocation() {
  const res = await fetch('/api/location');
  currentLocation = await res.json();

  document.getElementById('loc-name').textContent = currentLocation.name;
  document.getElementById('loc-desc').textContent = currentLocation.description;

  const panoLink = document.getElementById('pano-link');
  panoLink.href = currentLocation.image_url;

  document.getElementById('result').classList.remove('show');
  document.getElementById('btn-guess').disabled = false;

  if (marker) {
    map.removeLayer(marker);
    marker = null;
  }
}

document.getElementById('btn-guess').addEventListener('click', async () => {
  if (!marker) {
    alert('Hacé clic en el mapa para marcar tu apuesta.');
    return;
  }
  document.getElementById('btn-guess').disabled = true;

  const res = await fetch('/api/guess', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      location_id: currentLocation.id,
      lat: marker.getLatLng().lat,
      lng: marker.getLatLng().lng,
    }),
  });
  const data = await res.json();

  document.getElementById('dist-text').textContent = data.distance_km.toFixed(2) + ' km';
  document.getElementById('score-text').textContent = data.score;

  const reveal = document.getElementById('reveal');
  reveal.innerHTML = '<b>Ubicación real:</b> ' + data.location.name + '<br>' +
    '<b>Coordenadas:</b> ' + data.location.lat.toFixed(4) + ', ' + data.location.lng.toFixed(4) +
    '<br><b>Descripción:</b> ' + data.location.description;

  const realMarker = L.marker([data.location.lat, data.location.lng]).addTo(map);
  realMarker.bindPopup('Ubicación real: ' + data.location.name).openPopup();

  map.fitBounds([marker.getLatLng(), [data.location.lat, data.location.lng]], { padding: [40, 40] });

  document.getElementById('result').classList.add('show');
});

document.getElementById('btn-next').addEventListener('click', loadLocation);

map.on('click', (e) => {
  const latlng = e.latlng;
  if (marker) {
    marker.setLatLng(latlng);
  } else {
    marker = L.marker(latlng).addTo(map).bindPopup('Tu apuesta').openPopup();
  }
});

loadLocation();
</script>
</body>
</html>"""


@app.get("/")
def index():
    """Sirve la interfaz gráfica del juego."""
    return render_template('index.html')


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)