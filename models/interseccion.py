# =============================================================================
# models/interseccion.py  –  Gestión de vehículos, semáforo y colisiones
# =============================================================================

import pygame
from config import (
    INTER_L, INTER_R, INTER_T, INTER_B,
    LANE_SUR_X, LANE_NORTE_X, LANE_ESTE_Y, LANE_OESTE_Y,
    VEH_GAP,
)
from models.vehiculo import Vehiculo, Dir, Estado
from models.semaforo  import Semaforo
from models.estadisticas import Estadisticas


class Interseccion:
    """
    Núcleo de la simulación.
    Contiene y actualiza todos los vehículos, el semáforo y las estadísticas.
    """

    def __init__(self):
        self.vehiculos: list[Vehiculo] = []
        self.semaforo  = Semaforo()
        self.stats     = Estadisticas()
        self._colisiones_registradas: set[frozenset] = set()

    # ── API pública ───────────────────────────────────────────────────────────
    def agregar_vehiculo(self, v: Vehiculo):
        self.vehiculos.append(v)
        self.stats.vehiculo_generado()

    def reset(self):
        self.vehiculos.clear()
        self.stats.reset()
        self._colisiones_registradas.clear()

    # ── Bucle de actualización ────────────────────────────────────────────────
    def update(self, dt: float):
        self.semaforo.update(dt)
        self._actualizar_vehiculos(dt)
        self._detectar_colisiones()
        self._retirar_salidos()

        # Calcular colas y actualizar estadísticas
        cola_ns, cola_ew = self._contar_colas()
        self.stats.update(dt, cola_ns, cola_ew, len(self.vehiculos))

    def _actualizar_vehiculos(self, dt: float):
        """Actualiza cada vehículo pasándole el vehículo adelante y el estado del semáforo."""
        # Agrupar y ordenar por carril
        carriles: dict[int, list[Vehiculo]] = {
            Dir.SUR: [], Dir.NORTE: [], Dir.ESTE: [], Dir.OESTE: []
        }
        for v in self.vehiculos:
            carriles[v.direccion].append(v)

        # Ordenar cada carril para determinar el "vehículo adelante"
        # SUR:   mayor y está adelante  -> ordenar por y descending
        # NORTE: menor y está adelante  -> ordenar por y ascending
        # ESTE:  mayor x está adelante  -> ordenar por x descending
        # OESTE: menor x está adelante  -> ordenar por x ascending
        orden = {
            Dir.SUR:   lambda v: -v.y,
            Dir.NORTE: lambda v:  v.y,
            Dir.ESTE:  lambda v: -v.x,
            Dir.OESTE: lambda v:  v.x,
        }
        for d, lst in carriles.items():
            lst.sort(key=orden[d])

        # Actualizar cada vehículo
        for d, lst in carriles.items():
            luz_roja = self.semaforo.ns_rojo if d in (Dir.SUR, Dir.NORTE) \
                       else self.semaforo.ew_rojo
            for i, v in enumerate(lst):
                adelante = lst[i - 1] if i > 0 else None
                # Vehículo adelante sólo vale si realmente está por delante
                if adelante is not None:
                    gap = v.gap_a_adelante(adelante)
                    if gap < 0:  # adelante realmente está detrás
                        adelante = None
                v.update(dt, luz_roja, adelante)

    # ── Colisiones ────────────────────────────────────────────────────────────
    def _detectar_colisiones(self):
        """Detecta colisiones en la zona de intersección entre carriles cruzados."""
        # Sólo consideramos vehículos dentro de la intersección
        en_inter = [v for v in self.vehiculos if v.en_interseccion()]

        # Resetear flag de colisión
        for v in self.vehiculos:
            v.colliding = False

        for i in range(len(en_inter)):
            for j in range(i + 1, len(en_inter)):
                va, vb = en_inter[i], en_inter[j]
                # Colisión sólo entre ejes perpendiculares
                if _ejes_distintos(va.direccion, vb.direccion):
                    if va.rect.inflate(2, 2).colliderect(vb.rect.inflate(2, 2)):
                        va.colliding = True
                        vb.colliding = True
                        par = frozenset({va.id, vb.id})
                        if par not in self._colisiones_registradas:
                            self._colisiones_registradas.add(par)
                            self.stats.colision_detectada()

    # ── Limpieza ──────────────────────────────────────────────────────────────
    def _retirar_salidos(self):
        """Elimina vehículos que salieron de la pantalla y registra sus métricas."""
        activos = []
        for v in self.vehiculos:
            if v.estado == Estado.SALIDO:
                self.stats.vehiculo_completado(v.wait_time, v.travel_time)
            else:
                activos.append(v)
        self.vehiculos = activos

    # ── Colas ─────────────────────────────────────────────────────────────────
    def _contar_colas(self) -> tuple[int, int]:
        """Retorna (cola_ns, cola_ew): vehículos detenidos por semáforo rojo."""
        ns = sum(1 for v in self.vehiculos
                 if v.direccion in (Dir.SUR, Dir.NORTE) and
                    v.estado == Estado.ESPERANDO and v.antes_de_interseccion())
        ew = sum(1 for v in self.vehiculos
                 if v.direccion in (Dir.ESTE, Dir.OESTE) and
                    v.estado == Estado.ESPERANDO and v.antes_de_interseccion())
        return ns, ew

    def cola_ns(self) -> int:
        ns, _ = self._contar_colas()
        return ns

    def cola_ew(self) -> int:
        _, ew = self._contar_colas()
        return ew

    def vehiculos_en_carril(self, direccion: int) -> list[Vehiculo]:
        return [v for v in self.vehiculos if v.direccion == direccion]


# ── Función auxiliar ──────────────────────────────────────────────────────────
def _ejes_distintos(d1: int, d2: int) -> bool:
    """True si d1 y d2 pertenecen a ejes perpendiculares (NS vs EW)."""
    ns = {Dir.SUR, Dir.NORTE}
    ew = {Dir.ESTE, Dir.OESTE}
    return (d1 in ns and d2 in ew) or (d1 in ew and d2 in ns)
