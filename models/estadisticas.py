# =============================================================================
# models/estadisticas.py  –  Recolección y almacenamiento de métricas
# =============================================================================

from collections import deque
from config import STATS_HISTORY


class Estadisticas:
    """
    Registra y agrega métricas de la simulación en tiempo real.
    Los historiales son colas de longitud fija para las gráficas.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        # ── Contadores globales ───────────────────────────────────────────────
        self.total_vehiculos_generados  = 0
        self.total_vehiculos_completados= 0  # llegaron al otro extremo
        self.total_colisiones           = 0
        self.suma_tiempos_espera        = 0.0
        self.suma_tiempos_viaje         = 0.0
        self.tiempo_simulacion          = 0.0

        # ── Estado instantáneo ────────────────────────────────────────────────
        self.cola_ns   = 0    # vehículos esperando en eje Norte-Sur
        self.cola_ew   = 0    # vehículos esperando en eje Este-Oeste
        self.vehiculos_activos = 0

        # ── Historial (series temporales para gráficas) ───────────────────────
        maxlen = STATS_HISTORY
        self.h_cola_ns      = deque(maxlen=maxlen)
        self.h_cola_ew      = deque(maxlen=maxlen)
        self.h_throughput   = deque(maxlen=maxlen)  # veh/min
        self.h_espera_media = deque(maxlen=maxlen)
        self.h_colisiones   = deque(maxlen=maxlen)
        self.h_tiempo       = deque(maxlen=maxlen)  # timestamps (segundos)

        # Contador temporal para calcular throughput en ventana de 1 minuto
        self._completados_ventana = deque(maxlen=60)
        self._ultimo_sample = 0.0

    # ── Registro de eventos ───────────────────────────────────────────────────
    def vehiculo_generado(self):
        self.total_vehiculos_generados += 1

    def vehiculo_completado(self, wait_time: float, travel_time: float):
        self.total_vehiculos_completados += 1
        self.suma_tiempos_espera += wait_time
        self.suma_tiempos_viaje  += travel_time
        self._completados_ventana.append(self.tiempo_simulacion)

    def colision_detectada(self):
        self.total_colisiones += 1

    # ── Actualización periódica ───────────────────────────────────────────────
    def update(self, dt: float, cola_ns: int, cola_ew: int, activos: int):
        """
        Actualiza los contadores y toma una muestra cada segundo.

        Args:
            dt:     tiempo del frame.
            cola_ns:  vehículos en cola eje NS.
            cola_ew:  vehículos en cola eje EW.
            activos:  vehículos totales en pantalla.
        """
        self.tiempo_simulacion += dt
        self.cola_ns = cola_ns
        self.cola_ew = cola_ew
        self.vehiculos_activos = activos

        # Sample cada ~1 segundo
        if self.tiempo_simulacion - self._ultimo_sample >= 1.0:
            self._ultimo_sample = self.tiempo_simulacion
            self._tomar_muestra()

    def _tomar_muestra(self):
        t = self.tiempo_simulacion
        self.h_tiempo.append(t)
        self.h_cola_ns.append(self.cola_ns)
        self.h_cola_ew.append(self.cola_ew)
        self.h_throughput.append(self._calc_throughput())
        self.h_espera_media.append(self.espera_media)
        self.h_colisiones.append(self.total_colisiones)

    def _calc_throughput(self) -> float:
        """Vehículos completados en el último minuto (ventana deslizante)."""
        t = self.tiempo_simulacion
        recientes = sum(1 for ts in self._completados_ventana if t - ts <= 60.0)
        return recientes

    # ── Propiedades derivadas ─────────────────────────────────────────────────
    @property
    def espera_media(self) -> float:
        if self.total_vehiculos_completados == 0:
            return 0.0
        return self.suma_tiempos_espera / self.total_vehiculos_completados

    @property
    def throughput_actual(self) -> float:
        return self._calc_throughput()

    @property
    def nivel_congestion(self) -> str:
        cola_total = self.cola_ns + self.cola_ew
        if cola_total < 6:   return 'BAJO'
        if cola_total < 14:  return 'MEDIO'
        return 'ALTO'

    @property
    def color_congestion(self):
        nivel = self.nivel_congestion
        if nivel == 'BAJO':  return (50,  200, 100)
        if nivel == 'MEDIO': return (220, 180,  50)
        return                      (220,  50,  50)

    # ── Exportar resumen ──────────────────────────────────────────────────────
    def resumen(self) -> dict:
        return {
            'tiempo':        round(self.tiempo_simulacion, 1),
            'generados':     self.total_vehiculos_generados,
            'completados':   self.total_vehiculos_completados,
            'activos':       self.vehiculos_activos,
            'cola_ns':       self.cola_ns,
            'cola_ew':       self.cola_ew,
            'espera_media':  round(self.espera_media, 2),
            'throughput':    round(self.throughput_actual, 1),
            'colisiones':    self.total_colisiones,
            'congestion':    self.nivel_congestion,
        }
