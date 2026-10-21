# 🗺️ Plan de Trabajo y Organización: GEOsar

Para avanzar de manera eficiente y evitar conflictos de código (*merge conflicts*), el proyecto se divide en dos áreas de responsabilidad. El objetivo inmediato es la **modularización**: extraer la lógica y la interfaz de `app.py` para permitir el trabajo paralelo.

## 🛠️ División de Responsabilidades

### 🟦 Backend y Lógica (El "Motor")
**Objetivo:** Robustez, organización y escalabilidad del servidor.
- **Refactorización:** 
    - Extraer `LOCATIONS` a un archivo independiente (ej. `locations.py` o `locations.json`).
    - Mover funciones de cálculo (`haversine`, `compute_score`) a `utils.py`.
- **Nuevas Funcionalidades:**
    - Sistema de Rondas (sets de ubicaciones).
    - Gestión de Puntaje Total por sesión.
    - Optimización de endpoints de la API.

### 🟩 Frontend y UX (La "Cara")
**Objetivo:** Interfaz moderna y experiencia de usuario fluida.
- **Refactorización:** 
    - Mover el HTML, CSS y JS embebido en `app.py` a archivos independientes en `/templates` y `/static`.
- **Nuevas Funcionalidades:**
    - Diseño responsivo (Mobile First).
    - Animaciones de revelación y barra de progreso de juego.
    - Mejoras en la interacción con el mapa de Leaflet.

---

## 🚀 Flujo de Trabajo

### 1. Contrato de API
Se acuerdan los nombres de los campos JSON enviados y recibidos. Cualquier cambio en el esquema de datos debe ser consensuado antes de implementarse.

### 2. Estrategia de Git
Se evita el trabajo directo sobre `main`. Se utilizan ramas por funcionalidad:
- **Backend:** `feature/backend-logic`
- **Frontend:** `feature/frontend-ui`
- **Flujo:** Rama de funcionalidad $\rightarrow$ Pruebas $\rightarrow$ Merge a `main`.

### 3. Estructura de Archivos Objetivo
```text
GEOsar/
├── app.py             # Rutas y orquestación
├── utils.py           # Cálculos matemáticos y lógica
├── locations.py       # Base de datos de ubicaciones
├── static/
│   ├── css/           # Estilos
│   ├── js/            # Lógica del cliente
│   └── img/           # Imágenes del pueblo
└── templates/
    └── index.html     # Estructura HTML
```
