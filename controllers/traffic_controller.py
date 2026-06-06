# =============================================================================
# controllers/traffic_controller.py  –  Generación de vehículos y escenarios
# =============================================================================

import random
from config import SCENARIOS, DEFAULT_SCENARIO, MAX_VEHICLES, SIM_WIDTH, SCREEN_HEIGHT, VEH_L, VEH_GAP
from models.vehiculo     import Vehiculo, Dir
from models.interseccion import Interseccion
from controllers.adaptive_controller import AdaptiveController


class TrafficController:
    """
    Gestiona la generación de vehículos según el escenario activo
    y coordina el ciclo de actualización de la intersección.
    """

    def __init__(self, interseccion: Interseccion):
        self.interseccion = interseccion
        self.adaptive     = AdaptiveController(interseccion.semaforo)

        # Escenario activo
        self._escenario_key = DEFAULT_SCENARIO
        self._cargar_escenario(DEFAULT_SCENARIO)

        # Acumuladores de tiempo para spawn (un por dirección)
        self._spawn_timers: dict[int, float] = {
            Dir.SUR: 0.0, Dir.NORTE: 0.0,
            Dir.ESTE: 0.0, Dir.OESTE: 0.0,
        }

        self._tiempo_total = 0.0

    # ── Escenarios ────────────────────────────────────────────────────────────
    def set_escenario(self, key: str):
        if key in SCENARIOS and key != self._escenario_key:
            self._escenario_key = key
            self._cargar_escenario(key)

    def _cargar_escenario(self, key: str):
        cfg = SCENARIOS[key]
        # Intervalo entre spawns = 1 / tasa (s)
        self._intervalo_ns = 1.0 / cfg['rate_ns']
        self._intervalo_ew = 1.0 / cfg['rate_ew']

    @property
    def escenario_nombre(self) -> str:
        return SCENARIOS[self._escenario_key]['name']

    @property
    def escenario_key(self) -> str:
        return self._escenario_key

    # ── Actualización ─────────────────────────────────────────────────────────
    def update(self, dt: float):
        self._tiempo_total += dt

        # Actualizar intersección (semáforo + vehículos)
        self.interseccion.update(dt)

        # Actualizar controlador adaptativo
        cola_ns = self.interseccion.cola_ns()
        cola_ew = self.interseccion.cola_ew()
        self.adaptive.update(dt, cola_ns, cola_ew)

        # Generar vehículos
        self._spawn(dt)

    def _spawn(self, dt: float):
        """Genera nuevos vehículos según la tasa del escenario."""
        total = len(self.interseccion.vehiculos)
        if total >= MAX_VEHICLES:
            return

        # NS: SUR y NORTE
        for d, intervalo in [
            (Dir.SUR,   self._intervalo_ns),
            (Dir.NORTE, self._intervalo_ns),
            (Dir.ESTE,  self._intervalo_ew),
            (Dir.OESTE, self._intervalo_ew),
        ]:
            self._spawn_timers[d] += dt
            if self._spawn_timers[d] >= intervalo:
                self._spawn_timers[d] -= intervalo
                if total < MAX_VEHICLES and self._espacio_libre(d):
                    v = Vehiculo(d)
                    self.interseccion.agregar_vehiculo(v)
                    total += 1

    def _espacio_libre(self, direccion: int) -> bool:
        """
        Comprueba si hay espacio libre en el carril antes de generar un vehículo.
        Se bloquea sólo si el CENTRO del vehículo más próximo al borde aún
        está dentro del margen mínimo de separación (VEH_L + VEH_GAP).
        """
        MARGEN = VEH_L + VEH_GAP   # ~39 px — separación mínima entre centros
        for v in self.interseccion.vehiculos:
            if v.direccion != direccion:
                continue
            if direccion == Dir.SUR   and v.y < MARGEN:
                return False
            if direccion == Dir.NORTE and v.y > SCREEN_HEIGHT - MARGEN:
                return False
            if direccion == Dir.ESTE  and v.x < MARGEN:
                return False
            if direccion == Dir.OESTE and v.x > SIM_WIDTH - MARGEN:
                return False
        return True

    # ── Reset ─────────────────────────────────────────────────────────────────
    def reset(self):
        self.interseccion.reset()
        self._spawn_timers = {d: 0.0 for d in self._spawn_timers}
        self._tiempo_total = 0.0
