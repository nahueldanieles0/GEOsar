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
import os

from flask import Flask, jsonify, request, render_template, send_from_directory
from supabase import create_client, Client

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Configuración de Supabase
# ---------------------------------------------------------------------------
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("⚠️ Warning: SUPABASE_URL or SUPABASE_KEY not set in environment variables")

supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------------------------------------------------------------------
# Rutas de Archivos Estáticos
# ---------------------------------------------------------------------------
@app.get("/staticimg/<path:filename>")
def staticimg(filename):
    """Sirve las imágenes guardadas en la carpeta staticimg/."""
    return send_from_directory("staticimg", filename)

@app.get("/logo.png")
def logo():
    """Sirve el logo del pueblo."""
    return send_from_directory(".", "logo.png")

@app.get("/favicon.ico")
def favicon():
    """Sirve el favicon del pueblo."""
    return send_from_directory(".", "favicon.ico")


@app.post("/api/user")
def handle_user():
    """
    Registra o recupera un usuario por su nombre.
    Recibe { "username": "nombre" }
    """
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip().lower()

    if not username:
        return jsonify({"error": "El nombre de usuario es requerido"}), 400

    if not supabase:
        return jsonify({"error": "Supabase no configurado"}), 500

    # Buscar si el usuario ya existe
    response = supabase.table("profiles").select("*").eq("username", username).execute()
    user = response.data[0] if response.data else None

    if not user:
        # Crear usuario nuevo
        new_user = supabase.table("profiles").insert({"username": username}).execute()
        user = new_user.data[0] if new_user.data else None

    return jsonify({"user": user})


@app.get("/api/leaderboard")
def get_leaderboard():
    """
    Obtiene el ranking global de los mejores puntajes.
    """
    if not supabase:
        return jsonify({"error": "Supabase no configurado"}), 500

    # Unir la tabla de scores con profiles para tener el nombre del usuario
    # Nota: Supabase permite joins simples mediante la sintaxis de selección
    response = supabase.table("scores").select("score, profiles(username)").order("score", desc=True).limit(10).execute()

    leaderboard = []
    for entry in response.data:
        leaderboard.append({
            "username": entry["profiles"]["username"] if entry["profiles"] else "Anónimo",
            "score": entry["score"]
        })

    return jsonify(leaderboard)

