# =============================================================================
# controllers/adaptive_controller.py  –  Ajuste adaptativo de semáforos
# =============================================================================

from config import ADAPTIVE_INTERVAL
from models.semaforo import Semaforo


class AdaptiveController:
    """
    Revisa las colas de los ejes NS y EW cada ADAPTIVE_INTERVAL segundos
    y ajusta las duraciones verdes del semáforo para reducir congestión.
    """

    def __init__(self, semaforo: Semaforo):
        self.semaforo = semaforo
        self._timer   = 0.0
        self.ajustes_realizados = 0
        self.log: list[dict] = []   # registro de decisiones

    def update(self, dt: float, cola_ns: int, cola_ew: int):
        """
        Llamar cada frame.

        Args:
            dt:      tiempo del frame (s).
            cola_ns: cantidad de vehículos esperando en eje NS.
            cola_ew: cantidad de vehículos esperando en eje EW.
        """
        self._timer += dt
        if self._timer >= ADAPTIVE_INTERVAL:
            self._timer = 0.0
            self._ajustar(cola_ns, cola_ew)

    def _ajustar(self, cola_ns: int, cola_ew: int):
        """Calcula y aplica las nuevas duraciones verde."""
        antes_ns = self.semaforo.dur_ns_verde
        antes_ew = self.semaforo.dur_ew_verde

        self.semaforo.ajustar_duraciones(cola_ns, cola_ew)

        despues_ns = self.semaforo.dur_ns_verde
        despues_ew = self.semaforo.dur_ew_verde

        # Registrar si hubo cambio significativo
        if abs(antes_ns - despues_ns) > 0.5 or abs(antes_ew - despues_ew) > 0.5:
            self.ajustes_realizados += 1
            self.log.append({
                'cola_ns':  cola_ns,
                'cola_ew':  cola_ew,
                'dur_ns':   despues_ns,
                'dur_ew':   despues_ew,
                'ajuste':   self.ajustes_realizados,
            })
            # Limitar log en memoria
            if len(self.log) > 200:
                self.log.pop(0)
