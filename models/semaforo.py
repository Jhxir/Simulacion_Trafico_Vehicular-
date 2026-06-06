# =============================================================================
# models/semaforo.py  –  Semáforo con fases NS / EW y lógica adaptativa
# =============================================================================

import pygame
from config import (
    C, BASE_GREEN_NS, BASE_GREEN_EW, YELLOW_DUR,
    MIN_GREEN, MAX_GREEN,
    CENTER_X, CENTER_Y, INTER_L, INTER_R, INTER_T, INTER_B,
)


# ── Estados del semáforo ──────────────────────────────────────────────────────
class Fase:
    NS_VERDE   = 0   # Norte-Sur en verde, Este-Oeste en rojo
    NS_AMARILLO= 1   # Norte-Sur en amarillo
    EW_VERDE   = 2   # Este-Oeste en verde, Norte-Sur en rojo
    EW_AMARILLO= 3   # Este-Oeste en amarillo

    NOMBRES = {0: 'NS Verde', 1: 'NS Amarillo',
               2: 'EW Verde', 3: 'EW Amarillo'}


class Semaforo:
    """
    Semáforo de cuatro vías que controla el eje NS y el eje EW.
    Expone métodos para saber si cada eje está en rojo y para adaptar
    duraciones según la congestión.
    """

    def __init__(self):
        self.fase       = Fase.NS_VERDE
        self.timer      = 0.0          # tiempo transcurrido en la fase actual

        # Duraciones ajustables por el controlador adaptativo
        self.dur_ns_verde   = BASE_GREEN_NS
        self.dur_ew_verde   = BASE_GREEN_EW
        self.dur_amarillo   = YELLOW_DUR

        # Historial de cambios (para estadísticas)
        self.cambios: list[dict] = []
        self._tiempo_total = 0.0

    # ── Consultas de estado ───────────────────────────────────────────────────
    @property
    def ns_rojo(self) -> bool:
        """True cuando el eje Norte-Sur debe detenerse."""
        return self.fase in (Fase.EW_VERDE, Fase.EW_AMARILLO)

    @property
    def ew_rojo(self) -> bool:
        """True cuando el eje Este-Oeste debe detenerse."""
        return self.fase in (Fase.NS_VERDE, Fase.NS_AMARILLO)

    @property
    def fase_nombre(self) -> str:
        return Fase.NOMBRES[self.fase]

    @property
    def tiempo_restante(self) -> float:
        """Segundos que le quedan a la fase actual."""
        dur = self._duracion_fase_actual()
        return max(0.0, dur - self.timer)

    def _duracion_fase_actual(self) -> float:
        if self.fase == Fase.NS_VERDE:    return self.dur_ns_verde
        if self.fase == Fase.NS_AMARILLO: return self.dur_amarillo
        if self.fase == Fase.EW_VERDE:    return self.dur_ew_verde
        if self.fase == Fase.EW_AMARILLO: return self.dur_amarillo
        return self.dur_ns_verde

    # ── Actualización ─────────────────────────────────────────────────────────
    def update(self, dt: float):
        self.timer         += dt
        self._tiempo_total += dt

        if self.timer >= self._duracion_fase_actual():
            self._siguiente_fase()

    def _siguiente_fase(self):
        """Avanza al siguiente estado del ciclo de semáforo."""
        self.cambios.append({
            'fase':   self.fase,
            'tiempo': self._tiempo_total,
        })
        self.timer = 0.0
        self.fase  = (self.fase + 1) % 4

    # ── API adaptativa ────────────────────────────────────────────────────────
    def ajustar_duraciones(self, cola_ns: int, cola_ew: int):
        """
        Ajusta duraciones verde con cambios graduales (máx 4 s por ciclo).
        Sólo actúa cuando hay un desequilibrio claro (>50% de diferencia).
        """
        # Sin presión: volver suavemente a base
        if cola_ns == 0 and cola_ew == 0:
            self._set_verde_ns(self.dur_ns_verde + min(2.0, BASE_GREEN_NS - self.dur_ns_verde))
            self._set_verde_ew(self.dur_ew_verde + min(2.0, BASE_GREEN_EW - self.dur_ew_verde))
            return

        ratio = cola_ns / max(1, cola_ew)   # cuántas veces más cola tiene NS vs EW

        if ratio > 1.5:
            # NS tiene mucho más cola → darle más tiempo verde, recortar EW
            delta = min(4.0, (ratio - 1.0) * 1.5)
            self._set_verde_ns(min(MAX_GREEN, self.dur_ns_verde + delta))
            self._set_verde_ew(max(MIN_GREEN, self.dur_ew_verde - delta))
        elif cola_ew > 0 and ratio < 0.67:
            # EW tiene mucho más cola → darle más tiempo, recortar NS
            delta = min(4.0, (cola_ew / max(1, cola_ns) - 1.0) * 1.5)
            self._set_verde_ns(max(MIN_GREEN, self.dur_ns_verde - delta))
            self._set_verde_ew(min(MAX_GREEN, self.dur_ew_verde + delta))

    def _set_verde_ns(self, valor: float):
        self.dur_ns_verde = round(valor, 1)

    def _set_verde_ew(self, valor: float):
        self.dur_ew_verde = round(valor, 1)

    # ── Dibujado ──────────────────────────────────────────────────────────────
    def draw(self, surface: pygame.Surface):
        """Dibuja las cuatro cajas de semáforo en las esquinas de la intersección."""
        # Posiciones de las cuatro cajas (esquinas)
        positions = [
            (INTER_L - 26, INTER_T - 26, 'NS'),   # esquina NW -> controla SUR
            (INTER_R +  4, INTER_T - 26, 'EW'),   # esquina NE -> controla OESTE
            (INTER_L - 26, INTER_B +  4, 'EW'),   # esquina SW -> controla ESTE
            (INTER_R +  4, INTER_B +  4, 'NS'),   # esquina SE -> controla NORTE
        ]

        for (bx, by, eje) in positions:
            self._draw_box(surface, bx, by, eje)

    def _draw_box(self, surface: pygame.Surface, bx: int, by: int, eje: str):
        """Dibuja una caja de semáforo (3 luces verticales)."""
        caja_w, caja_h = 20, 54
        r = 7    # radio de cada luz

        # Carcasa
        pygame.draw.rect(surface, C['light_housing'],
                         (bx, by, caja_w, caja_h), border_radius=4)

        # Determinar estado de cada luz según eje
        if eje == 'NS':
            rojo    = self.ns_rojo
            amarillo= self.fase == Fase.NS_AMARILLO
            verde   = not rojo and not amarillo
        else:  # EW
            rojo    = self.ew_rojo
            amarillo= self.fase == Fase.EW_AMARILLO
            verde   = not rojo and not amarillo

        cx = bx + caja_w // 2
        luces = [
            (cx, by +  9, C['light_red']    if rojo    else C['light_off']),
            (cx, by + 27, C['light_yellow'] if amarillo else C['light_off']),
            (cx, by + 45, C['light_green']  if verde    else C['light_off']),
        ]

        for (lx, ly, lc) in luces:
            pygame.draw.circle(surface, lc, (lx, ly), r)
            pygame.draw.circle(surface, (0, 0, 0), (lx, ly), r, 1)

    def info(self) -> dict:
        """Retorna un diccionario con el estado actual para el HUD."""
        return {
            'fase':      self.fase_nombre,
            'dur_ns':    self.dur_ns_verde,
            'dur_ew':    self.dur_ew_verde,
            'restante':  round(self.tiempo_restante, 1),
            'ns_rojo':   self.ns_rojo,
            'ew_rojo':   self.ew_rojo,
        }
