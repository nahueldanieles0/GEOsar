# GEOsar 🗺️

<p align="center">
  <img src="logo.png" alt="GEOsar — Capitán Sarmiento" width="180">
</p>

<p align="center">
  <a href="https://github.com/nahueldanieles0/GEOsar/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/nahueldanieles0/GEOsar/ci.yml?branch=main&style=flat-square&label=ci" alt="CI status"></a>
  <a href="https://github.com/nahueldanieles0/GEOsar/issues"><img src="https://img.shields.io/github/issues/nahueldanieles0/GEOsar?style=flat-square" alt="Issues"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License: MIT"></a>
</p>

**GeoGuessr ligero** ambientado en **Capitán Sarmiento**, Provincia de Buenos Aires, Argentina — *Cuna de la Bandera Bonaerense*.

Una web app mobile-first para jugar en el navegador del celular. Sin instalar nada: abrís el link, ponés tu nombre y empezás a adivinar ubicaciones reales del pueblo.

---

## 📱 Cómo se juega (experiencia móvil)

### 1. Entrada
- Abrís la URL en el celular (Chrome, Safari, Firefox).
- Pantalla de bienvenida: **escribís tu nombre** y elegís un **avatar** (8 opciones).
- Elegís modo: **JUGAR SOLO** (5 rondas) o **1 VS 1** (3 rondas c/u, turnos alternados).

### 2. Ronda
- Te aparece el **nombre + descripción** de un lugar de Capitán Sarmiento.
- Debajo, una **foto panorámica real** del lugar (tocala para abrir en Google Maps/Street View).
- Debajo del mapa: hacés **tap en el mapa** donde creés que está esa foto.
- Presionás **"Adivinar"**.
- Se revela la ubicación real con una línea punteada entre tu apuesta y la real.
- Te muestra **distancia en km** y **puntos** (0–3000 según qué tan cerca estuviste).
- Botón **"Siguiente ronda"** para continuar.

### 3. Fin de partida
- **Solo**: total de puntos de las 5 rondas → botón "Jugar de nuevo".
- **1 vs 1**: ganador + puntaje de cada uno → botón "Jugar de nuevo".
- En cualquier momento: botón **"Ver Ranking"** para ver el top 10 global.

---

## 🎮 Modos

| Modo | Rondas | Timer | Ideal para |
|------|--------|-------|------------|
| **Solo** | 5 | 60s c/u | Práctica, mejorar tu record |
| **1 vs 1** | 3 c/u | 60s c/u | Competir con alguien al lado |
| **QR** | — | — | Compartir la partida en la misma WiFi |

> **QR**: desde la pantalla inicial tocás "JUGAR DESDE CELULAR" → se genera un código QR. El otro jugador lo escanea y entra directo a la misma partida (modo 1 vs 1).

---

## 🏙️ Lugares incluidos (14 reales)

Todos con foto panorámica, coordenadas exactas y descripción:

| Lugar | Qué es |
|-------|--------|
| Plaza San Martín | Plaza principal, corazón del pueblo |
| La Estación | Antigua estación Ferrocarril Belgrano |
| Iglesia | Iglesia del pueblo, cerca de la plaza |
| Centro de Cultura | Espacio cultural y artístico |
| Hospital San Carlos | Hospital de la comunidad |
| Estatua del Perro | Monumento emblemático |
| Efecto | Ubicación "Efecto" |
| Escuela 1 | Escuela primaria N°1 |
| Me Encanta | Lugar "Me Encanta" |
| San Carlos | Zona San Carlos |
| Sparta | Lugar "Sparta" |
| Surita | Zona Surita |
| Techada | Lugar "Techada" |
| Casa de Cultura | (Duplicado intencional para más variedad) |

---

## 🏆 Puntuación

Se usa la **fórmula de Haversine** (distancia real en km entre tu tap y la coordenada exacta). Tabla de referencia con interpolación lineal:

| Distancia | Puntos máx |
|-----------|------------|
| 0 km (clavado) | 3000 |
| 0.5 km | 1500 |
| 1 km | 600 |
| 2 km | 300 |
| 3 km | 150 |
| ≥ 3 km | 0 |

> **Anti-cheat**: las coordenadas reales **nunca** viajan al navegador hasta que revelás la ronda.

---

## 📐 Interfaz (diseño mobile-first)

