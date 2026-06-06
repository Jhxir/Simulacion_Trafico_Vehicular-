# =============================================================================
# main.py  –  Punto de entrada — Simulacion de Trafico Vehicular
#
# Teclado:
#   1/2/3/4  → Escenario: Bajo / Medio / Alto / Hora Pico
#   SPACE    → Pausar / Reanudar
#   F1-F4    → Velocidad x1 / x2 / x3 / x5
#   G        → Generar reporte
#   R        → Reiniciar
#   ESC      → Salir
# =============================================================================

import sys
import pygame

from config import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, SIM_WIDTH
from models.interseccion            import Interseccion
from controllers.traffic_controller import TrafficController
from views.renderer                 import Renderer
from views.hud                      import HUD
from utils.reportes                 import generar_reporte


# Opciones de velocidad de simulación (multiplicadores de frames por ciclo)
SPEED_OPTIONS = [1, 2, 3, 5]


def main():
    pygame.init()
    pygame.display.set_caption(TITLE)
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock  = pygame.time.Clock()

    interseccion = Interseccion()
    controller   = TrafficController(interseccion)
    renderer     = Renderer(screen)
    hud          = HUD(screen, controller)

    pausado    = False
    speed_idx  = 0          # índice en SPEED_OPTIONS → velocidad actual x1
    msg        = ''
    msg_timer  = 0.0
    font_msg   = pygame.font.SysFont('Segoe UI', 14, bold=True)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        dt = min(dt, 0.05)

        # ── Eventos ───────────────────────────────────────────────────────────
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                k = event.key

                if k in (pygame.K_ESCAPE, pygame.K_q):
                    running = False

                elif k == pygame.K_1: _set_escenario(controller,'low');      msg, msg_timer = 'Escenario: TRAFICO BAJO', 2.5
                elif k == pygame.K_2: _set_escenario(controller,'medium');   msg, msg_timer = 'Escenario: TRAFICO MEDIO', 2.5
                elif k == pygame.K_3: _set_escenario(controller,'high');     msg, msg_timer = 'Escenario: TRAFICO ALTO', 2.5
                elif k == pygame.K_4: _set_escenario(controller,'hora_pico');msg, msg_timer = 'Escenario: HORA PICO', 2.5

                elif k == pygame.K_SPACE:
                    pausado = not pausado
                    hud.pausado = pausado
                    msg, msg_timer = ('PAUSADO' if pausado else 'SIMULANDO'), 1.5

                elif k == pygame.K_F1: speed_idx = 0; hud.speed_idx = 0; msg, msg_timer = 'Velocidad x1', 1.2
                elif k == pygame.K_F2: speed_idx = 1; hud.speed_idx = 1; msg, msg_timer = 'Velocidad x2', 1.2
                elif k == pygame.K_F3: speed_idx = 2; hud.speed_idx = 2; msg, msg_timer = 'Velocidad x3', 1.2
                elif k == pygame.K_F4: speed_idx = 3; hud.speed_idx = 3; msg, msg_timer = 'Velocidad x5', 1.2

                elif k == pygame.K_r:
                    controller.reset()
                    pausado = False; hud.pausado = False; speed_idx = 0; hud.speed_idx = 0
                    msg, msg_timer = 'Simulacion reiniciada', 2.0

                elif k == pygame.K_g:
                    ruta = _reporte(controller)
                    msg, msg_timer = f'Reporte guardado en: {ruta}', 4.0

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                accion = hud.handle_click(event.pos)

                if accion == 'pausa':
                    pausado = hud.pausado
                    msg, msg_timer = ('PAUSADO' if pausado else 'SIMULANDO'), 1.2

                elif accion and accion.startswith('speed:'):
                    speed_idx = int(accion.split(':')[1])
                    msg, msg_timer = f'Velocidad x{SPEED_OPTIONS[speed_idx]}', 1.2

                elif accion and accion.startswith('esc:'):
                    msg, msg_timer = f"Escenario: {accion.split(':')[1]}", 2.0

                elif accion == 'reporte':
                    ruta = _reporte(controller)
                    msg, msg_timer = f'Reporte: {ruta}', 4.0

                elif accion == 'reset':
                    controller.reset()
                    pausado = False; hud.pausado = False; speed_idx = 0; hud.speed_idx = 0
                    msg, msg_timer = 'Simulacion reiniciada', 2.0

        # ── Actualización (con multiplicador de velocidad) ─────────────────────
        if not pausado:
            mult   = SPEED_OPTIONS[speed_idx]
            sub_dt = min(dt, 0.033)        # máximo dt por paso
            for _ in range(mult):
                controller.update(sub_dt)

        # ── Dibujado ──────────────────────────────────────────────────────────
        renderer.draw(interseccion)
        hud.draw(clock.get_fps(), SPEED_OPTIONS, speed_idx)

        if msg_timer > 0:
            msg_timer -= dt
            _flash(screen, font_msg, msg)

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


# ── Helpers ───────────────────────────────────────────────────────────────────
def _set_escenario(ctrl, key):
    ctrl.set_escenario(key)

def _reporte(controller):
    return generar_reporte(
        controller.interseccion.stats,
        controller.interseccion.semaforo,
        controller.adaptive,
        controller.escenario_key,
    )

def _flash(screen, font, texto):
    img = font.render(texto, True, (255, 255, 200))
    pad = 10
    w = img.get_width()  + pad * 2
    h = img.get_height() + pad * 2
    x = (SIM_WIDTH - w) // 2
    y = SCREEN_HEIGHT - h - 14
    bg = pygame.Surface((w, h), pygame.SRCALPHA)
    bg.fill((8, 10, 25, 210))
    screen.blit(bg,  (x, y))
    screen.blit(img, (x + pad, y + pad))


if __name__ == '__main__':
    main()
