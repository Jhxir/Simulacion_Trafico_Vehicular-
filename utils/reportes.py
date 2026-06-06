# =============================================================================
# utils/reportes.py  –  Reporte grafico explicado, orientado a los objetivos
# =============================================================================

import os
import datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches

from models.estadisticas import Estadisticas
from models.semaforo      import Semaforo
from controllers.adaptive_controller import AdaptiveController

REPORTS_DIR = 'reportes'

NOMBRES_ESC = {
    'low':      'TRAFICO BAJO',
    'medium':   'TRAFICO MEDIO',
    'high':     'TRAFICO ALTO',
    'hora_pico':'HORA PICO',
}


def generar_reporte(stats: Estadisticas,
                    semaforo: Semaforo,
                    adaptive: AdaptiveController,
                    escenario: str) -> str:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    ts       = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = os.path.join(REPORTS_DIR, f'reporte_{escenario}_{ts}.png')

    tiempos    = list(stats.h_tiempo)
    cola_ns    = list(stats.h_cola_ns)
    cola_ew    = list(stats.h_cola_ew)
    throughput = list(stats.h_throughput)
    espera_med = list(stats.h_espera_media)
    colisiones = list(stats.h_colisiones)

    if len(tiempos) < 5:
        _sin_datos(filename)
        return filename

    r        = stats.resumen()
    esc_nom  = NOMBRES_ESC.get(escenario, escenario.upper())
    t_total  = _fmt(r['tiempo'])

    # ── Estilo ────────────────────────────────────────────────────────────────
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(18, 12), facecolor='#090c16')

    # ── Encabezado ────────────────────────────────────────────────────────────
    fig.text(0.5, 0.975,
             'REPORTE DE SIMULACION DE TRAFICO VEHICULAR',
             ha='center', fontsize=16, fontweight='bold', color='#70c8ff')
    fig.text(0.5, 0.955,
             f'Escenario: {esc_nom}   |   Duración: {t_total}   |   '
             f'Autos generados: {r["generados"]}   |   '
             f'Autos que cruzaron la intersección: {r["completados"]}',
             ha='center', fontsize=11, color='#aaaacc')

    gs = gridspec.GridSpec(2, 3, figure=fig,
                           hspace=0.58, wspace=0.32,
                           left=0.06, right=0.97,
                           top=0.90, bottom=0.13)

    # =========================================================================
    # OBJETIVO 1 — Medir congestión: cola de autos esperando
    # =========================================================================
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.plot(tiempos, cola_ns, color='#5599ff', lw=2, label='↑↓ Norte-Sur')
    ax1.plot(tiempos, cola_ew, color='#ff9040', lw=2, label='←→ Este-Oeste')
    ax1.fill_between(tiempos, cola_ns, alpha=0.22, color='#5599ff')
    ax1.fill_between(tiempos, cola_ew, alpha=0.22, color='#ff9040')
    ax1.axhline(6, color='#ffee55', ls='--', lw=1, alpha=0.7)
    ax1.text(tiempos[len(tiempos)//20], 6.4, 'umbral congestión',
             color='#ffee55', fontsize=7.5)
    ax1.legend(fontsize=9)
    _estilo(ax1,
        'OBJETIVO 1 — NIVEL DE CONGESTION',
        'Autos detenidos en rojo esperando pasar. Más alto = más congestionado.',
        'Tiempo (s)', 'Autos en cola')

    # =========================================================================
    # OBJETIVO 2 — Optimizar semáforos: tiempo verde adaptativo
    # =========================================================================
    ax2 = fig.add_subplot(gs[0, 1])
    if adaptive.log and len(adaptive.log) >= 2:
        idx_  = [e['ajuste']  for e in adaptive.log]
        ns_v  = [e['dur_ns']  for e in adaptive.log]
        ew_v  = [e['dur_ew']  for e in adaptive.log]
        ax2.step(idx_, ns_v, color='#5599ff', lw=2.0, label='Verde ↑↓ NS', where='post')
        ax2.step(idx_, ew_v, color='#ff9040', lw=2.0, label='Verde ←→ EW', where='post')
        ax2.fill_between(idx_, ns_v, step='post', alpha=0.15, color='#5599ff')
        ax2.fill_between(idx_, ew_v, step='post', alpha=0.15, color='#ff9040')
        ax2.legend(fontsize=9)
        ax2.text(0.97, 0.08,
                 f'{adaptive.ajustes_realizados} ajustes',
                 transform=ax2.transAxes, ha='right', fontsize=9, color='#aaaaaa')
    else:
        ax2.text(0.5, 0.5,
                 'Simula más tiempo\npara ver los ajustes',
                 ha='center', va='center', color='#666688',
                 fontsize=12, transform=ax2.transAxes)
    _estilo(ax2,
        'OBJETIVO 2 — OPTIMIZACION DEL SEMAFORO',
        'El sistema cambió automáticamente el tiempo verde según qué lado tenía más cola.',
        'Ajuste número', 'Segundos en verde')

    # =========================================================================
    # OBJETIVO 3 — Comparar escenarios: autos que cruzan por minuto
    # =========================================================================
    ax3 = fig.add_subplot(gs[0, 2])
    ax3.plot(tiempos, throughput, color='#50d890', lw=2)
    ax3.fill_between(tiempos, throughput, alpha=0.22, color='#50d890')
    if throughput:
        prom = sum(throughput) / len(throughput)
        ax3.axhline(prom, color='#ffee55', ls='--', lw=1.2, alpha=0.85)
        ax3.text(tiempos[len(tiempos)//20], prom + 0.4,
                 f'promedio: {prom:.1f}', color='#ffee55', fontsize=8)
    _estilo(ax3,
        'OBJETIVO 3 — COMPARACION DE ESCENARIOS',
        'Cuántos autos cruzaron la intersección por minuto. Más alto = sistema más eficiente.',
        'Tiempo (s)', 'Autos / minuto')

    # =========================================================================
    # VARIABLE: Tiempo que esperó cada auto
    # =========================================================================
    ax4 = fig.add_subplot(gs[1, 0])
    ax4.plot(tiempos, espera_med, color='#ffdd50', lw=2)
    ax4.fill_between(tiempos, espera_med, alpha=0.20, color='#ffdd50')
    ax4.axhline(30, color='#ff6060', ls='--', lw=1, alpha=0.75)
    ax4.text(tiempos[len(tiempos)//20], 31.5,
             'umbral alto (30 s)', color='#ff6060', fontsize=7.5)
    _estilo(ax4,
        'VARIABLE — TIEMPO DE ESPERA PROMEDIO',
        'Segundos que esperó cada auto antes de cruzar. Menos = semáforo más justo.',
        'Tiempo (s)', 'Segundos de espera')

    # =========================================================================
    # VARIABLE: Distribución de la espera (histograma)
    # =========================================================================
    ax5 = fig.add_subplot(gs[1, 1])
    if espera_med and max(espera_med) > 0:
        _, bins, patches = ax5.hist(espera_med, bins=16,
                                    color='#8860d0', edgecolor='#5530a0', alpha=0.9)
        for patch, b in zip(patches, bins):
            patch.set_facecolor('#50d890' if b < 10 else
                                '#ffdd50' if b < 30 else '#ff5050')
        leyenda = [
            mpatches.Patch(color='#50d890', label='Menos de 10 s — Optimo'),
            mpatches.Patch(color='#ffdd50', label='10 a 30 s — Aceptable'),
            mpatches.Patch(color='#ff5050', label='Mas de 30 s — Congestion'),
        ]
        ax5.legend(handles=leyenda, fontsize=8)
    _estilo(ax5,
        'VARIABLE — DISTRIBUCION DE ESPERA',
        'Frecuencia de cada nivel de espera. Verde=bien, amarillo=regular, rojo=mal.',
        'Segundos de espera', 'Frecuencia')

    # =========================================================================
    # VARIABLE: Choques
    # =========================================================================
    ax6 = fig.add_subplot(gs[1, 2])
    ax6.step(tiempos, colisiones, color='#ff5050', lw=2, where='post')
    ax6.fill_between(tiempos, colisiones, step='post', alpha=0.20, color='#ff5050')
    total_col = colisiones[-1] if colisiones else 0
    ax6.text(0.97, 0.88, f'Total: {total_col}',
             transform=ax6.transAxes, ha='right', fontsize=14,
             fontweight='bold', color='#ff5050')
    _estilo(ax6,
        'VARIABLE — CHOQUES EN LA INTERSECCION',
        'Veces que dos autos ocuparon la intersección al mismo tiempo (seguridad vial).',
        'Tiempo (s)', 'Choques acumulados')

    # ── Resumen final ─────────────────────────────────────────────────────────
    resumen = (
        f'RESUMEN  |  Escenario: {esc_nom}  |  Duración: {t_total}  |  '
        f'Generados: {r["generados"]}  |  Cruzaron: {r["completados"]}  |  '
        f'Espera promedio: {r["espera_media"]:.1f} s  |  '
        f'Autos/min: {r["throughput"]:.1f}  |  '
        f'Ajustes del semáforo: {adaptive.ajustes_realizados}  |  '
        f'Choques: {r["colisiones"]}'
    )
    fig.text(0.5, 0.04, resumen,
             ha='center', fontsize=9, color='#cccccc',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#141828',
                       edgecolor='#3a5070', alpha=0.95))

    fig.savefig(filename, dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f'[Reporte] {filename}')
    return filename


# ── Helpers ───────────────────────────────────────────────────────────────────
def _estilo(ax, titulo, subtitulo, xlabel, ylabel):
    ax.set_title(titulo + '\n', fontsize=10, fontweight='bold', color='#70c8ff', pad=2)
    ax.text(0.5, 1.005, subtitulo,
            transform=ax.transAxes, fontsize=7.8, color='#8899aa',
            ha='center', va='bottom', style='italic')
    ax.set_xlabel(xlabel, fontsize=8.5, color='#888888', labelpad=3)
    ax.set_ylabel(ylabel, fontsize=8.5, color='#888888', labelpad=3)
    ax.tick_params(colors='#666677', labelsize=8)
    ax.grid(True, color='#202030', ls='--', lw=0.6, alpha=0.9)
    for sp in ax.spines.values():
        sp.set_edgecolor('#303045')

def _fmt(seg: float) -> str:
    return f'{int(seg)//60:02d}:{int(seg)%60:02d}'

def _sin_datos(filename: str):
    fig, ax = plt.subplots(figsize=(9, 4), facecolor='#090c16')
    ax.set_facecolor('#090c16')
    ax.text(0.5, 0.6, 'Sin datos suficientes', ha='center', va='center',
            color='#ff8888', fontsize=14, fontweight='bold', transform=ax.transAxes)
    ax.text(0.5, 0.4, 'Ejecuta la simulación por al menos 30 segundos.',
            ha='center', va='center', color='#aaaaaa',
            fontsize=11, transform=ax.transAxes)
    ax.axis('off')
    fig.savefig(filename, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
