from __future__ import annotations
import pygame
from .enemy import Enemy
from typing import TYPE_CHECKING, Set

if TYPE_CHECKING:
    from .player import Player
    from main.game_panel import GamePanel

# Frames totais da animação de ataque simulada (sem sprites)
_ATTACK_TOTAL_FRAMES = 50
# Frames totais da animação de morte simulada
_DEATH_TOTAL_FRAMES  = 40


class Gorilla(Enemy):
    """
    Gorila: lento, grande, bate forte.
    Sem sprites — renderiza como retângulo colorido.
    Hitbox de ataque larga (slam no chão) visível no modo debug.
    """

    # Cor do corpo e da hitbox de ataque no debug
    COLOR_BODY   = (80,  45,  15)   # marrom escuro
    COLOR_ATTACK = (200, 80,   0)   # laranja
    COLOR_DYING  = (120, 70,  30)   # marrom desbotado

    def __init__(self, gp: "GamePanel", x: int, y: int, params: dict) -> None:
        self.gp = gp
        T = gp.tile_size * 2.0       # dobro do player (tile_size * 1)

        super().__init__(
            x, y,
            params['speed'],
            params['damage'],
            params['health'],
            size=(int(T), int(T)),
        )

        self.type = params.get('type', 'Gorilla')

        # Parâmetros de IA / combate
        self.attack_range            = params['attack_range']
        self.follow_stop_distance    = params['follow_stop_distance']
        self.attack_cooldown: int    = params['attack_cooldown']
        self.when_apply_damage_in_frames: Set[int] = params['when_apply_damage_in_frames']
        self.attack_animation_speed: int = params['attack_animation_speed']
        self.walking_animation_speed: int= params['walking_animation_speed']

        # Hitbox do corpo
        solid_W = int(T * 0.70)
        solid_H = int(T * 0.70)
        self.solid_area = pygame.Rect(
            int((T - solid_W) / 2),
            int((T - solid_H) / 2),
            solid_W, solid_H,
        )

        # Estado
        self.facing_right             = True
        self.is_attacking             = False
        self.is_dying                 = False
        self.kill_registered          = False
        self.damage_applied_this_attack = False
        self.cooldown_timer           = 0
        self.sprite_num               = 0      # frame counter reutilizado
        self.sprite_counter           = 0
        self._attack_lock_x           = 0.0
        self._attack_lock_y           = 0.0

        # Sprite (único frame, sem animação)
        from pathlib import Path
        sprite_path = Path(__file__).parent.parent / "assets" / "enemy" / "Gorilla" / "Gorilla_Right_720.png"
        raw = pygame.image.load(str(sprite_path)).convert_alpha()
        self._sprite_right = pygame.transform.scale(raw, (int(self.w), int(self.h)))
        self._sprite_left  = pygame.transform.flip(self._sprite_right, True, False)

    # ------------------------------------------------------------------
    # Hitbox de ataque — slam largo e baixo, centralizado no gorila
    # ------------------------------------------------------------------
    def _get_attack_rect(self) -> pygame.Rect:
        T   = self.gp.tile_size
        w   = int(T * 2.2)          # bem largo
        h   = int(T * 0.55)         # baixo (nível do chão)
        cx  = int(self._attack_lock_x + self.w / 2 - w / 2)
        cy  = int(self._attack_lock_y + self.h - h)   # fundo do sprite
        return pygame.Rect(cx, cy, w, h)

    # ------------------------------------------------------------------
    # is_done — animação de morte terminou, pode ser removido
    # ------------------------------------------------------------------
    def is_done(self) -> bool:
        return self.is_dying and self.sprite_num >= _DEATH_TOTAL_FRAMES

    # ------------------------------------------------------------------
    # update
    # ------------------------------------------------------------------
    def update(self, player: "Player") -> None:
        # Transição para morte
        if self.health <= 0 and not self.is_dying:
            self.is_dying  = True
            self.sprite_num = 0
            return

        if self.is_dying:
            self.sprite_num += 1
            return

        if self.cooldown_timer > 0:
            self.cooldown_timer -= 1

        dist = pygame.math.Vector2(self.x, self.y).distance_to(
               pygame.math.Vector2(player.x, player.y))

        if self.is_attacking:
            self.x, self.y = self._attack_lock_x, self._attack_lock_y

            # Avança o frame counter
            self.sprite_counter += 1
            if self.sprite_counter >= self.attack_animation_speed:
                self.sprite_counter = 0
                self.sprite_num    += 1

            # Janela de dano
            if (self.sprite_num in self.when_apply_damage_in_frames
                    and not self.damage_applied_this_attack):
                if self._get_attack_rect().colliderect(player.get_rect()):
                    player.take_damage(self.damage)
                self.damage_applied_this_attack = True

            # Fim do ataque
            if self.sprite_num >= _ATTACK_TOTAL_FRAMES:
                self.is_attacking               = False
                self.cooldown_timer             = self.attack_cooldown
                self.damage_applied_this_attack = False
                self.sprite_num                 = 0

        else:
            can_attack = (dist < self.attack_range and self.cooldown_timer == 0)
            if can_attack:
                self.facing_right       = (player.x > self.x)
                self.is_attacking       = True
                self.sprite_num         = 0
                self.sprite_counter     = 0
                self.damage_applied_this_attack = False
                self._attack_lock_x     = self.x
                self._attack_lock_y     = self.y
            elif dist > self.follow_stop_distance:
                dx = player.x - self.x
                dy = player.y - self.y
                d  = (dx**2 + dy**2) ** 0.5 or 1
                self.x += (dx / d) * self.speed
                self.y += (dy / d) * self.speed
                self.facing_right = dx > 0

    # ------------------------------------------------------------------
    # draw — retângulo colorido + hitboxes no debug
    # ------------------------------------------------------------------
    def draw(self, screen: pygame.Surface, player: "Player") -> None:
        rx, ry = int(self.x), int(self.y)

        # Sprite com flip horizontal conforme direção
        sprite = self._sprite_right if self.facing_right else self._sprite_left
        screen.blit(sprite, (rx, ry))

        # Tint vermelho semitransparente ao morrer
        if self.is_dying:
            tint = pygame.Surface((int(self.w), int(self.h)), pygame.SRCALPHA)
            alpha = min(200, int(200 * self.sprite_num / _DEATH_TOTAL_FRAMES))
            tint.fill((120, 30, 30, alpha))
            screen.blit(tint, (rx, ry))

        # Barra de progresso do ataque (telegraph visual)
        if self.is_attacking and not self.is_dying:
            bar_w  = int(self.w)
            bar_h  = 4
            filled = int(bar_w * self.sprite_num / _ATTACK_TOTAL_FRAMES)
            pygame.draw.rect(screen, (40, 40, 40),   (rx, ry - 8, bar_w, bar_h))
            pygame.draw.rect(screen, (255, 160, 0),  (rx, ry - 8, filled, bar_h))

        if self.gp.key_handler.debug_button:
            # Hitbox do corpo
            pygame.draw.rect(screen, (255, 0, 0), self.get_rect(), 2)
            # Hitbox de ataque (só durante a janela de dano)
            if self.is_attacking and self.sprite_num in self.when_apply_damage_in_frames:
                pygame.draw.rect(screen, self.COLOR_ATTACK, self._get_attack_rect(), 3)