# Ubicaciones reales de Capitán Sarmiento con coordenadas exactas.
# Las coordenadas lat/lng NO se envían al cliente en /api/location para evitar trampas.
# image_url apunta a las imágenes guardadas en la carpeta staticimg/.
LOCATIONS = [
    {
        "id": "plaza_san_martin",
        "name": "Plaza San Martín",
        "lat": -34.17111,
        "lng": -59.79361,
        "image_url": "/staticimg/plaza san martin.jpg",
        "description": "Plaza principal y corazón de Capitán Sarmiento, cuna de la Bandera Bonaerense.",
    },
    {
        "id": "estacion",
        "name": "La Estación",
        "lat": -34.17528,
        "lng": -59.79333,
        "image_url": "/staticimg/estacion.jpg",
        "description": "Antigua estación del Ferrocarril General Belgrano.",
    },
    {
        "id": "iglesia",
        "name": "Iglesia",
        "lat": -34.17611,
        "lng": -59.79306,
        "image_url": "/staticimg/iglesia.jpg",
        "description": "Iglesia del pueblo, cercana a la plaza principal.",
    },
    {
        "id": "casa_de_cultura",
        "name": "Centro de Cultura",
        "lat": -34.16861,
        "lng": -59.78750,
        "image_url": "/staticimg/casa de cultura.jpg",
        "description": "Espacio cultural y artístico de Capitán Sarmiento.",
    },
    {
        "id": "hospital",
        "name": "Hospital San Carlos",
        "lat": -34.17923,
        "lng": -59.79974,
        "image_url": "/staticimg/hospital.jpg",
        "description": "Hospital del pueblo, centro de salud de la comunidad.",
    },
    {
        "id": "monumento_perro",
        "name": "Estatua del Perro",
        "lat": -34.17167,
        "lng": -59.79111,
        "image_url": "/staticimg/monumento perro.jpg",
        "description": "Monumento emblemático del pueblo de Capitán Sarmiento.",
    },
    {
        "id": "efecto",
        "name": "Efecto",
        "lat": -34.1666203,
        "lng": -59.7952532,
        "image_url": "/staticimg/efecto.jpg",
        "description": "Ubicación Efecto en Capitán Sarmiento.",
    },
    {
        "id": "escuela1",
        "name": "Escuela 1",
        "lat": -34.177613,
        "lng": -59.7902876,
        "image_url": "/staticimg/escuela1.jpg",
        "description": "Escuela 1 de Capitán Sarmiento.",
    },
    {
        "id": "meencanta",
        "name": "Me Encanta",
        "lat": -34.1769326,
        "lng": -59.7896087,
        "image_url": "/staticimg/meencanta.jpg",
        "description": "Lugar Me Encanta en Capitán Sarmiento.",
    },
    {
        "id": "sancarlos",
        "name": "San Carlos",
        "lat": -34.1796164,
        "lng": -59.796205,
        "image_url": "/staticimg/sancarlos.jpg",
        "description": "San Carlos en Capitán Sarmiento.",
    },
    {
        "id": "sparta",
        "name": "Sparta",
        "lat": -34.1769244,
        "lng": -59.7927406,
        "image_url": "/staticimg/sparta.jpg",
        "description": "Sparta en Capitán Sarmiento.",
    },
    {
        "id": "surita",
        "name": "Surita",
        "lat": -34.1626944,
        "lng": -59.7784964,
        "image_url": "/staticimg/surita.jpg",
        "description": "Surita en Capitán Sarmiento.",
    },
    {
        "id": "techada",
        "name": "Techada",
        "lat": -34.1656213,
        "lng": -59.7882852,
        "image_url": "/staticimg/techada.jpg",
        "description": "Techada en Capitán Sarmiento.",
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


# Tabla de puntuación por distancia (km -> puntos)
# Valores de referencia para Capitán Sarmiento (pueblo chico)
SCORE_TABLE = [
    (0.0, 3000),   # Acierto exacto
    (0.5, 1500),   # 0.5 km
    (1.0, 600),    # 1 km
    (2.0, 300),    # 2 km
    (3.0, 150),    # 3 km
]


def compute_score(distance_km):
    """
    Devuelve un puntaje según la distancia estimada, interpolando
    linealmente entre los puntos de referencia de SCORE_TABLE.
    """
    if distance_km <= 0:
        return SCORE_TABLE[0][1]

    # Si supera la última referencia, devolver 0
    if distance_km >= SCORE_TABLE[-1][0]:
        return 0

    # Buscar el segmento donde cae la distancia
    for i in range(len(SCORE_TABLE) - 1):
        d1, s1 = SCORE_TABLE[i]
        d2, s2 = SCORE_TABLE[i + 1]

        if d1 <= distance_km <= d2:
            # Interpolación lineal
            t = (distance_km - d1) / (d2 - d1)
            score = s1 + (s2 - s1) * t
            return max(0, round(score))

    return 0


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
    Recibe { location_id, lat, lng, user_id }, calcula la distancia real
    y guarda el resultado en Supabase.
    """
    data = request.get_json(silent=True) or {}

    location_id = data.get("location_id")
    user_id = data.get("user_id")
    try:
        guess_lat = float(data.get("lat"))
        guess_lng = float(data.get("lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "lat y lng deben ser números válidos"}), 400

    if not user_id:
        return jsonify({"error": "user_id es requerido para guardar el puntaje"}), 400

    location = next((l for l in LOCATIONS if l["id"] == location_id), None)
    if location is None:
        return jsonify({"error": "location_id no válido"}), 404

    distance_km = haversine(guess_lat, guess_lng, location["lat"], location["lng"])
    score = compute_score(distance_km)

    # Guardar el resultado en Supabase
    if supabase:
        try:
            supabase.table("scores").insert({
                "user_id": user_id,
                "score": score,
                "distance_km": distance_km,
                "location_id": location_id
            }).execute()
        except Exception as e:
            print(f"Error guardando score: {e}")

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
  #map { height: 50vh; width: 100%; background: #cfe0ee; display: none; }
  .panel { padding: 14px 16px; max-width: 720px; margin: 0 auto; }
  .row { display: flex; gap: 10px; margin-bottom: 12px; align-items: center; flex-wrap: wrap; justify-content: center; }
  .meta { flex: 1; min-width: 220px; text-align: center; }
  .meta h2 { margin: 0 0 4px; font-size: 1.15rem; }
  .meta p { margin: 0; font-size: 0.9rem; color: #444; }
  .pano-card { border: 2px solid #0b3d62; border-radius: 8px; background: #ddd; width: 260px; height: 160px; display: flex; flex-direction: column; align-items: center; justify-content: center; font-size: 0.8rem; color: #0b3d62; text-align: center; padding: 6px; }
  button { background: #0b3d62; color: #fff; border: none; padding: 12px 20px; border-radius: 8px; font-size: 1rem; cursor: pointer; min-width: 140px; }
  button:hover { background: #093452; }
  button.secondary { background: #8a9aa8; }
  button.secondary:hover { background: #7a8a98; }
  button:disabled { opacity: 0.6; cursor: not-allowed; }
  .result { margin-top: 14px; padding: 12px; border-radius: 8px; display: none; background: #fff; border: 1px solid #d8e2ea; text-align: center; }
  .result.show { display: block; }
  .distance, .score { font-size: 1.25rem; font-weight: 700; }
  .distance { color: #0b3d62; }
  .score { color: #166534; }
  .reveal { margin-top: 10px; font-size: 0.9rem; color: #444; }
  .reveal b { color: #0b3d62; }
  .hint { font-size: 0.85rem; color: #666; margin-top: 6px; text-align: center; }

  /* Login & Leaderboard Styles */
  #auth-screen, #leaderboard-screen {
    position: fixed; top: 0; left: 0; width: 100%; height: 100%;
    background: #f4f6f8; display: flex; flex-direction: column;
    align-items: center; justify-content: center; z-index: 1000;
  }
  .card { background: white; padding: 2rem; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); text-align: center; max-width: 400px; width: 90%; }
  input { padding: 12px; width: 80%; margin-bottom: 1rem; border: 1px solid #ccc; border-radius: 6px; font-size: 1rem; }
  table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
  th, td { padding: 8px; border-bottom: 1px solid #ddd; text-align: left; }
  th { color: #0b3d62; }

  /* Media Queries for Mobile */
  @media (max-width: 600px) {
    #map { height: 40vh; }
    .row { flex-direction: column; text-align: center; }
    .meta { margin-bottom: 1rem; }
    .pano-card { width: 100%; max-width: 300px; }
    button { width: 100%; }
  }
</style>
</head>
<body>

<div id="auth-screen">
  <div class="card">
    <h2>Bienvenido a GEOsar</h2>
    <p>Ingresá tu nombre para empezar a jugar y entrar en el ranking</p>
    <input type="text" id="username-input" placeholder="Tu nombre o apodo...">
    <br>
    <button id="btn-start">¡Empezar a Jugar!</button>
  </div>
</div>

<div id="leaderboard-screen" style="display:none">
  <div class="card" style="max-width: 600px">
    <h2>🏆 Ranking Global</h2>
    <table id="leaderboard-table">
      <thead><tr><th>Pos</th><th>Jugador</th><th>Puntos</th></tr></thead>
      <tbody></tbody>
    </table>
    <br>
    <button id="btn-close-ranking">Cerrar</button>
  </div>
</div>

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
    <button class="secondary" id="btn-ranking">Ver Ranking</button>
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
const map = L.map('map', {
  zoomControl: false // Quitamos el zoom para que no moleste en el celu
}).setView([-34.4478, -59.3005], 14);

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19,
  attribution: '© OpenStreetMap contributors'
}).addTo(map);

// Añadimos el zoom en una posición más cómoda para móviles
L.control.zoom({ position: 'topright' }).addTo(map);

let marker = null;
let currentLocation = null;
let currentUser = null;

async function initUser() {
  const storedUser = localStorage.getItem('geosar_user');
  if (storedUser) {
    currentUser = JSON.parse(storedUser);
    startGame();
  } else {
    // Si no hay usuario, forzamos la vista de login
    document.getElementById('auth-screen').style.display = 'flex';
    document.getElementById('map').style.display = 'none';
  }
}

async function handleLogin() {
  const username = document.getElementById('username-input').value.trim();
  if (!username) return alert('Por favor ingresá tu nombre');

  try {
    const res = await fetch('/api/user', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username })
    });
    const data = await res.json();
    if (data.user) {
      currentUser = data.user;
      localStorage.setItem('geosar_user', JSON.stringify(currentUser));
      startGame();
    }
  } catch (e) {
    alert('Error al conectar con el servidor');
  }
}

function startGame() {
  console.log("Iniciando juego...");
  document.getElementById('auth-screen').style.display = 'none';
  const mapDiv = document.getElementById('map');
  mapDiv.style.setProperty('display', 'block', 'important');

  // Forzamos a Leaflet a recalcular el tamaño del mapa para evitar que se vea gris o vacío
  setTimeout(() => {
    map.invalidateSize();
  }, 200);

  loadLocation();
}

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
      user_id: currentUser.id,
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

document.getElementById('btn-ranking').addEventListener('click', async () => {
  const res = await fetch('/api/leaderboard');
  const data = await res.json();

  const tbody = document.querySelector('#leaderboard-table tbody');
  tbody.innerHTML = '';
  data.forEach((row, index) => {
    tbody.innerHTML += `<tr><td>${index+1}</td><td>${row.username}</td><td>${row.score}</td></tr>`;
  });

  document.getElementById('leaderboard-screen').style.display = 'flex';
});

document.getElementById('btn-close-ranking').addEventListener('click', () => {
  document.getElementById('leaderboard-screen').style.display = 'none';
});

map.on('click', (e) => {
  const latlng = e.latlng;
  if (marker) {
    marker.setLatLng(latlng);
  } else {
    marker = L.marker(latlng).addTo(map).bindPopup('Tu apuesta').openPopup();
  }
});

document.getElementById('btn-start').addEventListener('click', handleLogin);

initUser();
</script>
</body>
</html>"""
 UI, Roboto, sans-serif; background: #f4f6f8; color: #111; }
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


@app.get("/qr_generator.html")
def qr_generator():
    """Sirve el generador de código QR para compartir el juego."""
    return send_from_directory(".", "qr_generator.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)