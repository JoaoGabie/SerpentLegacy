from __future__ import annotations
import pygame
from pathlib import Path
from .enemy import Enemy
from typing import TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    from .player import Player
    from main.game_panel import GamePanel


class Jaguar(Enemy):
    """
    Jaguar: atravessa o mapa em linha reta sem perseguir o player.
    Nos tiers mais altos faz uma leve curva em direção ao player.
    Dano por toque. Removida quando sai da tela ou morre.
    """

    def __init__(
        self,
        gp: "GamePanel",
        x: float,
        y: float,
        direction: Tuple[float, float],   # vetor normalizado de movimento
        params: dict,
    ) -> None:
        self.gp = gp
        T = gp.tile_size * 1.47   # 0.75 * 1.4 * 1.4

        super().__init__(
            x, y,
            params['speed'],
            params['damage'],
            params['health'],
            size=(int(T), int(T)),
        )

        self.type          = params.get('type', 'jaguar')
        self.curve_strength: float = params.get('curve_strength', 0.0)

        # Velocidade como vetor — permite curva suave
        self._vx, self._vy = float(direction[0]), float(direction[1])

        # Hitbox do corpo — larga e baixa para cobrir o corpo do animal
        solid_W = int(T * 1.26)
        solid_H = int(T * 0.28)   # mais fina
        offset_X = int((T - solid_W) / 2)
        offset_Y = int(T * 0.35)
        self.solid_area = pygame.Rect(offset_X, offset_Y, solid_W, solid_H)

        # Só verifica saída de tela depois de entrar pelo menos uma vez
        self._entered_screen = False
        self.is_dying        = False
        self.kill_registered = False

        # Carrega e pré-gera as 4 orientações do sprite
        self._sprites = self._load_sprites(int(T))

    # ------------------------------------------------------------------
    def _load_sprites(self, size: int) -> dict:
        path = Path(__file__).parent.parent / "assets" / "enemy" / "Jaguar" / "Jaguar_right_720.png"
        raw   = pygame.image.load(str(path)).convert_alpha()
        right = pygame.transform.scale(raw, (size, size))
        return {
            "right": right,
            "left":  pygame.transform.flip(right, True, False),
            "down":  pygame.transform.rotate(right, -90),
            "up":    pygame.transform.rotate(right,  90),
        }

    def _current_sprite(self) -> pygame.Surface:
        """Seleciona o sprite pela direção dominante do vetor de velocidade."""
        if abs(self._vx) >= abs(self._vy):
            return self._sprites["right"] if self._vx >= 0 else self._sprites["left"]
        else:
            return self._sprites["down"] if self._vy >= 0 else self._sprites["up"]

    # ------------------------------------------------------------------
    def is_done(self) -> bool:
        if self.is_dying:
            return True
        if not self._entered_screen:
            return False
        W, H = self.gp.screen_width, self.gp.screen_height
        margin = max(self.w, self.h) + 10
        return (self.x < -margin or self.x > W + margin or
                self.y < -margin or self.y > H + margin)

    # ------------------------------------------------------------------
    def get_rect(self) -> "pygame.Rect":
        sa = self.solid_area
        if abs(self._vy) > abs(self._vx):   # movimento vertical — gira hitbox 90°
            return pygame.Rect(
                int(self.x) + sa.y,   # offset_Y vira offset_X
                int(self.y) + sa.x,   # offset_X vira offset_Y
                sa.height,            # troca largura/altura
                sa.width,
            )
        return super().get_rect()

    # ------------------------------------------------------------------
    def update(self, player: "Player") -> None:
        if self.health <= 0:
            self.is_dying = True
            return

        # Curva suave em direção ao player (só nos tiers altos)
        if self.curve_strength > 0:
            px = player.x - self.x
            py = player.y - self.y
            d  = (px**2 + py**2) ** 0.5 or 1.0
            px, py = px / d, py / d
            self._vx = self._vx * (1.0 - self.curve_strength) + px * self.curve_strength
            self._vy = self._vy * (1.0 - self.curve_strength) + py * self.curve_strength
            # Renormaliza para manter velocidade constante
            d = (self._vx**2 + self._vy**2) ** 0.5 or 1.0
            self._vx /= d
            self._vy /= d

        self.x += self._vx * self.speed
        self.y += self._vy * self.speed

        # Marca que entrou na tela pelo menos uma vez
        W, H = self.gp.screen_width, self.gp.screen_height
        if not self._entered_screen and 0 <= self.x <= W and 0 <= self.y <= H:
            self._entered_screen = True

        # Dano por toque
        if self.get_rect().colliderect(player.get_rect()):
            player.take_damage(self.damage)

    # ------------------------------------------------------------------
    def draw(self, screen: pygame.Surface, player: "Player") -> None:
        if self.is_dying:
            return
        screen.blit(self._current_sprite(), (int(self.x), int(self.y)))

        if self.gp.key_handler.debug_button:
            pygame.draw.rect(screen, (255, 200, 0), self.get_rect(), 2)
