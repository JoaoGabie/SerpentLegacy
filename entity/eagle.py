from __future__ import annotations
import pygame
from pathlib import Path
from .enemy import Enemy
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .player import Player
    from main.game_panel import GamePanel

_SKY_Y = -280  # posição Y acima da tela onde a águia começa


class Eagle(Enemy):
    """
    Águia: mergulho em área.
    Fases: TELEGRAPHING → DIVING → IMPACT → LEAVING
    """

    STATE_TELEGRAPHING = 0
    STATE_DIVING       = 1
    STATE_IMPACT       = 2
    STATE_LEAVING      = 3

    def __init__(
        self,
        gp: "GamePanel",
        target_x: float,
        target_y: float,
        params: dict,
    ) -> None:
        self.gp = gp
        T = gp.tile_size * 1.1

        # Inicia acima da tela, alinhada ao alvo em X
        super().__init__(
            target_x - T / 2, float(_SKY_Y),
            params['speed'],
            params['damage'],
            params['health'],
            size=(int(T), int(T)),
        )

        self.type = params.get('type', 'Eagle')

        self._target_x = float(target_x)
        self._target_y = float(target_y)

        solid_W = int(T * 0.55)
        solid_H = int(T * 0.55)
        self.solid_area = pygame.Rect(
            int((T - solid_W) / 2),
            int((T - solid_H) / 2),
            solid_W, solid_H,
        )

        # Semi-eixos do oval de AOE (axis-aligned — mergulho vertical)
        self._aoe_a = T * 1.3   # eixo horizontal
        self._aoe_b = T * 0.75  # eixo vertical

        self._state       = self.STATE_TELEGRAPHING
        self._state_timer = 0.0
        self._telegraph_duration: float = params.get('telegraph_duration', 2.2)
        self._damage_applied  = False
        self.is_dying         = False
        self.kill_registered  = False

        # Aceleração do mergulho
        self._dive_start_y: float = float(_SKY_Y)
        self._dive_total_dy: float = 1.0   # preenchido ao entrar em DIVING

        # Sprite orientado para onde está o alvo (esquerda ou direita da tela)
        self._face_right = target_x > gp.screen_width / 2

        self._sprites = self._load_sprites(int(T))

    # ------------------------------------------------------------------
    def _load_sprites(self, size: int) -> dict:
        path = Path(__file__).parent.parent / "assets" / "enemy" / "Eagle" / "Eagle_left_720.png"
        raw  = pygame.image.load(str(path)).convert_alpha()
        left = pygame.transform.scale(raw, (size, size))
        return {
            "left":  left,
            "right": pygame.transform.flip(left, True, False),
        }

    def _current_sprite(self) -> pygame.Surface:
        return self._sprites["right"] if self._face_right else self._sprites["left"]

    # ------------------------------------------------------------------
    def _aoe_hits(self, rect: pygame.Rect) -> bool:
        cx, cy = self._target_x, self._target_y
        a, b   = self._aoe_a, self._aoe_b
        points = [
            (rect.centerx, rect.centery),
            (rect.left,    rect.top),
            (rect.right,   rect.top),
            (rect.left,    rect.bottom),
            (rect.right,   rect.bottom),
        ]
        for px, py in points:
            if ((px - cx) / a) ** 2 + ((py - cy) / b) ** 2 <= 1.0:
                return True
        return False

    # ------------------------------------------------------------------
    def is_done(self) -> bool:
        if self.is_dying:
            return True
        return self._state == self.STATE_LEAVING and self.y < _SKY_Y - self.h

    # ------------------------------------------------------------------
    def update(self, player: "Player") -> None:
        if self.health <= 0:
            self.is_dying = True
            return

        dt = 1.0 / self.gp.FPS  # segundos por frame

        if self._state == self.STATE_TELEGRAPHING:
            self._state_timer += dt
            if self._state_timer >= self._telegraph_duration:
                self._dive_start_y  = self.y
                land_y              = self._target_y - self.h / 2
                self._dive_total_dy = max(1.0, land_y - self.y)
                self._state         = self.STATE_DIVING
                self._state_timer   = 0.0

        elif self._state == self.STATE_DIVING:
            land_y    = self._target_y - self.h / 2
            remaining = land_y - self.y
            progress  = max(0.0, min(1.0, 1.0 - remaining / self._dive_total_dy))
            # Começa devagar (0.1×) e acelera quadraticamente até 4× no impacto
            cur_speed = self.speed * (0.1 + 3.9 * progress ** 2)
            if remaining <= cur_speed + 1:
                self.y            = land_y
                self._state       = self.STATE_IMPACT
                self._state_timer = 0.0
            else:
                self.y += cur_speed

        elif self._state == self.STATE_IMPACT:
            if not self._damage_applied:
                if self._aoe_hits(player.get_rect()):
                    player.take_damage(self.damage)
                for enemy in self.gp.snakes:
                    if enemy is self or enemy.is_dying:
                        continue
                    if self._aoe_hits(enemy.get_rect()):
                        enemy.take_damage(self.damage)
                self._damage_applied = True
            self._state_timer += dt
            if self._state_timer >= 0.35:
                self._state       = self.STATE_LEAVING
                self._state_timer = 0.0

        elif self._state == self.STATE_LEAVING:
            self.y -= self.speed

    # ------------------------------------------------------------------
    def draw(self, screen: pygame.Surface, player: "Player") -> None:
        if self.is_dying:
            return

        # Zona de aviso no chão (durante telegraph, mergulho e impacto)
        if self._state in (self.STATE_TELEGRAPHING, self.STATE_DIVING, self.STATE_IMPACT):
            self._draw_warning_zone(screen)

        # Sprite da águia (durante mergulho, impacto e saída)
        if self._state in (self.STATE_DIVING, self.STATE_IMPACT, self.STATE_LEAVING):
            screen.blit(self._current_sprite(), (int(self.x), int(self.y)))

        if self.gp.key_handler.debug_button:
            cx, cy = int(self._target_x), int(self._target_y)
            a, b   = int(self._aoe_a), int(self._aoe_b)
            surf   = pygame.Surface((a * 2, b * 2), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (255, 100, 0, 60),  surf.get_rect())
            pygame.draw.ellipse(surf, (255, 100, 0, 220), surf.get_rect(), 2)
            screen.blit(surf, (cx - a, cy - b))

    def _draw_warning_zone(self, screen: pygame.Surface) -> None:
        cx, cy = int(self._target_x), int(self._target_y)
        a, b   = int(self._aoe_a), int(self._aoe_b)

        if self._state == self.STATE_TELEGRAPHING:
            progress   = min(1.0, self._state_timer / max(0.001, self._telegraph_duration))
            fill_alpha = int(30  + 80  * progress)
            line_alpha = int(80  + 175 * progress)
        elif self._state == self.STATE_DIVING:
            # Zona estável no máximo — sem segundo build-up
            fill_alpha, line_alpha = 110, 255
        else:  # IMPACT
            fill_alpha, line_alpha = 230, 255

        surf = pygame.Surface((a * 2, b * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (255, 60, 0, fill_alpha),  surf.get_rect())
        pygame.draw.ellipse(surf, (255, 210, 0, line_alpha), surf.get_rect(), 3)
        screen.blit(surf, (cx - a, cy - b))
