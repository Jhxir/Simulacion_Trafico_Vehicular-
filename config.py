# =============================================================================
# config.py  –  Constantes globales del proyecto
# =============================================================================

# ── Pantalla ──────────────────────────────────────────────────────────────────
SCREEN_WIDTH  = 1180
SCREEN_HEIGHT = 720
SIM_WIDTH     = 760    # área de simulación (izquierda)
PANEL_WIDTH   = SCREEN_WIDTH - SIM_WIDTH   # 420 px — panel de estadísticas
FPS           = 60
TITLE         = "Simulacion de Trafico Vehicular — Sistema Inteligente de Semaforos"

# ── Escala realista ───────────────────────────────────────────────────────────
PX_TO_KMH = 0.50   # 1 px/s  ≈  0.5 km/h  →  max 90 px/s = 45 km/h

# ── Colores ───────────────────────────────────────────────────────────────────
C = {
    'bg':            (30,  34,  42),
    'grass':         (38,  82,  38),
    'road':          (58,  60,  65),
    'intersection':  (72,  74,  80),
    'lane_mark':     (220, 220, 220),
    'stop_line':     (255, 255, 255),
    'sidewalk':      (150, 132, 100),

    'light_red':     (220,  50,  50),
    'light_yellow':  (220, 200,  50),
    'light_green':   ( 50, 210,  90),
    'light_off':     ( 40,  40,  40),
    'light_housing': ( 18,  18,  18),

    'panel_bg':      ( 12,  16,  26),
    'card_bg':       ( 20,  26,  42),
    'card_border':   ( 45,  65, 100),
    'text':          (210, 215, 225),
    'text_header':   ( 80, 185, 255),
    'text_value':    (255, 255, 150),
    'text_dim':      (110, 115, 130),
    'sep':           ( 38,  52,  78),

    'collision':     (255,  40,  40),
    'v_sur':   [(  70, 130, 230), ( 90, 150, 250), ( 55, 115, 210), (110, 165, 255)],
    'v_norte': [(230, 100,  70), (250, 120,  90), (200,  80,  50), (255, 135, 105)],
    'v_este':  [( 70, 195, 130), ( 90, 215, 150), ( 55, 170, 110), (105, 230, 160)],
    'v_oeste': [(200, 160,  70), (220, 180,  90), (175, 140,  55), (230, 195, 105)],

    'cong_bajo':  ( 40, 180,  90),
    'cong_medio': (220, 180,  40),
    'cong_alto':  (220,  60,  60),
    'queue_ns':   ( 80, 155, 255),
    'queue_ew':   (255, 140,  55),
}

# ── Geometría de la intersección ──────────────────────────────────────────────
CENTER_X = SIM_WIDTH  // 2    # 380
CENTER_Y = SCREEN_HEIGHT // 2 # 360
ROAD_HALF = 46

INTER_L = CENTER_X - ROAD_HALF
INTER_R = CENTER_X + ROAD_HALF
INTER_T = CENTER_Y - ROAD_HALF
INTER_B = CENTER_Y + ROAD_HALF

LANE_SUR_X   = CENTER_X + 22
LANE_NORTE_X = CENTER_X - 22
LANE_ESTE_Y  = CENTER_Y - 22
LANE_OESTE_Y = CENTER_Y + 22

STOP_SUR   = INTER_T
STOP_NORTE = INTER_B
STOP_ESTE  = INTER_L
STOP_OESTE = INTER_R

# ── Vehículos ─────────────────────────────────────────────────────────────────
VEH_W      = 18
VEH_L      = 33
VEH_GAP    = 6
MAX_SPEED  = 90.0
MIN_SPEED  = 50.0
ACCEL      = 70.0
DECEL      = 200.0
BRAKE_DIST = 85.0

# ── Semáforos ─────────────────────────────────────────────────────────────────
BASE_GREEN_NS   = 18.0
BASE_GREEN_EW   = 18.0
YELLOW_DUR      = 3.0
MIN_GREEN       = 8.0
MAX_GREEN       = 50.0
ADAPTIVE_INTERVAL = 8.0

# ── Escenarios (incluye Hora Pico) ────────────────────────────────────────────
# rate_ns / rate_ew = vehículos por segundo por carril
SCENARIOS = {
    # rate = vehículos por segundo por carril
    # Congestión se muestra con COLAS en semáforo, no con densidad de autos
    'low':       {'name': 'TRAFICO BAJO',  'rate_ns': 0.08, 'rate_ew': 0.08},  # ~4 autos en pantalla
    'medium':    {'name': 'TRAFICO MEDIO', 'rate_ns': 0.28, 'rate_ew': 0.28},  # ~12 autos, colas de 2-3
    'high':      {'name': 'TRAFICO ALTO',  'rate_ns': 0.55, 'rate_ew': 0.55},  # ~22 autos, colas de 5-7
    'hora_pico': {'name': 'HORA PICO',     'rate_ns': 0.90, 'rate_ew': 0.08},  # NS saturado, EW vacío
}
DEFAULT_SCENARIO = 'medium'

# ── Límites ───────────────────────────────────────────────────────────────────
MAX_VEHICLES  = 28    # máximo realista — congestion via colas no via densidad
STATS_HISTORY = 300
