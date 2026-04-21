# entity/snake.py
from __future__ import annotations
import pygame
from .enemy import Enemy
from typing import TYPE_CHECKING, Set

# Usado para evitar importação circular
if TYPE_CHECKING:
    from .player import Player
    from main.game_panel import GamePanel


class Snake(Enemy):
    """
    Versão Python da Snake, agora controlada por parâmetros do DifficultyHandler.
    """

    def __init__(self, gp: "GamePanel", x: int, y: int, params: dict) -> None:
        self.gp = gp
        T = gp.tile_size * 0.45

        # 1. INICIALIZAÇÃO DA ENTITY (usando params)
        super().__init__(
            x, y,
            params['speed'],
            params['damage'],
            params['health'],
            size=(T, T)  # Sprite da cobra terá o tamanho de um tile
        )

        # Tipo para o ScoreHandler
        self.type = params.get('type', 'snake')

        # Parâmetros de IA e Combate
        self.attack_range = params['attack_range']
        self.follow_stop_distance = params['follow_stop_distance']
        self.attack_cooldown = params['attack_cooldown']
        self.when_apply_damage_in_frames: Set[int] = params['when_apply_damage_in_frames']
        self.touch_damage_only = params.get('touch_damage_only', False)

        # Velocidade das animações
        self.walking_animation_speed = params['walking_animation_speed']
        self.attack_animation_speed = params['attack_animation_speed']

        # --- Atributos de Estado ---
        self.direction = "right"
        self.facing_right = True
        self.is_attacking = False
        self.is_dying = False
        self.damage_applied_this_attack = False
        self.cooldown_timer = 0
        self.sprite_num = 0
        self.sprite_counter = 0

        # --- HITBOX (proporcional ao 22x22 do Java) ---
        # (Isso também poderia vir do DifficultyHandler, mas vamos manter fixo por enquanto)
        solid_W = int(T * 0.45)  # ~22 pixels
        solid_H = int(T * 0.45)  # ~22 pixels
        offset_X = int((T - solid_W) / 2)
        offset_Y = int((T - solid_H) / 2)
        self.solid_area = pygame.Rect(offset_X, offset_Y, solid_W, solid_H)

        self._attack_lock_x = 0
        self._attack_lock_y = 0
        self.kill_registered = False

        # Carrega os sprites (agora em 48x48)
        self.load_sprites()

    def _load_sprite_sheet(self, path_template: str, frame_count: int) -> list[pygame.Surface]:
        sprites = []
        for i in range(1, frame_count + 1):
            path = path_template.format(i)
            try:
                img = pygame.image.load(path).convert_alpha()
                # Redimensiona o sprite para o tamanho da entidade (T, T)
                img = pygame.transform.scale(img, (self.w, self.h))
                sprites.append(img)
            except pygame.error:
                print(f"Aviso: Não foi possível carregar o sprite: {path}")
        return sprites

    def load_sprites(self):
        from pathlib import Path
        attack_folder_name = "Atack"
        if not (Path(__file__).parent.parent / "assets" / "enemy" / "Snake" / attack_folder_name).exists():
            attack_folder_name = "Attack"

        base_path = Path(__file__).parent.parent / "assets" / "enemy" / "Snake"
        walk_path_right = str(base_path / "Walking" / "Snake_Right_walking{}.png")
        walk_path_left = str(base_path / "Walking" / "Snake_Left_walking{}.png")
        attack_path_right = str(base_path / attack_folder_name / "Snake_Right_attack{}.png")
        attack_path_left = str(base_path / attack_folder_name / "Snake_Left_attack{}.png")
        die_path_right = str(base_path / "Dying" / "Snake_Right_dying{}.png")
        die_path_left = str(base_path / "Dying" / "Snake_Left_dying{}.png")

        self.walking_sprites_right = self._load_sprite_sheet(walk_path_right, 4)
        self.walking_sprites_left = self._load_sprite_sheet(walk_path_left, 4)
        self.attack_sprites_right = self._load_sprite_sheet(attack_path_right, 10)
        self.attack_sprites_left = self._load_sprite_sheet(attack_path_left, 10)
        self.dying_sprites_right = self._load_sprite_sheet(die_path_right, 10)
        self.dying_sprites_left = self._load_sprite_sheet(die_path_left, 10)

        if self.walking_sprites_right:
            self.image = self.walking_sprites_right[0]
        else:
            self.image = pygame.Surface((self.w, self.h), pygame.SRCALPHA)  # Placeholder

    def get_sprite_list(self, state: str):
        if state == "dying":
            return self.dying_sprites_right if self.facing_right else self.dying_sprites_left
        elif state == "attacking":
            return self.attack_sprites_right if self.facing_right else self.attack_sprites_left
        else:  # walking
            return self.walking_sprites_right if self.facing_right else self.walking_sprites_left

    def _start_attack(self, player: "Player") -> None:
        self.facing_right = (player.x > self.x)
        self.is_attacking = True
        self.sprite_num = 0
        self.damage_applied_this_attack = False
        self._attack_lock_x = self.x
        self._attack_lock_y = self.y

    def _get_attack_rect(self) -> pygame.Rect:
        reach = int(self.attack_range + self.w)
        atk_h = int(self.h)
        cx = int(self._attack_lock_x + self.w / 2)
        cy = int(self._attack_lock_y)
        if self.facing_right:
            return pygame.Rect(cx, cy, reach, atk_h)
        else:
            return pygame.Rect(cx - reach, cy, reach, atk_h)

    def is_done(self) -> bool:
        """True quando a animação de morte terminou e a cobra pode ser removida."""
        if not self.is_dying:
            return False
        dying_sprites = self.get_sprite_list("dying")
        if not dying_sprites:
            return True
        return self.sprite_num >= len(dying_sprites) - 1

    def update(self, player: "Player") -> None:
        if self.health <= 0 and not self.is_dying:
            self.is_dying = True
            self.sprite_num = 0
            return  # Morre

        if self.is_dying:
            dying_sprites = self.get_sprite_list("dying")
            self.update_animation(dying_sprites, self.walking_animation_speed, loop=False)
            return  # Continua morrendo

        if self.cooldown_timer > 0:
            self.cooldown_timer -= 1

        player_pos = pygame.math.Vector2(player.x, player.y)
        snake_pos = pygame.math.Vector2(self.x, self.y)
        distance_to_player = snake_pos.distance_to(player_pos)

        if self.is_attacking:
            self.x, self.y = self._attack_lock_x, self._attack_lock_y  # Trava posição
            attack_sprites = self.get_sprite_list("attacking")
            self.update_animation(attack_sprites, self.attack_animation_speed)

            if self.sprite_num in self.when_apply_damage_in_frames and not self.damage_applied_this_attack:
                if self._get_attack_rect().colliderect(player.get_rect()):
                    player.take_damage(self.damage)
                self.damage_applied_this_attack = True

            if self.sprite_num >= len(attack_sprites) - 1:
                self.is_attacking = False
                self.cooldown_timer = self.attack_cooldown
                self.damage_applied_this_attack = False
                self.sprite_num = 0
        else:
            # Lógica de Perseguir ou Iniciar Ataque
            can_attack = (distance_to_player < self.attack_range and
                          self.cooldown_timer == 0 and
                          not self.touch_damage_only)

            if can_attack:
                self._start_attack(player)
            elif distance_to_player > self.follow_stop_distance:
                self.follow_player(player)
                walking_sprites = self.get_sprite_list("walking")
                self.update_animation(walking_sprites, self.walking_animation_speed)
            else:
                self.facing_right = (player.x > self.x)
                # Opcional: animar "parado"
                walking_sprites = self.get_sprite_list("walking")
                self.update_animation(walking_sprites, self.walking_animation_speed)

    def follow_player(self, player: "Player"):
        dx = player.x - self.x
        dy = player.y - self.y
        distance = (dx ** 2 + dy ** 2) ** 0.5

        if distance > 0:
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed
            self.facing_right = dx > 0

    def update_animation(self, sprite_list: list, speed: int, loop=True):
        self.sprite_counter += 1
        if self.sprite_counter >= speed:
            self.sprite_counter = 0
            if self.sprite_num < len(sprite_list) - 1:
                self.sprite_num += 1
            elif loop:
                self.sprite_num = 0

    def draw(self, screen: pygame.Surface, player: "Player") -> None:
        current_image = None
        sprite_list = []

        if self.is_dying:
            sprite_list = self.get_sprite_list("dying")
        elif self.is_attacking:
            sprite_list = self.get_sprite_list("attacking")
        else:
            sprite_list = self.get_sprite_list("walking")

        if sprite_list and self.sprite_num < len(sprite_list):
            current_image = sprite_list[self.sprite_num]

        if current_image:
            screen.blit(current_image, (self.x, self.y))

        if self.gp.key_handler.debug_button:
            pygame.draw.rect(screen, (255, 0, 0), self.get_rect(), 2)
            if self.is_attacking:
                pygame.draw.rect(screen, (255, 165, 0), self._get_attack_rect(), 2)