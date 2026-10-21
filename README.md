# GEOsar 🗺️

<p align="center">
  <img src="logo.png" alt="GEOsar — Capitán Sarmiento" width="180">
</p>

<p align="center">
  <a href="https://github.com/nahueldanieles0/GEOsar/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/nahueldanieles0/GEOsar/ci.yml?branch=main&style=flat-square&label=ci" alt="CI status"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11%2B-blue?style=flat-square&logo=python" alt="Python version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License: MIT"></a>
  <a href="https://vercel.com/"><img src="https://img.shields.io/badge/deploy-vercel-black?style=flat-square&logo=vercel" alt="Deployed on Vercel"></a>
  <a href="https://github.com/nahueldanieles0/GEOsar/issues"><img src="https://img.shields.io/github/issues/nahueldanieles0/GEOsar?style=flat-square" alt="Issues"></a>
</p>

**GeoGuessr ligero** ambientado en **Capitán Sarmiento**, Provincia de Buenos Aires, Argentina — *Cuna de la Bandera Bonaerense*.

Una sola página, cero dependencias pesadas: Flask + Leaflet.js + OpenStreetMap. Jugá solo (5 rondas) o 1 vs 1 (3 rondas por jugador), compartí la partida por código QR y subí al ranking global.

> **Tu instancia, tus datos.** El backend persiste usuarios y puntuaciones en Supabase. El frontend corre en cualquier navegador móvil — sin build, sin bundler, sin node_modules.

---

## 🚀 Inicio rápido

### Requisitos
- Python 3.11+
- Cuenta en [Supabase](https://supabase.com) (gratis) para la base de datos

### Instalación local

```bash
# Clonar y entrar
git clone https://github.com/nahueldanieles0/GEOsar.git
cd GEOsar

# Entorno virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Dependencias
pip install -r requirements.txt

# Variables de entorno (crear .env)
cp .env.example .env
# Editar .env con tus credenciales de Supabase
```

### Variables de entorno (`.env`)
```env
SUPABASE_URL=https://tu-proyecto.supabase.co
SUPABASE_KEY=tu-anon-key
```

### Base de datos (Supabase)
Ejecuta este SQL en el *SQL Editor* de Supabase:

```sql
create table profiles (
  id uuid primary key default gen_random_uuid(),
  username text unique not null,
  created_at timestamp with time zone default now()
);

create table scores (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references profiles(id) on delete cascade,
  score integer not null,
  distance_km numeric(10,2) not null,
  location_id text not null,
  created_at timestamp with time zone default now()
);

create index on scores (score desc);
create index on scores (user_id);
```

### Ejecutar

```bash
python app.py
# Abrir http://127.0.0.1:5000
```

---

## ✨ Características

| Modo | Rondas | Jugadores | Descripción |
|------|--------|-----------|-------------|
| **Solo** | 5 | 1 | Puntuación individual, timer 60s por ronda |
| **1 vs 1** | 3 c/u | 2 | Turnos alternados, marcador compartido |
| **QR** | — | — | Genera código QR para jugar desde el celular en la misma red WiFi |

- 🎯 **14 ubicaciones reales** de Capitán Sarmiento con fotos panorámicas y descripciones
- 🏆 **Ranking global** persistido en Supabase (top 10)
- 📱 **Mobile-first**: interfaz optimizada para móvil (bloquea escritorio por diseño)
- ⚡ **Sin build**: HTML/CSS/JS vanilla servido por Flask
- 🔒 **Anti-cheat**: coordenadas reales nunca se envían al cliente hasta revelar

---

## 🏗️ Arquitectura

```
GEOsar/
├── app.py                 # Flask app: API + cliente embebido + static files
├── requirements.txt       # flask, supabase, python-dotenv
├── vercel.json            # Configuración deploy Vercel (serverless Python)
├── static/
│   ├── css/geosar.css     # Sistema de diseño (inspirado en OpenClaw)
│   └── img/               # 14 fotos panorámicas del pueblo
├── templates/
│   └── index.html         # Cliente: login, solo, 1vs1, ranking, QR
├── qr_generator.html      # Generador de código QR para compartir
└── logo.png               # Logo del pueblo
```

### API Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/location` | Ubicación aleatoria (sin coordenadas) |
| `POST` | `/api/guess` | Recibe `{location_id, lat, lng, user_id}`, devuelve distancia y score |
| `POST` | `/api/user` | Registra/recupera usuario por username |
| `GET` | `/api/leaderboard` | Top 10 global |

### Puntuación (Haversine)
Distancia real en km → interpolación lineal contra tabla de referencia:

| Distancia | Puntos |
|-----------|--------|
| 0 km (exacto) | 3000 |
| 0.5 km | 1500 |
| 1 km | 600 |
| 2 km | 300 |
| 3 km | 150 |
| ≥ 3 km | 0 |

---

## 🎨 Sistema de diseño

El CSS (`static/css/geosar.css`) adapta el *design system* de **OpenClaw** a la identidad visual de Capitán Sarmiento:

- **Paleta**: fondo `#050510`, acento celeste `#38bdf8` (Bandera Bonaerense), tarjetas `#0f172a`
- **Tipografía**: system-ui / Instrument Sans, JetBrains Mono para código
- **Componentes**: `.card`, `.btn` (primary/secondary/danger/ghost/icon), `.stat`, `.field`, `.app-toast`, `.statusDot`, `.skeleton`
- **Animaciones**: `rise`, `fade-in`, `scale-in`, `shimmer`, `btn-spinner-spin`
- **Tema**: oscuro por defecto, tokens listos para light mode
- **Respeto**: `prefers-reduced-motion`, safe areas, touch targets 44px

---

## ☁️ Despliegue

### Vercel (recomendado)
```bash
# Push a main → deploy automático
git push origin main
```
`vercel.json` ya configura el runtime Python y rutas.

### Variables en Vercel
En *Project Settings → Environment Variables*:
- `SUPABASE_URL`
- `SUPABASE_KEY`

### Docker (opcional)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

---

## 🛣️ Roadmap

- [ ] Extraer `LOCATIONS` a `locations.py` / `locations.json`
- [ ] Mover `haversine` / `compute_score` a `utils.py`
- [ ] Separar frontend a `/static/js`, `/static/css`
- [ ] Tests unitarios (pytest) para scoring y API
- [ ] Modo "Torneo" con salas privadas
- [ ] Internacionalización (ES/EN)

Ver [CONTRIBUTING.md](CONTRIBUTING.md) para el plan de trabajo y estrategia de Git.

---

## 🤝 Contribuir

1. Fork → rama `feature/nombre` o `fix/nombre`
2. Commit convencional (`feat:`, `fix:`, `docs:`, `style:`)
3. PR a `main` con descripción y capturas si hay cambios visuales
4. CI pasa → merge squash

---

## 📄 Licencia

MIT — ver [LICENSE](LICENSE).

---

## 🙏 Créditos

- **Leaflet.js** + **OpenStreetMap** — mapa interactivo
- **OpenClaw** — inspiración del sistema de diseño y README
- **Supabase** — backend gratuito y generoso
- **Capitán Sarmiento** — el pueblo más lindo de la Provincia 🇦🇷

---

<p align="center">
  <sub>Hecho con 🧉 en Argentina · <a href="https://github.com/nahueldanieles0/GEOsar">github.com/nahueldanieles0/GEOsar</a></sub>
</p>