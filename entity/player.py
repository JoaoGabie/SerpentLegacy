# entity/player.py
from __future__ import annotations
import pygame
from typing import Optional, Tuple
from entity.entity import Entity


class Player(Entity):

    def __init__(self, gp, x: int, y: int, params: dict) -> None:
        self.gp = gp
        self.key_h = gp.key_handler
        T = gp.tile_size  # Unidade base (Ex: 48)

        # 1. INICIALIZAÇÃO DA ENTITY (usando params)
        # Passa os stats base para o construtor pai
        super().__init__(
            x, y,
            params['speed'],
            params['base_damage'],
            params['health'],
            size=(T, T)
        )

        # --- 2. APLICA PARÂMETROS DE BALANCEAMENTO ---
        # (Sobrescreve os valores de 'Entity' se necessário, ou define novos)
        self.speed = params['speed']
        self.damage = params['base_damage']
        self.health = params['health']
        self.max_health = params['health']

        # Parâmetros de ataque e invulnerabilidade
        self.attack_frame_delay = params['attack_delay']
        self.invulnerability_duration = params['invulnerability_frames']

        # --- Atributos de Estado ---
        self.is_invulnerable = False
        self.invulnerability_timer = 0
        self.god_mode = False
        self.direction = "down"

        # --- Variáveis de Tamanho para Sprites ---
        self.size_standard = (T, T)  # 48x48 (Padrão)
        self.size_vert = (T, T * 2)  # 48x96 (Ataques UP/DOWN)
        self.size_horz = (T * 2, T)  # 96x48 (Ataques LEFT/RIGHT)

        # --- Hitboxes (Valores fixos relativos ao Tile) ---
        solid_W = int(T / 2.8)  # Largura ~17
        solid_H = int(T * 0.83)  # Altura ~40
        offset_X = int((T - solid_W) / 2)
        offset_Y = T - solid_H
        self.solid_area = pygame.Rect(offset_X, offset_Y, solid_W, solid_H)

        attack_W_h = int(T * 1.125)  # ~54
        attack_H_h = int(T / 3.2)  # ~15
        self.attack_hitbox = pygame.Rect(0, 0, attack_W_h, attack_H_h)

        # --- Contadores de Animação ---
        self.is_attacking = False
        self.attack_frame = 0
        self.attack_frame_counter = 0
        self.is_hitbox_visible = False
        self.sprite_counter = 0
        self.sprite_num = 1
        self.i_wanna_see_all_hitboxes = False

        # --- Carrega Sprites ---
        self.get_player_image()
        self.get_player_attack_image()

    def get_player_image(self) -> None:
        """Carrega e REDIMENSIONA sprites de movimento/standart."""
        try:
            from pathlib import Path
            base_path = Path(__file__).parent.parent / "assets" / "player"
            target = self.size_standard

            # UP
            self.up_standard = self._load_sprite((base_path / "SpritePlayer_UP_Standart.png").resolve(), target)
            self.up1 = self._load_sprite((base_path / "SpritePlayer_UP_walking1.png").resolve(), target)
            self.up2 = self._load_sprite((base_path / "SpritePlayer_UP_walking2.png").resolve(), target)

            # DOWN
            self.down_standard = self._load_sprite((base_path / "SpritePlayer_DOWN_Standart.png").resolve(), target)
            self.down1 = self._load_sprite((base_path / "SpritePlayer_DOWN_walking1.png").resolve(), target)
            self.down2 = self._load_sprite((base_path / "SpritePlayer_DOWN_walking2.png").resolve(), target)

            # LEFT
            self.left_standard = self._load_sprite((base_path / "SpritePlayer_Left_Standart.png").resolve(), target)
            self.left1 = self._load_sprite((base_path / "SpritePlayer_Left_Walking.png").resolve(), target)

            # RIGHT
            self.right_standard = self._load_sprite((base_path / "SpritePlayer_Right_Standart.png").resolve(), target)
            self.right1 = self._load_sprite((base_path / "SpritePlayer_Right_Walking1.png").resolve(), target)

        except pygame.error as e:
            print(f"Erro: Caminho da imagem do Player está incorreto ou a imagem não foi encontrada. {e}")

    def get_player_attack_image(self) -> None:
        """Carrega e REDIMENSIONA sprites de ataque."""
        try:
            from pathlib import Path
            base_path = Path(__file__).parent.parent / "assets" / "player"
            size_v = self.size_vert
            size_h = self.size_horz

            # LEFT (Horizontal)
            self.attack_left1 = self._load_sprite((base_path / "SpritePlayer_LEFT_Atack1.png").resolve(), size_h)
            self.attack_left2 = self._load_sprite((base_path / "SpritePlayer_LEFT_Atack2.png").resolve(), size_h)
            self.attack_left3 = self._load_sprite((base_path / "SpritePlayer_LEFT_Atack3.png").resolve(), size_h)
            self.attack_left4 = self._load_sprite((base_path / "SpritePlayer_LEFT_Atack4.png").resolve(), size_h)

            # RIGHT (Horizontal)
            self.attack_right1 = self._load_sprite((base_path / "SpritePlayer_RIGHT_Atack1.png").resolve(), size_h)
            self.attack_right2 = self._load_sprite((base_path / "SpritePlayer_RIGHT_Atack2.png").resolve(), size_h)
            self.attack_right3 = self._load_sprite((base_path / "SpritePlayer_RIGHT_Atack3.png").resolve(), size_h)
            self.attack_right4 = self._load_sprite((base_path / "SpritePlayer_RIGHT_Atack4.png").resolve(), size_h)

            # UP (Vertical)
            self.attack_up1 = self._load_sprite((base_path / "SpritePlayer_UP_Atack1.png").resolve(), size_v)
            self.attack_up2 = self._load_sprite((base_path / "SpritePlayer_UP_Atack2.png").resolve(), size_v)
            self.attack_up3 = self._load_sprite((base_path / "SpritePlayer_UP_Atack3.png").resolve(), size_v)
            self.attack_up4 = self._load_sprite((base_path / "SpritePlayer_UP_Atack4.png").resolve(), size_v)

            # DOWN (Vertical)
            self.attack_down1 = self._load_sprite((base_path / "SpritePlayer_DOWN_Atack1.png").resolve(), size_v)
            self.attack_down2 = self._load_sprite((base_path / "SpritePlayer_DOWN_Atack2.png").resolve(), size_v)
            self.attack_down3 = self._load_sprite((base_path / "SpritePlayer_DOWN_Atack3.png").resolve(), size_v)
            self.attack_down4 = self._load_sprite((base_path / "SpritePlayer_DOWN_Atack4.png").resolve(), size_v)

        except pygame.error as e:
            print(f"Erro: Caminho da imagem de attack do Player está incorreta ou a imagem não foi encontrada. {e}")

    def _load_sprite(self, path: str, target_size: tuple[int, int]) -> pygame.Surface:
        """Wrapper para carregar e REDIMENSIONAR sprites."""
        original_image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(original_image, target_size)

    def attack(self) -> None:
        self.is_attacking = True
        self.attack_frame = 1

    def update(self) -> None:
        if self.is_invulnerable:
            self.invulnerability_timer -= 1
            if self.invulnerability_timer <= 0:
                self.is_invulnerable = False

        if self.key_h.debug_button:
            self.i_wanna_see_all_hitboxes = True
        else:
            self.i_wanna_see_all_hitboxes = False

        if not self.is_attacking:
            is_moving = False
            if self.key_h.up_pressed or self.key_h.down_pressed or self.key_h.left_pressed or self.key_h.right_pressed:
                is_moving = True

            if self.key_h.up_pressed: self.direction = "up"
            if self.key_h.down_pressed: self.direction = "down"
            if self.key_h.left_pressed: self.direction = "left"
            if self.key_h.right_pressed: self.direction = "right"

            self.update_position()

            if is_moving:
                self.sprite_counter += 1
                if self.sprite_counter > 10:
                    self.sprite_num = (self.sprite_num % 3) + 1  # Cicla 1, 2, 3
                    self.sprite_counter = 0
            else:
                self.sprite_num = 1

        if self.key_h.button_attack_pressed and not self.is_attacking:
            self.attack()

        if self.is_attacking:
            self.attack_frame_counter += 1
            if self.attack_frame_counter >= self.attack_frame_delay:
                self.attack_frame += 1
                self.attack_frame_counter = 0

                # ATENÇÃO: 'attack_damage_frame' deve vir do DifficultyHandler
                # if self.attack_frame == self.attack_damage_frame:
                if self.attack_frame == 4:  # Mantendo 4 por enquanto
                    self.is_hitbox_visible = True
                    self.update_attack_hitbox_position()
                else:
                    self.is_hitbox_visible = False

                if self.attack_frame > 4:
                    self.is_attacking = False
                    self.attack_frame = 1
                    self.is_hitbox_visible = False

    def update_position(self) -> None:
        dx = 0.0
        dy = 0.0
        if self.key_h.up_pressed: dy -= self.speed
        if self.key_h.down_pressed: dy += self.speed
        if self.key_h.left_pressed: dx -= self.speed
        if self.key_h.right_pressed: dx += self.speed

        if dx != 0 and dy != 0:
            norm = (dx ** 2 + dy ** 2) ** 0.5
            dx = (dx / norm) * self.speed
            dy = (dy / norm) * self.speed

        self.x += dx
        self.y += dy

    def update_attack_hitbox_position(self) -> None:
        T = self.gp.tile_size
        width_h, height_h = int(T * 1.125), int(T / 3.2)
        px, py = int(self.x), int(self.y)

        if self.direction == "up":
            self.attack_hitbox.x, self.attack_hitbox.y = px + int(T / 2.66), py - int(T * 0.895)
            self.attack_hitbox.width, self.attack_hitbox.height = height_h, width_h
        elif self.direction == "down":
            self.attack_hitbox.x, self.attack_hitbox.y = px + int(T / 2.66), py + int(T * 0.75)
            self.attack_hitbox.width, self.attack_hitbox.height = height_h, width_h
        elif self.direction == "left":
            self.attack_hitbox.x, self.attack_hitbox.y = px - int(T * 0.83), py + int(T / 2.66)
            self.attack_hitbox.width, self.attack_hitbox.height = width_h, height_h
        elif self.direction == "right":
            self.attack_hitbox.x, self.attack_hitbox.y = px + int(T * 0.6875), py + int(T / 2.66)
            self.attack_hitbox.width, self.attack_hitbox.height = width_h, height_h

    def get_attack_rect(self) -> Optional[pygame.Rect]:
        return self.attack_hitbox if self.is_hitbox_visible else None

    def draw(self, screen: pygame.Surface) -> None:
        if self.is_invulnerable and self.invulnerability_timer % 8 < 4:
            return  # Pula o desenho (pisca)

        image = None
        draw_x, draw_y = int(self.x), int(self.y)
        T = self.gp.tile_size

        if self.is_attacking:
            if self.direction == "up":
                if self.attack_frame == 1:
                    image = self.attack_up1
                elif self.attack_frame == 2:
                    image = self.attack_up2
                elif self.attack_frame == 3:
                    image = self.attack_up3
                elif self.attack_frame == 4:
                    image = self.attack_up4
                draw_y -= T
            elif self.direction == "down":
                if self.attack_frame == 1:
                    image = self.attack_down1
                elif self.attack_frame == 2:
                    image = self.attack_down2
                elif self.attack_frame == 3:
                    image = self.attack_down3
                elif self.attack_frame == 4:
                    image = self.attack_down4
            elif self.direction == "left":
                if self.attack_frame == 1:
                    image = self.attack_left1
                elif self.attack_frame == 2:
                    image = self.attack_left2
                elif self.attack_frame == 3:
                    image = self.attack_left3
                elif self.attack_frame == 4:
                    image = self.attack_left4
                draw_x -= T
            elif self.direction == "right":
                if self.attack_frame == 1:
                    image = self.attack_right1
                elif self.attack_frame == 2:
                    image = self.attack_right2
                elif self.attack_frame == 3:
                    image = self.attack_right3
                elif self.attack_frame == 4:
                    image = self.attack_right4
        else:
            if self.direction == "up":
                if self.sprite_num == 1:
                    image = self.up_standard
                elif self.sprite_num == 2:
                    image = self.up1
                elif self.sprite_num == 3:
                    image = self.up2
            elif self.direction == "down":
                if self.sprite_num == 1:
                    image = self.down_standard
                elif self.sprite_num == 2:
                    image = self.down1
                elif self.sprite_num == 3:
                    image = self.down2
            elif self.direction == "left":
                if self.sprite_num == 1:
                    image = self.left_standard
                elif self.sprite_num == 2:
                    image = self.left1
                elif self.sprite_num == 3:
                    image = self.left_standard
            elif self.direction == "right":
                if self.sprite_num == 1:
                    image = self.right_standard
                elif self.sprite_num == 2:
                    image = self.right1
                elif self.sprite_num == 3:
                    image = self.right_standard

        if image:
            screen.blit(image, (draw_x, draw_y))
        else:
            # Fallback se nenhuma imagem for selecionada
            pygame.draw.rect(screen, (255, 0, 255), (draw_x, draw_y, T, T))  # Desenha um quadrado rosa

        if self.is_hitbox_visible and self.i_wanna_see_all_hitboxes:
            pygame.draw.rect(screen, (255, 0, 0), self.attack_hitbox, 2)

        if self.i_wanna_see_all_hitboxes:
            solid_rect = pygame.Rect(int(self.x) + self.solid_area.x, int(self.y) + self.solid_area.y,
                                     self.solid_area.width, self.solid_area.height)
            pygame.draw.rect(screen, (0, 255, 0), solid_rect, 2)

    def take_damage(self, amount: int) -> None:
        if self.god_mode:
            return
        if not self.is_invulnerable:
            self.health -= amount
            self.is_invulnerable = True
            self.invulnerability_timer = self.invulnerability_duration