"""
GeoGuessr ligero - Capitán Sarmiento, Provincia de Buenos Aires, Argentina.
Cuna de la Bandera Bonaerense.

Backend: Flask + endpoints API.
Cliente principal: templates/geosar-v2.html (interfaz geo/exploración con HUD,
minimapa, ranking y auth Supabase).
Cliente anterior: templates/index.html, disponible en /clasico (modo Solo y 1 VS 1).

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

from dotenv import load_dotenv
from flask import Flask, jsonify, request, render_template, redirect, send_from_directory
from supabase import create_client, Client

load_dotenv()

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
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"⚠️ Warning: could not initialize Supabase client: {e}")
        supabase = None

# Fallback local cuando Supabase no está configurado (permite jugar sin DB)
LOCAL_PROFILES = {}  # username -> {id, username}
LOCAL_SCORES = []    # [{username, score, rounds}] -> puntajes totales de partida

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
        user = LOCAL_PROFILES.get(username)
        if not user:
            user = {"id": f"local-{uuid.uuid4().hex[:8]}", "username": username}
            LOCAL_PROFILES[username] = user
        return jsonify({"user": user, "storage": "local"})

    try:
        response = supabase.table("profiles").select("*").eq("username", username).execute()
        user = response.data[0] if response.data else None

        if not user:
            new_user = supabase.table("profiles").insert({"username": username}).execute()
            user = new_user.data[0] if new_user.data else None
    except Exception as e:
        print(f"Error en /api/user con Supabase: {e}")
        return jsonify({"error": f"Error de Supabase: {e}"}), 500

    return jsonify({"user": user, "storage": "supabase"})

# ---------------------------------------------------------------------------
# Leaderboard (top 10 por puntaje total de partida)
# ---------------------------------------------------------------------------
def normalize_leaderboard_rows(rows, limit=10):
    """Deja el mejor puntaje por usuario y devuelve el top N ordenado."""
    best = {}
    for row in rows or []:
        username = str(row.get("username") or row.get("name") or "Explorador").strip() or "Explorador"
        try:
            score = int(round(float(row.get("score") or 0)))
        except (TypeError, ValueError):
            continue
        key = username.lower()
        if key not in best or score > best[key]["score"]:
            best[key] = {
                "username": username,
                "score": score,
                "town": row.get("town") or "Capitán Sarmiento",
                "avatar_url": row.get("avatar_url") or "",
            }
    return sorted(best.values(), key=lambda item: item["score"], reverse=True)[:limit]


@app.get("/api/leaderboard")
def get_leaderboard():
    """Devuelve el top 10 de puntajes totales (5 rondas)."""
    if not supabase:
        return jsonify(normalize_leaderboard_rows(LOCAL_SCORES))

    rows = []
    try:
        response = supabase.table("leaderboard").select("*").order("score", desc=True).limit(100).execute()
        rows = response.data or []
    except Exception as e:
        print(f"Error leyendo tabla leaderboard: {e}")

    # Compatibilidad: si todavía no hay puntajes totales, usar la tabla scores histórica.
    if not rows:
        try:
            response = supabase.table("scores").select("score, profiles(username)").order("score", desc=True).limit(100).execute()
            for entry in response.data or []:
                profile = entry.get("profiles") or {}
                rows.append({"username": profile.get("username"), "score": entry.get("score", 0)})
        except Exception as e:
            print(f"Error leyendo tabla scores histórica: {e}")

    return jsonify(normalize_leaderboard_rows(rows))


@app.post("/api/leaderboard")
def save_leaderboard():
    """Guarda el puntaje total cuando termina una partida de 5 rondas."""
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()

    if not username:
        return jsonify({"error": "El nombre de usuario es requerido"}), 400

    try:
        score = int(round(float(data.get("score"))))
    except (TypeError, ValueError):
        return jsonify({"error": "El puntaje debe ser un número válido"}), 400

    if score < 0:
        return jsonify({"error": "El puntaje no puede ser negativo"}), 400

    try:
        rounds = int(data.get("rounds", 5))
    except (TypeError, ValueError):
        rounds = 5

    entry = {"username": username, "score": score, "rounds": rounds}

    if not supabase:
        LOCAL_SCORES.append(entry)
        return jsonify({"saved": True, "storage": "local", "entry": entry})

    # Probamos variantes para tolerar tablas creadas con columnas distintas.
    last_error = None
    payloads = (
        entry,
        {"username": username, "score": score},
        {"username": username, "score": score, "town": "Capitán Sarmiento", "avatar_url": ""},
        {"username": username, "score": score, "rounds": rounds, "town": "Capitán Sarmiento", "avatar_url": ""},
    )
    for payload in payloads:
        try:
            response = supabase.table("leaderboard").insert(payload).execute()
            saved = response.data[0] if response.data else payload
            return jsonify({"saved": True, "storage": "supabase", "entry": saved})
        except Exception as e:
            last_error = e

    print(f"Error guardando puntaje en leaderboard: {last_error}")
    error_text = str(last_error)
    if "leaderboard" in error_text and (
        "does not exist" in error_text or "Could not find" in error_text or "PGRST205" in error_text
    ):
        return jsonify({
            "error": "Falta la tabla leaderboard en Supabase. Ejecutá supabase_migration_leaderboard.sql en el SQL Editor."
        }), 500

    if "row-level security" in error_text or "permission denied" in error_text.lower():
        return jsonify({
            "error": "Faltan permisos RLS en leaderboard. Volvé a ejecutar supabase_migration_leaderboard.sql."
        }), 500

    return jsonify({"error": f"No se pudo guardar el puntaje: {last_error}"}), 500

# ---------------------------------------------------------------------------
# Ubicaciones (Capitán Sarmiento)
# ---------------------------------------------------------------------------
LOCATIONS = [
    {
        "id": "plaza_san_martin",
        "name": "Plaza San Martín",
        "lat": -34.17111,
        "lng": -59.79361,
        "image_url": "/staticimg/plaza-san-martin.jpg",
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
        "image_url": "/staticimg/casa-de-cultura.jpg",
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
        "image_url": "/staticimg/monumento-perro.jpg",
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
    {
        "id": "cancha_liga",
        "name": "Cancha de la Liga",
        "lat": -34.1691082,
        "lng": -59.7836898,
        "image_url": "/staticimg/cancha-liga.jpg",
        "description": "Cancha y sede de la Liga de Fútbol de Capitán Sarmiento.",
    },
    {
        "id": "club_la_loma",
        "name": "Club de la Loma",
        "lat": -34.1675414,
        "lng": -59.7968293,
        "image_url": "/staticimg/club-la-loma.jpg",
        "description": "Sede del Club de la Loma, en una esquina tradicional del pueblo.",
    },
    {
        "id": "super_mercado",
        "name": "Super Mercado",
        "lat": -34.1783657,
        "lng": -59.7985453,
        "image_url": "/staticimg/super-mercado.jpg",
        "description": "Supermercado del barrio, sobre una de las avenidas principales.",
    },
    {
        "id": "texas",
        "name": "Texas",
        "lat": -34.1613273,
        "lng": -59.7836404,
        "image_url": "/staticimg/texas.jpg",
        "description": "Restaurante y salón de eventos con fachada estilo western.",
    },
    {
        "id": "chambery",
        "name": "Chambery",
        "lat": -34.1618335,
        "lng": -59.7876099,
        "image_url": "/staticimg/chambery.jpg",
        "description": "Acceso arbolado a Chambery, un rincón tranquilo de Capitán Sarmiento.",
    },
    {
        "id": "la_taipa",
        "name": "La Taipa",
        "lat": -34.1719046,
        "lng": -59.7875818,
        "image_url": "/staticimg/la-taipa.jpg",
        "description": "Café y bar La Taipa, punto de encuentro en el centro.",
    },
    {
        "id": "plaza_barrio_municipal",
        "name": "Plaza Barrio Municipal",
        "lat": -34.1803535,
        "lng": -59.787394,
        "image_url": "/staticimg/plaza-barrio-municipal.jpg",
        "description": "Plaza del Barrio Municipal, con juegos y espacios verdes.",
    },
    {
        "id": "ibis_supermercado",
        "name": "Ibis Supermercado",
        "lat": -34.1649696,
        "lng": -59.7874838,
        "image_url": "/staticimg/ibis-supermercado.jpg",
        "description": "Ibis Supermercado, almacén de barrio con amplio estacionamiento.",
    },
    {
        "id": "comisaria",
        "name": "Comisaría",
        "lat": -34.1715241,
        "lng": -59.7944121,
        "image_url": "/staticimg/comisaria.jpg",
        "description": "Comisaría de Capitán Sarmiento, en una esquina céntrica.",
    },
    {
        "id": "mi_gorita",
        "name": "Mi Gorita",
        "lat": -34.1764524,
        "lng": -59.7950129,
        "image_url": "/staticimg/mi-gorita.jpg",
        "description": "Panadería y rotisería Mi Gorita, clásica esquina del pueblo.",
    },
    {
        "id": "sala_videojuegos",
        "name": "Sala de Videojuegos",
        "lat": -34.1769046,
        "lng": -59.7934056,
        "image_url": "/staticimg/sala-de-videojuegos.jpg",
        "description": "Sala de videojuegos, entretenimiento para chicos y grandes.",
    },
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
    """
    Envía una ubicación al azar al cliente SIN revelar latitud ni longitud.
    El cliente recibe solo el id, nombre, descripción y la URL panorámica pública.

    Acepta ?exclude=id1,id2,... para no repetir ubicaciones ya usadas en la partida.
    """
    excluidas = {
        x.strip()
        for x in (request.args.get("exclude") or "").split(",")
        if x.strip()
    }
    disponibles = [l for l in LOCATIONS if l["id"] not in excluidas]
    if not disponibles:
        # Ya se usaron todas: reiniciamos el ciclo para no romper la partida
        disponibles = LOCATIONS

    location = random.choice(disponibles)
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
    """Solo modo Solo: recibe {location_id, lat, lng, user_id opcional}, calcula score y guarda si hay usuario."""
    data = request.get_json(silent=True) or {}
    location_id = data.get("location_id")
    user_id = data.get("user_id")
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

    if user_id:
        if supabase:
            try:
                supabase.table("scores").insert({
                    "user_id": user_id, "score": score,
                    "distance_km": distance_km, "location_id": location_id
                }).execute()
            except Exception as e:
                print(f"Error guardando score en Supabase: {e}")
        else:
            username = next((u["username"] for u in LOCAL_PROFILES.values() if u.get("id") == user_id), "Anónimo")
            LOCAL_SCORES.append({"username": username, "score": score})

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



@app.get("/")
def index():
    """Interfaz principal: experiencia geo/exploración con HUD y minimapa."""
    return render_template("geosar-v2.html")


@app.get("/clasico")
def clasico():
    """Versión anterior (modo Solo y 1 VS 1) conservada como respaldo."""
    return render_template("index.html")


@app.get("/v2")
def interface_v2():
    """Alias histórico de la interfaz principal."""
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)