- **Fondo oscuro** (`#050510`) + **acento celeste** (`#38bdf8`) — colores de la Bandera Bonaerense.
- **Tarjetas** con bordes redondeados (superellipse), sombras suaves, hover/touch feedback.
- **Botones**: primary (celeste), secondary (gris), danger (rojo), ghost, icon — todos 44px touch target.
- **Inputs** con focus ring celeste, label flotante.
- **Toast** (notificaciones) arriba a la derecha: éxito, error, info.
- **Skeleton loaders** mientras carga la ronda.
- **Safe areas** (notch, home indicator) respetados en iOS/Android.
- **Respeta `prefers-reduced-motion`**: sin animaciones si el usuario lo pide.
- **Bloquea escritorio** a propósito: muestra aviso "diseñado para móvil".

---

## 🗺️ Mapa

- **Leaflet.js** + tiles **Esri World Imagery** (satélite) + círculo del pueblo (radio 2km).
- **Marcador tuyo**: tu avatar (emoji) con sombra.
- **Marcador real**: pin rojo de Leaflet + popup con nombre.
- **Línea punteada** roja entre ambos al revelar.
- **Zoom automático** para encajar ambos marcadores con padding.

---

## 🔗 Compartir / QR

1. En pantalla inicial → **"JUGAR DESDE CELULAR"**.
2. Se abre `qr_generator.html` con la URL de tu servidor local/desplegado.
3. Escaneás con la cámara del otro celular → entra directo a la partida 1 vs 1.
4. Ambos ponen nombre + avatar → arrancan juntos.

> Requiere que ambos estén en la **misma red WiFi** si corrés local (`http://192.168.x.x:5000`). En producción (Vercel) funciona desde cualquier red.

---

## ☁️ Datos y persistencia

- **Supabase** (PostgreSQL serverless) gratis.
- Tablas: `profiles` (usuarios) + `scores` (puntuaciones por ronda).
- Ranking global = top 10 por `score` descendente.
- Sin cuentas, sin passwords: solo **username único**.

---

## 🚀 Deploy (para que otros jueguen)

### Vercel (gratis, automático)
1. Push a GitHub → Vercel detecta `vercel.json` → deploya.
2. En *Settings → Environment Variables* agregás:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
3. Listo: tenés una URL `https://geosar.vercel.app` para compartir.

### Local (para desarrollo)
```bash
git clone https://github.com/nahueldanieles0/GEOsar.git
cd GEOsar
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # completá tus keys de Supabase
python app.py
# http://127.0.0.1:5000
```

---

## 🛠️ Stack técnico (para curiosos)

| Capa | Tech |
|------|------|
| Backend | Flask (Python 3.11+) |
| DB | Supabase (PostgreSQL) |
| Frontend | HTML/CSS/JS vanilla — **sin build, sin bundler** |
| Mapa | Leaflet.js + OpenStreetMap/Esri |
| Estilos | CSS custom properties, design system inspirado en **OpenClaw** |
| Deploy | Vercel (serverless Python) |

---

## 📁 Estructura del repo

```
GEOsar/
├── app.py                 # Flask + API + cliente embebido
├── requirements.txt       # flask, supabase, python-dotenv
├── vercel.json            # Config Vercel
├── .env.example           # Plantilla de variables
├── README.md              # Este archivo
├── LICENSE                # MIT
├── static/
│   ├── css/geosar.css     # Design system (tokens, componentes, animaciones)
│   └── img/               # 14 fotos panorámicas .jpg
├── templates/
│   └── index.html         # Login, Solo, 1vs1, Ranking, QR
└── qr_generator.html      # Generador QR para compartir
```

---

## 🤝 Contribuir

1. Fork → rama `feature/...` o `fix/...`
2. Commit convencional (`feat:`, `fix:`, `docs:`, `style:`)
3. PR a `main` con capturas si hay cambios visuales
4. CI pasa → merge squash

Ver [CONTRIBUTING.md](CONTRIBUTING.md) para plan de trabajo y Git strategy.

---

## 📄 Licencia

MIT — ver [LICENSE](LICENSE).

---

## 🙏 Créditos

- **Leaflet.js** + **OpenStreetMap/Esri** — mapa
- **OpenClaw** — inspiración del design system y estructura de README
- **Supabase** — backend gratis
- **Capitán Sarmiento** — el pueblo más lindo de la Provincia 🇦🇷

---

<p align="center">
  <sub>Hecho con 🧉 en Argentina · <a href="https://github.com/nahueldanieles0/GEOsar">github.com/nahueldanieles0/GEOsar</a></sub>
</p>