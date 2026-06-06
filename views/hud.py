# =============================================================================
# views/hud.py  –  Panel de control  (congestión basada en velocidad real)
# =============================================================================

import pygame
from config import (
    C, SCREEN_WIDTH, SCREEN_HEIGHT, SIM_WIDTH, PANEL_WIDTH,
    SCENARIOS, PX_TO_KMH, MAX_SPEED,
)
from models.vehiculo import Estado
from controllers.traffic_controller import TrafficController

# ── Paleta ────────────────────────────────────────────────────────────────────
BG      = ( 12,  16,  26)
CARD    = ( 20,  26,  44)
CARD_BD = ( 40,  58,  92)
SEP     = ( 32,  48,  72)
TXT     = (210, 215, 228)
DIM     = (105, 112, 130)
AZUL    = ( 70, 182, 255)
BLANCO  = (238, 242, 255)

# Colores para nivel de flujo (basado en velocidad)
FLUJO = {
    'LIBRE':        (40,  200,  90,  'Sin congestión — flujo libre'),
    'FLUIDO':       (120, 210,  60,  'Tráfico normal — fluye bien'),
    'MODERADO':     (220, 190,  40,  'Algo de congestión — esperas'),
    'CONGESTIONADO':(210,  55,  55,  'Congestión severa — colas largas'),
}


