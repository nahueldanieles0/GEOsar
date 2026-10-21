"""
GeoGuessr ligero - Capitán Sarmiento, Provincia de Buenos Aires, Argentina.
Cuna de la Bandera Bonaerense.

Backend: Flask + endpoints API.
Cliente: templates/index.html (mobile-first, Leaflet.js + Esri satellite).

Endpoints:
  GET  /api/location            -> ubicación aleatoria (sin coords)
  POST /api/guess               -> calcular distancia + score, guardar en Supabase
  POST /api/user                -> registrar/recuperar usuario
  GET  /api/leaderboard         -> top 10 global (solo modo Solo)
  POST /api/game/1vs1/create    -> crear partida 1vs1, devuelve game_id
  POST /api/game/1vs1/join      -> unir a partida por game_id
  GET  /api/game/1vs1/state     -> estado de la partida (turno, scores, etc)
  POST /api/game/1vs1/guess     -> adivinar en partida 1vs1

Deploy: Vercel (vercel.json) + Supabase (PostgreSQL).
"""

import math
import random
import os
import uuid
from datetime import datetime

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
    return send_from_directory(".", "logo.png")

@app.get("/favicon.ico")
def favicon():
    return send_from_directory(".", "favicon.ico")

@app.get("/qr_generator.html")
def qr_generator():
    return send_from_directory(".", "qr_generator.html")

# ---------------------------------------------------------------------------
# Auth / Usuarios
# ---------------------------------------------------------------------------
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

    response = supabase.table("profiles").select("*").eq("username", username).execute()
    user = response.data[0] if response.data else None

    if not user:
        new_user = supabase.table("profiles").insert({"username": username}).execute()
        user = new_user.data[0] if new_user.data else None

    return jsonify({"user": user})

# ---------------------------------------------------------------------------
# Leaderboard (solo modo Solo)
# ---------------------------------------------------------------------------
@app.get("/api/leaderboard")
def get_leaderboard():
    if not supabase:
        return jsonify({"error": "Supabase no configurado"}), 500

    response = supabase.table("scores").select("score, profiles(username)").order("score", desc=True).limit(10).execute()

    leaderboard = []
    for entry in response.data:
        leaderboard.append({
            "username": entry["profiles"]["username"] if entry["profiles"] else "Anónimo",
            "score": entry["score"]
        })

    return jsonify(leaderboard)

# ---------------------------------------------------------------------------
# Ubicaciones (Capitán Sarmiento)
# ---------------------------------------------------------------------------
LOCATIONS = [
    {"id": "plaza_san_martin", "name": "Plaza San Martín", "lat": -34.17111, "lng": -59.79361, "image_url": "/staticimg/plaza san martin.jpg", "description": "Plaza principal y corazón de Capitán Sarmiento, cuna de la Bandera Bonaerense."},
    {"id": "estacion", "name": "La Estación", "lat": -34.17528, "lng": -59.79333, "image_url": "/staticimg/estacion.jpg", "description": "Antigua estación del Ferrocarril General Belgrano."},
    {"id": "iglesia", "name": "Iglesia", "lat": -34.17611, "lng": -59.79306, "image_url": "/staticimg/iglesia.jpg", "description": "Iglesia del pueblo, cercana a la plaza principal."},
    {"id": "casa_de_cultura", "name": "Centro de Cultura", "lat": -34.16861, "lng": -59.78750, "image_url": "/staticimg/casa de cultura.jpg", "description": "Espacio cultural y artístico de Capitán Sarmiento."},
    {"id": "hospital", "name": "Hospital San Carlos", "lat": -34.17923, "lng": -59.79974, "image_url": "/staticimg/hospital.jpg", "description": "Hospital del pueblo, centro de salud de la comunidad."},
    {"id": "monumento_perro", "name": "Estatua del Perro", "lat": -34.17167, "lng": -59.79111, "image_url": "/staticimg/monumento perro.jpg", "description": "Monumento emblemático del pueblo de Capitán Sarmiento."},
    {"id": "efecto", "name": "Efecto", "lat": -34.1666203, "lng": -59.7952532, "image_url": "/staticimg/efecto.jpg", "description": "Ubicación Efecto en Capitán Sarmiento."},
    {"id": "escuela1", "name": "Escuela 1", "lat": -34.177613, "lng": -59.7902876, "image_url": "/staticimg/escuela1.jpg", "description": "Escuela 1 de Capitán Sarmiento."},
    {"id": "meencanta", "name": "Me Encanta", "lat": -34.1769326, "lng": -59.7896087, "image_url": "/staticimg/meencanta.jpg", "description": "Lugar Me Encanta en Capitán Sarmiento."},
    {"id": "sancarlos", "name": "San Carlos", "lat": -34.1796164, "lng": -59.796205, "image_url": "/staticimg/sancarlos.jpg", "description": "San Carlos en Capitán Sarmiento."},
    {"id": "sparta", "name": "Sparta", "lat": -34.1769244, "lng": -59.7927406, "image_url": "/staticimg/sparta.jpg", "description": "Sparta en Capitán Sarmiento."},
    {"id": "surita", "name": "Surita", "lat": -34.1626944, "lng": -59.7784964, "image_url": "/staticimg/surita.jpg", "description": "Surita en Capitán Sarmiento."},
    {"id": "techada", "name": "Techada", "lat": -34.1656213, "lng": -59.7882852, "image_url": "/staticimg/techada.jpg", "description": "Techada en Capitán Sarmiento."},
]

# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

SCORE_TABLE = [
    (0.0, 3000), (0.5, 1500), (1.0, 600), (2.0, 300), (3.0, 150),
]

def compute_score(distance_km):
    if distance_km <= 0: return SCORE_TABLE[0][1]
    if distance_km >= SCORE_TABLE[-1][0]: return 0
    for i in range(len(SCORE_TABLE) - 1):
        d1, s1 = SCORE_TABLE[i]
        d2, s2 = SCORE_TABLE[i + 1]
        if d1 <= distance_km <= d2:
            t = (distance_km - d1) / (d2 - d1)
            score = s1 + (s2 - s1) * t
            return max(0, round(score))
    return 0

# ---------------------------------------------------------------------------
# 1vs1 Game State Helpers (Supabase)
# ---------------------------------------------------------------------------
def create_game_1vs1(p1_name, p1_avatar, p2_name, p2_avatar):
    """Crea una partida 1vs1 en Supabase, devuelve game_id."""
    if not supabase: return None
    game_id = str(uuid.uuid4())[:8]  # corto para QR
    now = datetime.utcnow().isoformat()
    game_data = {
        "game_id": game_id,
        "p1_name": p1_name, "p1_avatar": p1_avatar, "p1_score": 0,
        "p2_name": p2_name, "p2_avatar": p2_avatar, "p2_score": 0,
        "current_turn": 1,  # 1 = p1, 2 = p2
        "round": 0,
        "max_rounds": 3,
        "status": "playing",  # playing, finished
        "current_location_id": None,
        "created_at": now,
        "updated_at": now
    }
    try:
        supabase.table("games_1vs1").insert(game_data).execute()
        return game_id
    except Exception as e:
        print(f"Error creando partida 1vs1: {e}")
        return None

def get_game_1vs1(game_id):
    if not supabase: return None
    try:
        resp = supabase.table("games_1vs1").select("*").eq("game_id", game_id).single().execute()
        return resp.data
    except Exception:
        return None

def update_game_1vs1(game_id, updates):
    if not supabase: return False
    updates["updated_at"] = datetime.utcnow().isoformat()
    try:
        supabase.table("games_1vs1").update(updates).eq("game_id", game_id).execute()
        return True
    except Exception as e:
        print(f"Error actualizando partida: {e}")
        return False

def set_game_location(game_id, location_id):
    """Setea la ubicación actual y resetea para nueva ronda."""
    if not supabase: return False
    try:
        supabase.table("games_1vs1").update({
            "current_location_id": location_id,
            "updated_at": datetime.utcnow().isoformat()
        }).eq("game_id", game_id).execute()
        return True
    except Exception as e:
        print(f"Error seteando location: {e}")
        return False

# ---------------------------------------------------------------------------
# Endpoints API principales
# ---------------------------------------------------------------------------
@app.get("/api/location")
def get_random_location():
    location = random.choice(LOCATIONS)
    return jsonify({
        "id": location["id"], "name": location["name"],
        "description": location["description"], "image_url": location["image_url"]
    })

