# =============================================================================
# models/vehiculo.py  –  Clase Vehiculo con movimiento, cola y colisión
# =============================================================================

import pygame
import random
from config import (
    C, VEH_W, VEH_L, VEH_GAP, MAX_SPEED, MIN_SPEED,
    ACCEL, DECEL, BRAKE_DIST,
    INTER_L, INTER_R, INTER_T, INTER_B,
    LANE_SUR_X, LANE_NORTE_X, LANE_ESTE_Y, LANE_OESTE_Y,
    STOP_SUR, STOP_NORTE, STOP_ESTE, STOP_OESTE,
    SIM_WIDTH, SCREEN_HEIGHT,
)


# ── Enumeraciones simples ─────────────────────────────────────────────────────
class Dir:
    """Constantes de dirección de movimiento."""
    SUR   = 0   # Moviéndose hacia abajo   (y crece)
    NORTE = 1   # Moviéndose hacia arriba  (y decrece)
    ESTE  = 2   # Moviéndose hacia derecha (x crece)
    OESTE = 3   # Moviéndose hacia izquierda (x decrece)

    NAMES = {0: 'SUR', 1: 'NORTE', 2: 'ESTE', 3: 'OESTE'}


class Estado:
    """Estados posibles de un vehículo."""
    MOVIENDO       = 'moviendo'
    ESPERANDO      = 'esperando'       # detenido por semáforo/vehículo
    EN_INTERSECCION = 'en_interseccion'
    SALIDO         = 'salido'          # fuera de pantalla