class HUD:
    def __init__(self, surface: pygame.Surface, controller: TrafficController):
        self.surface    = surface
        self.controller = controller

        pygame.font.init()
        self.F = {
            'titulo':  pygame.font.SysFont('Segoe UI', 13, bold=True),
            'sec':     pygame.font.SysFont('Segoe UI', 11, bold=True),
            'label':   pygame.font.SysFont('Segoe UI', 10),
            'val':     pygame.font.SysFont('Consolas', 20, bold=True),
            'val_md':  pygame.font.SysFont('Consolas', 14, bold=True),
            'mini':    pygame.font.SysFont('Segoe UI',  9),
            'btn':     pygame.font.SysFont('Segoe UI', 10, bold=True),
        }

        self.px = SIM_WIDTH + 8
        self.pw = PANEL_WIDTH - 14

        self.pausado   = False
        self.speed_idx = 0

        # Rects de botones (se actualizan en draw)
        self._btns_speed  = []   # (rect, idx)
        self._btns_esc    = []   # (rect, key)
        self._btn_pausa   = None
        self._btn_reporte = None
        self._btn_reset   = None

    # ── Clicks ────────────────────────────────────────────────────────────────
    def handle_click(self, pos) -> str | None:
        if self._btn_pausa and self._btn_pausa.collidepoint(pos):
            self.pausado = not self.pausado
            return 'pausa'
        for r, i in self._btns_speed:
            if r.collidepoint(pos):
                self.speed_idx = i
                return f'speed:{i}'
        for r, k in self._btns_esc:
            if r.collidepoint(pos):
                self.controller.set_escenario(k)
                return f'esc:{SCENARIOS[k]["name"]}'
        if self._btn_reporte and self._btn_reporte.collidepoint(pos):
            return 'reporte'
        if self._btn_reset and self._btn_reset.collidepoint(pos):
            return 'reset'
        return None

    # ── Dibujado principal ────────────────────────────────────────────────────
    def draw(self, fps: float, speed_options: list[int], speed_idx: int):
        self.speed_idx = speed_idx
        surf  = self.surface
        inter = self.controller.interseccion
        r     = inter.stats.resumen()
        sem   = inter.semaforo.info()
        vehs  = inter.vehiculos

        # Velocidad promedio real (todos los vehículos, incluyendo detenidos)
        avg_kmh = self._vel_promedio(vehs)
        nivel   = self._nivel_flujo(avg_kmh)
        col_niv = FLUJO[nivel][:3]   # RGB

        # Fondo
        pygame.draw.rect(surf, BG, (SIM_WIDTH, 0, PANEL_WIDTH, SCREEN_HEIGHT))
        pygame.draw.line(surf, (38, 52, 78),
                         (SIM_WIDTH, 0), (SIM_WIDTH, SCREEN_HEIGHT), 2)

        y = 7

        # ── Título ─────────────────────────────────────────────────────────
        y = self._titulo(surf, 'SIMULACION DE TRAFICO', y)
        y = self._subtit(surf, 'Sistema Inteligente de Semaforos', y)
        y = self._sep(surf, y + 3)

        # ── ① Velocidad de simulación + pausa ──────────────────────────────
        y = self._sec(surf, '① VELOCIDAD DE SIMULACION', y)
        y = self._ctrl_velocidad(surf, speed_options, y)
        y = self._sep(surf, y + 3)

        # ── ② Escenario ────────────────────────────────────────────────────
        y = self._sec(surf, '② ESCENARIO DE TRAFICO', y)
        y = self._btns_escenario(surf, y)
        y = self._sep(surf, y + 3)

        # ── ③ Variables de medición (4 tarjetas) ───────────────────────────
        y = self._sec(surf, '③ VARIABLES DE MEDICION', y)
        y = self._tarjetas(surf, r, sem, avg_kmh, y)
        y = self._sep(surf, y + 3)

        # ── ④ Flujo de tráfico — basado en velocidad ───────────────────────
        y = self._sec(surf, '④ FLUJO DE TRAFICO  (por velocidad)', y)
        y = self._gauge_flujo(surf, avg_kmh, nivel, col_niv, y)
        y = self._sep(surf, y + 3)

        # ── ⑤ Semáforo ─────────────────────────────────────────────────────
        y = self._sec(surf, '⑤ SEMAFORO INTELIGENTE', y)
        y = self._semaforo(surf, sem, y)
        y = self._sep(surf, y + 3)

        # ── ⑥ Objetivos ────────────────────────────────────────────────────
        y = self._sec(surf, '⑥ OBJETIVOS MEDIDOS', y)
        y = self._objetivos(surf, r, sem, nivel, y)
        y = self._sep(surf, y + 3)

        # ── Pie ────────────────────────────────────────────────────────────
        t  = r['tiempo']
        mm, ss = int(t)//60, int(t)%60
        y = self._fila(surf, 'Tiempo simulado:', f'{mm:02d}:{ss:02d}  ({fps:.0f} fps)', y, AZUL)
        y = self._fila(surf, 'Autos generados:', str(r['generados']), y, TXT)

        if self.pausado:
            y += 4
            pygame.draw.rect(surf, (55, 22, 22),
                             pygame.Rect(self.px+2, y, self.pw-4, 20), border_radius=4)
            self._centro_x(surf, '⏸  SIMULACION PAUSADA', y+3, self.F['mini'], (255,200,60))
            y += 24

        # ── Botones inferiores ──────────────────────────────────────────────
        by = SCREEN_HEIGHT - 66
        self._btn_reporte = self._boton(surf, '📊  GENERAR REPORTE GRAFICO',
                                        (35, 62, 125), by)
        self._btn_reset   = self._boton(surf, '🔄  REINICIAR SIMULACION',
                                        (62, 35, 35), by + 34)

    # =========================================================================
    # Cálculos de velocidad y flujo
    # =========================================================================
    def _vel_promedio(self, vehs) -> float:
        """Velocidad promedio de TODOS los vehículos (incluyendo detenidos = 0 km/h)."""
        if not vehs:
            return MAX_SPEED * PX_TO_KMH
        return sum(v.current_speed for v in vehs) / len(vehs) * PX_TO_KMH

    def _nivel_flujo(self, kmh: float) -> str:
        """
        Clasifica el flujo según velocidad promedio.
        Estándar de ingeniería de tráfico (Level of Service adaptado).
          > 35 km/h → LIBRE        (sin congestión)
          25–35     → FLUIDO       (tráfico normal)
          14–25     → MODERADO     (algo de congestión)
          < 14      → CONGESTIONADO
        """
        if kmh > 35:  return 'LIBRE'
        if kmh > 25:  return 'FLUIDO'
        if kmh > 14:  return 'MODERADO'
        return 'CONGESTIONADO'

    # =========================================================================
    # Sección: Velocidad + pausa
    # =========================================================================
    def _ctrl_velocidad(self, surf, opts, y) -> int:
        self._btns_speed.clear()
        bx   = self.px + 2
        gap  = 4
        bw_p = (self.pw - 4) // 3
        bw_s = ((self.pw - 4) - bw_p - gap * len(opts)) // len(opts)
        bh   = 28

        # Pausa
        lbl_p = '▶ REANUDAR' if self.pausado else '⏸  PAUSAR'
        col_p = (38, 112, 50) if self.pausado else (100, 78, 18)
        rp = pygame.Rect(bx, y, bw_p, bh)
        pygame.draw.rect(surf, col_p, rp, border_radius=5)
        if self.pausado:
            pygame.draw.rect(surf, (100, 255, 120), rp, 1, border_radius=5)
        self._btn_pausa = rp
        self._txtc(surf, lbl_p, rp, self.F['btn'], BLANCO)

        # Velocidades
        x = bx + bw_p + gap
        for i, m in enumerate(opts):
            act = (i == self.speed_idx)
            rs  = pygame.Rect(x, y, bw_s, bh)
            pygame.draw.rect(surf, (38, 108, 178) if act else (22, 30, 50), rs, border_radius=5)
            pygame.draw.rect(surf, AZUL if act else CARD_BD, rs,
                             2 if act else 1, border_radius=5)
            self._txtc(surf, f'×{m}', rs, self.F['btn'], BLANCO if act else DIM)
            self._btns_speed.append((rs, i))
            x += bw_s + gap
        return y + bh + 5

    # =========================================================================
    # Sección: Escenarios
    # =========================================================================
    def _btns_escenario(self, surf, y) -> int:
        self._btns_esc.clear()
        claves  = ['low', 'medium', 'high', 'hora_pico']
        colores = [(28, 100, 50), (108, 88, 18), (118, 34, 34), (78, 28, 100)]
        labels  = ['BAJO', 'MEDIO', 'ALTO', 'HORA PICO']
        actual  = self.controller.escenario_key
        gap, bw, bh = 5, (self.pw - 5)//2, 26
        for i, (k, col, lbl) in enumerate(zip(claves, colores, labels)):
            bx = self.px + 2 + (i % 2) * (bw + gap)
            by = y + (i // 2) * (bh + gap)
            act = (k == actual)
            pygame.draw.rect(surf, (195, 200, 195) if act else col,
                             pygame.Rect(bx, by, bw, bh), border_radius=5)
            if act:
                pygame.draw.rect(surf, (255, 240, 70),
                                 pygame.Rect(bx, by, bw, bh), 2, border_radius=5)
            self._txtc(surf, ('► ' if act else '') + lbl,
                       pygame.Rect(bx, by, bw, bh), self.F['btn'],
                       (10, 10, 10) if act else TXT)
            self._btns_esc.append((pygame.Rect(bx, by, bw, bh), k))
        return y + 2*(bh + gap) + 2

    # =========================================================================
    # Sección: 4 tarjetas de variables
    # =========================================================================
    def _tarjetas(self, surf, r, sem, avg_kmh, y) -> int:
        items = [
            ('AUTOS / MINUTO',      f"{r['throughput']:.0f}",  'veh/min',   AZUL),
            ('VELOCIDAD PROMEDIO',  f"{avg_kmh:.0f}",           'km/h',      (220, 185, 45)),
            ('VERDE SEMAFORO NS',   f"{sem['dur_ns']:.0f}",     'segundos',  (45, 200, 95)),
            ('AUTOS EN COLA',       str(r['cola_ns']+r['cola_ew']), 'autos', (210, 75, 75)),
        ]
        gap, bw, bh = 5, (self.pw-5)//2, 68
        for i, (tit, val, uni, col) in enumerate(items):
            bx = self.px + 2 + (i%2)*(bw+gap)
            by = y + (i//2)*(bh+gap)
            rr = pygame.Rect(bx, by, bw, bh)
            pygame.draw.rect(surf, CARD,    rr, border_radius=7)
            pygame.draw.rect(surf, CARD_BD, rr, 1, border_radius=7)
            pygame.draw.rect(surf, col, (bx, by, bw, 4), border_radius=7)

            img_t = self.F['mini'].render(tit, True, DIM)
            surf.blit(img_t, (bx+7, by+8))
            img_v = self.F['val'].render(val, True, col)
            surf.blit(img_v, (bx+7, by+20))
            img_u = self.F['mini'].render(uni, True, DIM)
            surf.blit(img_u, (bx+7, by+bh-img_u.get_height()-4))
        return y + 2*(bh+gap) + 2

    # =========================================================================
    # Sección: Gauge de flujo basado en velocidad
    # =========================================================================
    def _gauge_flujo(self, surf, kmh, nivel, col, y) -> int:
        bx = self.px + 2
        bw = self.pw - 4

        # Barra de velocidad
        max_kmh  = MAX_SPEED * PX_TO_KMH   # 45 km/h = 100%
        pct      = min(1.0, kmh / max_kmh)

        # Fondo de la barra
        pygame.draw.rect(surf, (28, 36, 58), (bx, y, bw, 14), border_radius=5)

        # Relleno con gradiente de color según nivel
        relleno = max(4, int(bw * pct))
        fill_col = (
            (40,  200, 90)  if nivel == 'LIBRE' else
            (120, 210, 60)  if nivel == 'FLUIDO' else
            (220, 190, 40)  if nivel == 'MODERADO' else
            (210,  55, 55)
        )
        pygame.draw.rect(surf, fill_col, (bx, y, relleno, 14), border_radius=5)

        # Marcadores de umbral en la barra
        for umbral, etq in [(35/max_kmh, '35'), (25/max_kmh, '25'), (14/max_kmh, '14')]:
            xm = bx + int(bw * umbral)
            pygame.draw.line(surf, (255, 255, 255, 120), (xm, y), (xm, y+14), 1)

        y += 16

        # Nivel textual + descripción
        img_n = self.F['val_md'].render(nivel, True, fill_col)
        surf.blit(img_n, (bx, y))

        descr = FLUJO[nivel][3] if len(FLUJO[nivel]) > 3 else ''
        img_d = self.F['mini'].render(descr, True, DIM)
        surf.blit(img_d, (bx, y + img_n.get_height() + 1))

        y += img_n.get_height() + img_d.get_height() + 6

        # Fila con velocidad numérica
        self._fila(surf, 'Velocidad prom. actual:', f'{kmh:.1f} km/h', y, fill_col)
        return y + 14

    # =========================================================================
    # Sección: Semáforo
    # =========================================================================
    def _semaforo(self, surf, sem, y) -> int:
        bx  = self.px + 2
        bw2 = (self.pw - 10) // 2
        bh  = 28
        for lbl, es_rojo, cx in [
            ('↑↓  NORTE-SUR',  sem['ns_rojo'],  bx),
            ('←→  ESTE-OESTE', sem['ew_rojo'],  bx + bw2 + 6),
        ]:
            col = (40, 190, 80) if not es_rojo else (200, 40, 40)
            est = 'VERDE ✓ pasa' if not es_rojo else 'ROJO  ✗ alto'
            rr  = pygame.Rect(cx, y, bw2, bh)
            pygame.draw.rect(surf, col, rr, border_radius=6)
            img1 = self.F['mini'].render(lbl, True, (0,0,0))
            img2 = self.F['mini'].render(est, True, (0,0,0))
            surf.blit(img1, (cx+5, y+3))
            surf.blit(img2, (cx+5, y+bh-img2.get_height()-3))
        y += bh + 4
        img_c = self.F['label'].render(
            f"Cambia en {sem['restante']:.0f} s   |   "
            f"Ajustes: {self.controller.adaptive.ajustes_realizados}",
            True, (200, 185, 60))
        surf.blit(img_c, (bx, y))
        y += img_c.get_height() + 3
        self._fila(surf, 'Verde NS / EW:',
                   f"{sem['dur_ns']:.0f} s  /  {sem['dur_ew']:.0f} s", y, AZUL)
        return y + 14

    # =========================================================================
    # Sección: Objetivos
    # =========================================================================
    def _objetivos(self, surf, r, sem, nivel, y) -> int:
        items = [
            (True,  f"Congestión medida: {nivel}",
             (40,200,90) if nivel=='LIBRE' else (220,190,40) if nivel in ('FLUIDO','MODERADO') else (210,55,55)),
            (True,  f"Verde NS={sem['dur_ns']:.0f}s  EW={sem['dur_ew']:.0f}s  (ajustado)",    (70,182,255)),
            (True,  f"Escenario: {self.controller.escenario_nombre}",                           TXT),
            (True,  f"Total generados: {r['generados']}  |  Cruzaron: {r['completados']}",      DIM),
        ]
        for ok, txt, col in items:
            img_m = self.F['sec'].render('✓' if ok else '○', True,
                                         (50,220,90) if ok else DIM)
            img_t = self.F['mini'].render(txt, True, col)
            surf.blit(img_m, (self.px+2,  y))
            surf.blit(img_t, (self.px+14, y+1))
            y += max(img_m.get_height(), img_t.get_height()) + 4
        return y

    # =========================================================================
    # Botón inferior
    # =========================================================================
    def _boton(self, surf, label, color, y) -> pygame.Rect:
        bx = self.px + 2
        bw, bh = self.pw - 4, 28
        rr = pygame.Rect(bx, y, bw, bh)
        pygame.draw.rect(surf, color,   rr, border_radius=6)
        pygame.draw.rect(surf, CARD_BD, rr, 1, border_radius=6)
        self._txtc(surf, label, rr, self.F['btn'], BLANCO)
        return rr

    # =========================================================================
    # Helpers de texto
    # =========================================================================
    def _titulo(self, surf, txt, y) -> int:
        img = self.F['titulo'].render(txt, True, AZUL)
        surf.blit(img, (self.px + self.pw//2 - img.get_width()//2, y))
        return y + img.get_height() + 1

    def _subtit(self, surf, txt, y) -> int:
        img = self.F['mini'].render(txt, True, DIM)
        surf.blit(img, (self.px + self.pw//2 - img.get_width()//2, y))
        return y + img.get_height() + 2

    def _sec(self, surf, txt, y) -> int:
        img = self.F['sec'].render(txt, True, AZUL)
        surf.blit(img, (self.px+2, y))
        return y + img.get_height() + 4

    def _fila(self, surf, lbl, val, y, col_v=None) -> int:
        img_l = self.F['label'].render(lbl, True, DIM)
        img_v = self.F['label'].render(val, True, col_v or TXT)
        surf.blit(img_l, (self.px+2, y))
        surf.blit(img_v, (self.px + self.pw - img_v.get_width() - 4, y))
        return y + max(img_l.get_height(), img_v.get_height()) + 3

    def _sep(self, surf, y) -> int:
        pygame.draw.line(surf, SEP,
                         (self.px+4, y), (self.px+self.pw-4, y))
        return y + 6

    def _txtc(self, surf, txt, rect, font, color):
        img = font.render(str(txt), True, color)
        surf.blit(img, (rect.centerx - img.get_width()//2,
                        rect.centery - img.get_height()//2))

    def _centro_x(self, surf, txt, y, font, color):
        img = font.render(txt, True, color)
        surf.blit(img, (self.px + self.pw//2 - img.get_width()//2, y))