@app.post("/api/guess")
def submit_guess():
    """Solo modo Solo: recibe {location_id, lat, lng, user_id}, calcula score y guarda."""
    data = request.get_json(silent=True) or {}
    location_id = data.get("location_id")
    user_id = data.get("user_id")
    try:
        guess_lat = float(data.get("lat"))
        guess_lng = float(data.get("lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "lat y lng deben ser números válidos"}), 400

    if not user_id:
        return jsonify({"error": "user_id requerido para guardar puntuación"}), 400

    location = next((l for l in LOCATIONS if l["id"] == location_id), None)
    if location is None:
        return jsonify({"error": "location_id no válido"}), 404

    distance_km = haversine(guess_lat, guess_lng, location["lat"], location["lng"])
    score = compute_score(distance_km)

    if supabase:
        try:
            supabase.table("scores").insert({
                "user_id": user_id, "score": score,
                "distance_km": distance_km, "location_id": location_id
            }).execute()
        except Exception as e:
            print(f"Error guardando score: {e}")

    return jsonify({
        "distance_km": round(distance_km, 2), "score": score,
        "location": {"id": location["id"], "name": location["name"],
                     "lat": location["lat"], "lng": location["lng"],
                     "description": location["description"], "image_url": location["image_url"]}
    })

# ---------------------------------------------------------------------------
# 1vs1 Endpoints
# ---------------------------------------------------------------------------
@app.post("/api/game/1vs1/create")
def create_1vs1():
    """Crea una partida 1vs1. Recibe {p1_name, p1_avatar, p2_name, p2_avatar}. Devuelve {game_id}."""
    data = request.get_json(silent=True) or {}
    p1_name = data.get("p1_name", "Jugador 1").strip() or "Jugador 1"
    p2_name = data.get("p2_name", "Jugador 2").strip() or "Jugador 2"
    p1_avatar = data.get("p1_avatar", "👦")
    p2_avatar = data.get("p2_avatar", "👧")

    game_id = create_game_1vs1(p1_name, p1_avatar, p2_name, p2_avatar)
    if not game_id:
        return jsonify({"error": "No se pudo crear la partida"}), 500

    return jsonify({"game_id": game_id})

@app.post("/api/game/1vs1/join")
def join_1vs1():
    """Une a una partida existente. Recibe {game_id}. Devuelve estado inicial."""
    data = request.get_json(silent=True) or {}
    game_id = data.get("game_id", "").strip()
    if not game_id:
        return jsonify({"error": "game_id requerido"}), 400

    game = get_game_1vs1(game_id)
    if not game:
        return jsonify({"error": "Partida no encontrada"}), 404
    if game["status"] != "playing":
        return jsonify({"error": "La partida ya terminó"}), 400

    return jsonify({"game": game})

@app.get("/api/game/1vs1/state")
def game_state():
    """Estado actual de la partida: turno, scores, ronda, location_id."""
    game_id = request.args.get("game_id", "").strip()
    if not game_id:
        return jsonify({"error": "game_id requerido"}), 400

    game = get_game_1vs1(game_id)
    if not game:
        return jsonify({"error": "Partida no encontrada"}), 404

    # Si hay location_id, incluir datos de la ubicación (sin coords)
    location_data = None
    if game["current_location_id"]:
        loc = next((l for l in LOCATIONS if l["id"] == game["current_location_id"]), None)
        if loc:
            location_data = {"id": loc["id"], "name": loc["name"],
                             "description": loc["description"], "image_url": loc["image_url"]}

    return jsonify({"game": game, "location": location_data})

@app.post("/api/game/1vs1/guess")
def guess_1vs1():
    """
    Recibe {game_id, lat, lng}. Calcula score, actualiza turno/ronda/scores.
    Devuelve {distance_km, score, location, game_state}.
    """
    data = request.get_json(silent=True) or {}
    game_id = data.get("game_id", "").strip()
    try:
        guess_lat = float(data.get("lat"))
        guess_lng = float(data.get("lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "lat y lng requeridos"}), 400

    game = get_game_1vs1(game_id)
    if not game:
        return jsonify({"error": "Partida no encontrada"}), 404
    if game["status"] != "playing":
        return jsonify({"error": "La partida ya terminó"}), 400

    location_id = game["current_location_id"]
    if not location_id:
        return jsonify({"error": "No hay ubicación activa"}), 400

    location = next((l for l in LOCATIONS if l["id"] == location_id), None)
    if not location:
        return jsonify({"error": "Ubicación no encontrada"}), 404

    distance_km = haversine(data["lat"], data["lng"], location["lat"], location["lng"])
    score = compute_score(distance_km)

    # Actualizar scores y turno
    p1_score = game["p1_score"]
    p2_score = game["p2_score"]
    current_turn = game["current_turn"]
    round_num = game["round"]

    if current_turn == 1:
        p1_score += score
    else:
        p2_score += score

    # Avanzar turno
    next_turn = 2 if current_turn == 1 else 1
    next_round = round_num + (1 if next_turn == 1 else 0)
    status = "playing"
    if next_round > 3:
        status = "finished"
        next_round = 3

    update_game_1vs1(game_id, {
        "p1_score": p1_score, "p2_score": p2_score,
        "current_turn": next_turn, "round": next_round,
        "status": status, "current_location_id": None
    })

    # Obtener estado actualizado
    updated_game = get_game_1vs1(game_id)

    return jsonify({
        "distance_km": round(distance_km, 2), "score": score,
        "location": {"id": location["id"], "name": location["name"],
                     "lat": location["lat"], "lng": location["lng"],
                     "description": location["description"], "image_url": location["image_url"]},
        "game": updated_game
    })

# ---------------------------------------------------------------------------
# Endpoints existentes (Solo)
# ---------------------------------------------------------------------------
@app.post("/api/user")
def handle_user():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip().lower()
    if not username: return jsonify({"error": "El nombre de usuario es requerido"}), 400
    if not supabase: return jsonify({"error": "Supabase no configurado"}), 500

    resp = supabase.table("profiles").select("*").eq("username", username).execute()
    user = resp.data[0] if resp.data else None
    if not user:
        new_user = supabase.table("profiles").insert({"username": username}).execute()
        user = new_user.data[0] if new_user.data else None
    return jsonify({"user": user})

@app.get("/api/leaderboard")
def get_leaderboard():
    if not supabase: return jsonify({"error": "Supabase no configurado"}), 500
    resp = supabase.table("scores").select("score, profiles(username)").order("score", desc=True).limit(10).execute()
    lb = [{"username": e["profiles"]["username"] if e["profiles"] else "Anónimo", "score": e["score"]} for e in resp.data]
    return jsonify(lb)

@app.get("/api/location")
def get_random_location():
    loc = random.choice(LOCATIONS)
    return jsonify({"id": loc["id"], "name": loc["name"], "description": loc["description"], "image_url": loc["image_url"]})

@app.post("/api/guess")
def submit_guess():
    data = request.get_json(silent=True) or {}
    location_id = data.get("location_id")
    user_id = data.get("user_id")
    try:
        guess_lat = float(data.get("lat")); guess_lng = float(data.get("lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "lat y lng deben ser números válidos"}), 400
    if not user_id: return jsonify({"error": "user_id requerido"}), 400

    location = next((l for l in LOCATIONS if l["id"] == location_id), None)
    if not location: return jsonify({"error": "location_id no válido"}), 404

    dist = haversine(data["lat"], data["lng"], location["lat"], location["lng"])
    score = compute_score(dist)

    if supabase:
        try:
            supabase.table("scores").insert({"user_id": user_id, "score": score,
                "distance_km": dist, "location_id": location_id}).execute()
        except Exception as e:
            print(f"Error guardando score: {e}")

    return jsonify({"distance_km": round(dist, 2), "score": score,
        "location": {"id": location["id"], "name": location["name"],
                     "lat": location["lat"], "lng": location["lng"],
                     "description": location["description"], "image_url": location["image_url"]}})

# ---------------------------------------------------------------------------
# Static files & index
# ---------------------------------------------------------------------------
@app.get("/staticimg/<path:filename>")
def staticimg(filename): return send_from_directory("staticimg", filename)

@app.get("/logo.png")
def logo(): return send_from_directory(".", "logo.png")

@app.get("/favicon.ico")
def favicon(): return send_from_directory(".", "favicon.ico")

@app.get("/qr_generator.html")
def qr_generator(): return send_from_directory(".", "qr_generator.html")

@app.get("/")
def index(): return render_template("index.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)