# ── Clase principal ───────────────────────────────────────────────────────────
class Vehiculo:
    """
    Vehículo autónomo que transita por la intersección.

    Coordenadas (self.x, self.y) representan el CENTRO del vehículo.
    Para N/S: w=VEH_W (horizontal), h=VEH_L (vertical).
    Para E/W: w=VEH_L (horizontal), h=VEH_W (vertical).
    """

    _next_id: int = 0

    def __init__(self, direccion: int):
        Vehiculo._next_id += 1
        self.id         = Vehiculo._next_id
        self.direccion  = direccion
        self.estado     = Estado.MOVIENDO
        self.colliding  = False

        # Velocidad
        self.speed_max     = random.uniform(MIN_SPEED, MAX_SPEED)
        self.current_speed = self.speed_max

        # Estadísticas individuales
        self.wait_time   = 0.0
        self.travel_time = 0.0

        # Color
        key = {Dir.SUR: 'v_sur', Dir.NORTE: 'v_norte',
               Dir.ESTE: 'v_este', Dir.OESTE: 'v_oeste'}[direccion]
        self.color      = random.choice(C[key])
        self.color_dark = tuple(max(0, c - 50) for c in self.color)

        # Posición y dimensiones
        self._init_pos()

    # ── Inicialización de posición ────────────────────────────────────────────
    def _init_pos(self):
        d = self.direccion
        offset = random.randint(0, 5)   # pequeño offset para evitar superposición exacta

        if d == Dir.SUR:
            self.w, self.h = VEH_W, VEH_L
            self.x = float(LANE_SUR_X)
            self.y = float(-(self.h // 2) - offset)

        elif d == Dir.NORTE:
            self.w, self.h = VEH_W, VEH_L
            self.x = float(LANE_NORTE_X)
            self.y = float(SCREEN_HEIGHT + self.h // 2 + offset)

        elif d == Dir.ESTE:
            self.w, self.h = VEH_L, VEH_W
            self.x = float(-(self.w // 2) - offset)
            self.y = float(LANE_ESTE_Y)

        elif d == Dir.OESTE:
            self.w, self.h = VEH_L, VEH_W
            self.x = float(SIM_WIDTH + self.w // 2 + offset)
            self.y = float(LANE_OESTE_Y)

    # ── Propiedades geométricas ───────────────────────────────────────────────
    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.w / 2),
            int(self.y - self.h / 2),
            self.w, self.h
        )

    @property
    def front(self) -> float:
        """Coordenada del parachoques delantero (en el eje de movimiento)."""
        if self.direccion == Dir.SUR:   return self.y + self.h / 2
        if self.direccion == Dir.NORTE: return self.y - self.h / 2
        if self.direccion == Dir.ESTE:  return self.x + self.w / 2
        if self.direccion == Dir.OESTE: return self.x - self.w / 2

    @property
    def back(self) -> float:
        """Coordenada del parachoques trasero."""
        if self.direccion == Dir.SUR:   return self.y - self.h / 2
        if self.direccion == Dir.NORTE: return self.y + self.h / 2
        if self.direccion == Dir.ESTE:  return self.x - self.w / 2
        if self.direccion == Dir.OESTE: return self.x + self.w / 2

    # ── Consultas de estado ───────────────────────────────────────────────────
    def antes_de_interseccion(self) -> bool:
        """True si el vehículo aún no cruzó la línea de parada."""
        d = self.direccion
        if d == Dir.SUR:   return self.front <= STOP_SUR
        if d == Dir.NORTE: return self.front >= STOP_NORTE
        if d == Dir.ESTE:  return self.front <= STOP_ESTE
        if d == Dir.OESTE: return self.front >= STOP_OESTE

    def en_interseccion(self) -> bool:
        """True si el centro del vehículo está dentro de la zona de cruce."""
        return (INTER_L <= self.x <= INTER_R and
                INTER_T <= self.y <= INTER_B)

    def fuera_de_pantalla(self) -> bool:
        m = 80
        return (self.x < -m or self.x > SIM_WIDTH + m or
                self.y < -m or self.y > SCREEN_HEIGHT + m)

    def distancia_a_stop(self) -> float:
        """Distancia positiva desde el frente hasta la línea de parada."""
        d = self.direccion
        if d == Dir.SUR:   return STOP_SUR   - self.front
        if d == Dir.NORTE: return self.front - STOP_NORTE
        if d == Dir.ESTE:  return STOP_ESTE  - self.front
        if d == Dir.OESTE: return self.front - STOP_OESTE

    def gap_a_adelante(self, otro: 'Vehiculo') -> float:
        """Espacio libre entre el frente de self y la trasera de otro."""
        d = self.direccion
        if d == Dir.SUR:
            return (otro.y - otro.h / 2) - (self.y + self.h / 2)
        if d == Dir.NORTE:
            return (self.y - self.h / 2) - (otro.y + otro.h / 2)
        if d == Dir.ESTE:
            return (otro.x - otro.w / 2) - (self.x + self.w / 2)
        if d == Dir.OESTE:
            return (self.x - self.w / 2) - (otro.x + otro.w / 2)

    # ── Actualización por frame ───────────────────────────────────────────────
    def update(self, dt: float, luz_roja: bool, adelante: 'Vehiculo | None' = None):
        """
        Actualiza posición y estado.

        Args:
            dt:       tiempo del frame en segundos.
            luz_roja: True si el semáforo de este carril está en ROJO o AMARILLO.
            adelante: vehículo directamente enfrente (o None).
        """
        self.travel_time += dt

        target = self._velocidad_objetivo(luz_roja, adelante)

        # Suavizar aceleración / desaceleración
        if target > self.current_speed:
            self.current_speed = min(target, self.current_speed + ACCEL * dt)
        else:
            self.current_speed = max(target, self.current_speed - DECEL * dt)

        # Mover
        spd = max(0.0, self.current_speed)
        if self.direccion == Dir.SUR:   self.y += spd * dt
        elif self.direccion == Dir.NORTE: self.y -= spd * dt
        elif self.direccion == Dir.ESTE:  self.x += spd * dt
        elif self.direccion == Dir.OESTE: self.x -= spd * dt

        # Actualizar estado
        if self.fuera_de_pantalla():
            self.estado = Estado.SALIDO
        elif self.en_interseccion():
            self.estado = Estado.EN_INTERSECCION
        elif spd < 2.0:
            self.estado = Estado.ESPERANDO
            self.wait_time += dt
        else:
            self.estado = Estado.MOVIENDO

    def _velocidad_objetivo(self, luz_roja: bool, adelante: 'Vehiculo | None') -> float:
        """Determina la velocidad deseada considerando semáforo y vehículo adelante."""
        target = self.speed_max

        # ── Vehículo de adelante ──────────────────────────────────────────────
        if adelante is not None:
            gap = self.gap_a_adelante(adelante)
            min_gap = VEH_GAP + 2
            if gap <= 0:
                return 0.0
            if gap < min_gap + 30:
                ratio = (gap - min_gap) / 30
                target = min(target, adelante.current_speed + ratio * self.speed_max)

        # ── Semáforo rojo / amarillo ──────────────────────────────────────────
        if luz_roja and self.antes_de_interseccion():
            dist = self.distancia_a_stop()
            if dist <= 2:
                return 0.0
            if dist < BRAKE_DIST:
                target = min(target, self.speed_max * (dist / BRAKE_DIST) ** 1.2)

        return max(0.0, target)

    # ── Dibujado ──────────────────────────────────────────────────────────────
    def draw(self, surface: pygame.Surface):
        r = self.rect
        color = C['collision'] if self.colliding else self.color
        dark  = C['collision'] if self.colliding else self.color_dark

        # Cuerpo
        pygame.draw.rect(surface, color, r, border_radius=4)
        pygame.draw.rect(surface, dark,  r, 2, border_radius=4)

        # Franja de parabrisas (frente del vehículo)
        self._draw_windshield(surface, r)

    def _draw_windshield(self, surface: pygame.Surface, r: pygame.Rect):
        """Dibuja una franja oscura en el frente para indicar dirección."""
        d = self.direccion
        wc = (20, 20, 40)
        margin = 3
        if d == Dir.SUR:
            pygame.draw.rect(surface, wc,
                             (r.left + margin, r.bottom - 9, r.width - margin * 2, 6),
                             border_radius=2)
        elif d == Dir.NORTE:
            pygame.draw.rect(surface, wc,
                             (r.left + margin, r.top + 3, r.width - margin * 2, 6),
                             border_radius=2)
        elif d == Dir.ESTE:
            pygame.draw.rect(surface, wc,
                             (r.right - 9, r.top + margin, 6, r.height - margin * 2),
                             border_radius=2)
        elif d == Dir.OESTE:
            pygame.draw.rect(surface, wc,
                             (r.left + 3, r.top + margin, 6, r.height - margin * 2),
                             border_radius=2)
