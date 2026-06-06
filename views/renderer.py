# =============================================================================
# views/renderer.py  –  Renderizado del área de simulación
# =============================================================================

import pygame
from config import (
    C, SIM_WIDTH, SCREEN_HEIGHT,
    CENTER_X, CENTER_Y, ROAD_HALF,
    INTER_L, INTER_R, INTER_T, INTER_B,
    LANE_SUR_X, LANE_NORTE_X, LANE_ESTE_Y, LANE_OESTE_Y,
    STOP_SUR, STOP_NORTE, STOP_ESTE, STOP_OESTE,
)
from models.interseccion import Interseccion
from models.vehiculo     import Dir, Estado


class Renderer:
    def __init__(self, surface: pygame.Surface):
        self.surface = surface
        pygame.font.init()
        self.f_dir   = pygame.font.SysFont('Segoe UI', 13, bold=True)
        self.f_mini  = pygame.font.SysFont('Segoe UI', 10)
        self.f_leyenda = pygame.font.SysFont('Segoe UI', 11)
        self._bg = self._crear_fondo()

    # ── Fondo estático ────────────────────────────────────────────────────────
    def _crear_fondo(self) -> pygame.Surface:
        s = pygame.Surface((SIM_WIDTH, SCREEN_HEIGHT))
        s.fill(C['grass'])

        # Vías
        pygame.draw.rect(s, C['road'],
                         (CENTER_X - ROAD_HALF, 0, ROAD_HALF * 2, SCREEN_HEIGHT))
        pygame.draw.rect(s, C['road'],
                         (0, CENTER_Y - ROAD_HALF, SIM_WIDTH, ROAD_HALF * 2))
        pygame.draw.rect(s, C['intersection'],
                         (INTER_L, INTER_T, INTER_R - INTER_L, INTER_B - INTER_T))

        self._lineas_carril(s)
        self._lineas_parada(s)
        self._aceras(s)
        self._flechas_direccion(s)
        self._etiquetas_direccion(s)
        self._leyenda(s)
        return s

    def _lineas_carril(self, s):
        dl, gap = 16, 12
        lw = 2
        y = 0
        while y < SCREEN_HEIGHT:
            if not (INTER_T - 2 <= y <= INTER_B + 2):
                pygame.draw.line(s, C['lane_mark'],
                                 (CENTER_X, y), (CENTER_X, min(y + dl, SCREEN_HEIGHT)), lw)
            y += dl + gap
        x = 0
        while x < SIM_WIDTH:
            if not (INTER_L - 2 <= x <= INTER_R + 2):
                pygame.draw.line(s, C['lane_mark'],
                                 (x, CENTER_Y), (min(x + dl, SIM_WIDTH), CENTER_Y), lw)
            x += dl + gap

    def _lineas_parada(self, s):
        lw = 3
        pygame.draw.line(s, C['stop_line'], (INTER_L, STOP_SUR),   (CENTER_X, STOP_SUR),   lw)
        pygame.draw.line(s, C['stop_line'], (CENTER_X, STOP_NORTE), (INTER_R, STOP_NORTE),  lw)
        pygame.draw.line(s, C['stop_line'], (STOP_ESTE, INTER_T),   (STOP_ESTE, CENTER_Y),  lw)
        pygame.draw.line(s, C['stop_line'], (STOP_OESTE, CENTER_Y), (STOP_OESTE, INTER_B),  lw)

    def _aceras(self, s):
        cw = 5
        c = C['sidewalk']
        pygame.draw.rect(s, c, (CENTER_X - ROAD_HALF - cw, 0, cw, SCREEN_HEIGHT))
        pygame.draw.rect(s, c, (CENTER_X + ROAD_HALF,      0, cw, SCREEN_HEIGHT))
        pygame.draw.rect(s, c, (0, CENTER_Y - ROAD_HALF - cw, SIM_WIDTH, cw))
        pygame.draw.rect(s, c, (0, CENTER_Y + ROAD_HALF,      SIM_WIDTH, cw))

    def _flechas_direccion(self, s):
        """Dibuja flechas en los carriles mostrando el sentido de circulación."""
        col = (180, 180, 180)
        lw  = 2
        hw  = 6   # halfwidth de la cabeza de flecha
        pasos_v = [CENTER_Y - 160, CENTER_Y + 160]  # posiciones y de flechas verticales
        pasos_h = [CENTER_X - 160, CENTER_X + 160]  # posiciones x de flechas horizontales

        for cy in pasos_v:
            if INTER_T - 5 < cy < INTER_B + 5:
                continue
            # Flecha SUR (carril derecho, hacia abajo)
            self._flecha(s, LANE_SUR_X, cy, 'down', col, lw, hw)
            # Flecha NORTE (carril izquierdo, hacia arriba)
            self._flecha(s, LANE_NORTE_X, cy, 'up',   col, lw, hw)

        for cx in pasos_h:
            if INTER_L - 5 < cx < INTER_R + 5:
                continue
            # Flecha ESTE (carril superior, hacia derecha)
            self._flecha(s, cx, LANE_ESTE_Y, 'right', col, lw, hw)
            # Flecha OESTE (carril inferior, hacia izquierda)
            self._flecha(s, cx, LANE_OESTE_Y, 'left',  col, lw, hw)

    def _flecha(self, s, cx, cy, dir_, color, lw, hw):
        if dir_ == 'down':
            pygame.draw.line(s, color, (cx, cy - 10), (cx, cy + 10), lw)
            pygame.draw.line(s, color, (cx, cy + 10), (cx - hw, cy + 3), lw)
            pygame.draw.line(s, color, (cx, cy + 10), (cx + hw, cy + 3), lw)
        elif dir_ == 'up':
            pygame.draw.line(s, color, (cx, cy + 10), (cx, cy - 10), lw)
            pygame.draw.line(s, color, (cx, cy - 10), (cx - hw, cy - 3), lw)
            pygame.draw.line(s, color, (cx, cy - 10), (cx + hw, cy - 3), lw)
        elif dir_ == 'right':
            pygame.draw.line(s, color, (cx - 10, cy), (cx + 10, cy), lw)
            pygame.draw.line(s, color, (cx + 10, cy), (cx + 3, cy - hw), lw)
            pygame.draw.line(s, color, (cx + 10, cy), (cx + 3, cy + hw), lw)
        elif dir_ == 'left':
            pygame.draw.line(s, color, (cx + 10, cy), (cx - 10, cy), lw)
            pygame.draw.line(s, color, (cx - 10, cy), (cx - 3, cy - hw), lw)
            pygame.draw.line(s, color, (cx - 10, cy), (cx - 3, cy + hw), lw)

    def _etiquetas_direccion(self, s):
        """Etiquetas grandes en los extremos de cada vía."""
        pygame.font.init()
        f = pygame.font.SysFont('Segoe UI', 14, bold=True)
        datos = [
            # texto,         color del texto,       x,            y,          alineación
            ('↑  NORTE',   (255, 135, 105), CENTER_X,          16,         'center'),
            ('↓  SUR',     ( 90, 150, 250), CENTER_X,    SCREEN_HEIGHT - 22, 'center'),
            ('→  ESTE',    (105, 230, 160), SIM_WIDTH - 10, CENTER_Y,    'right'),
            ('←  OESTE',   (230, 195, 105), 10,            CENTER_Y,    'left'),
        ]
        for (txt, col, x, y, alin) in datos:
            img = f.render(txt, True, col)
            if alin == 'center': x -= img.get_width() // 2
            elif alin == 'right': x -= img.get_width()
            # Fondo semitransparente
            bg = pygame.Surface((img.get_width() + 8, img.get_height() + 4), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 140))
            s.blit(bg,  (x - 4, y - 2))
            s.blit(img, (x, y))

    def _leyenda(self, s):
        """Leyenda de colores en la esquina inferior izquierda."""
        f  = pygame.font.SysFont('Segoe UI', 10)
        items = [
            ('▮ Autos → Sur  ↓',  ( 90, 150, 250)),
            ('▮ Autos → Norte ↑', (255, 135, 105)),
            ('▮ Autos → Este  →', (105, 230, 160)),
            ('▮ Autos → Oeste ←', (230, 195, 105)),
        ]
        bx, by = 8, SCREEN_HEIGHT - 10 - len(items) * 14
        bg = pygame.Surface((148, len(items) * 14 + 8), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 160))
        s.blit(bg, (bx - 3, by - 3))
        for i, (txt, col) in enumerate(items):
            img = f.render(txt, True, col)
            s.blit(img, (bx, by + i * 14))

    # ── Dibujado por frame ────────────────────────────────────────────────────
    def draw(self, interseccion: Interseccion):
        self.surface.blit(self._bg, (0, 0))
        self._indicadores_cola(interseccion)

        # Vehículos: los de la intersección encima del resto
        normales   = [v for v in interseccion.vehiculos if not v.en_interseccion()]
        en_cruce   = [v for v in interseccion.vehiculos if     v.en_interseccion()]
        for v in normales + en_cruce:
            v.draw(self.surface)

        interseccion.semaforo.draw(self.surface)
        self._contadores_carril(interseccion)
        self._efectos_colision(interseccion)

        # Separador panel
        pygame.draw.line(self.surface, (38, 52, 78),
                         (SIM_WIDTH, 0), (SIM_WIDTH, SCREEN_HEIGHT), 2)

    def _indicadores_cola(self, interseccion: Interseccion):
        unit = 10
        def cola(d):
            return sum(1 for v in interseccion.vehiculos
                       if v.direccion == d and v.estado == Estado.ESPERANDO
                       and v.antes_de_interseccion())

        configs = [
            (Dir.SUR,   C['queue_ns'], INTER_L - 13, INTER_T,    8, 'up'),
            (Dir.NORTE, C['queue_ns'], INTER_R +  5, INTER_B,    8, 'down'),
            (Dir.ESTE,  C['queue_ew'], INTER_L,       INTER_T-13, 8, 'left'),
            (Dir.OESTE, C['queue_ew'], INTER_R,       INTER_B+ 5, 8, 'right'),
        ]
        for (d, col, bx, by, bw, ori) in configs:
            n = cola(d)
            if n == 0: continue
            largo = n * unit
            if ori == 'up':    r = pygame.Rect(bx, by - largo, bw, largo)
            elif ori == 'down': r = pygame.Rect(bx, by,         bw, largo)
            elif ori == 'left': r = pygame.Rect(bx - largo, by, largo, bw)
            else:               r = pygame.Rect(bx, by,        largo, bw)
            pygame.draw.rect(self.surface, col, r, border_radius=3)

    def _contadores_carril(self, interseccion: Interseccion):
        """Muestra contadores de autos en cada carril cerca del borde de la pantalla."""
        f = self.f_dir
        conteos = [
            (Dir.SUR,   CENTER_X + 28, 28,                  ( 90, 150, 250)),
            (Dir.NORTE, CENTER_X - 65, SCREEN_HEIGHT - 30,  (255, 135, 105)),
            (Dir.ESTE,  SIM_WIDTH - 90, CENTER_Y + 28,      (105, 230, 160)),
            (Dir.OESTE, 8,              CENTER_Y - 42,       (230, 195, 105)),
        ]
        for (d, x, y, col) in conteos:
            n   = sum(1 for v in interseccion.vehiculos if v.direccion == d)
            txt = f'{n} auto{"s" if n != 1 else ""}'
            img = f.render(txt, True, col)
            bg  = pygame.Surface((img.get_width() + 8, img.get_height() + 4),
                                 pygame.SRCALPHA)
            bg.fill((0, 0, 0, 170))
            self.surface.blit(bg,  (x - 4, y - 2))
            self.surface.blit(img, (x, y))

    def _efectos_colision(self, interseccion: Interseccion):
        for v in interseccion.vehiculos:
            if v.colliding:
                r = v.rect.inflate(8, 8)
                s = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
                s.fill((255, 60, 60, 100))
                self.surface.blit(s, r.topleft)
