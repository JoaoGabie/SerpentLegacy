# score_handler.py
import pygame
from pathlib import Path


class ScoreHandler:
    """
    Gerencia a pontuação, combos (futuro) e o desenho do HUD.
    """

    def __init__(self, gp):
        self.gp = gp
        self.score = 0
        self.points_map = {
            'snake':   5,
            'Gorilla': 15,
            'jaguar':  8,
            'Eagle':   10,
        }

        # Carrega a fonte 8-bit
        # ATENÇÃO: Altere 'your_font_name.ttf' para o nome real do seu arquivo de fonte
        font_path = self.gp.assets['fonts']['8bit']
        try:
            self.font = pygame.font.Font(font_path, 32)  # Tamanho da fonte
        except FileNotFoundError:
            print(f"AVISO: Fonte 8-bit não encontrada em {font_path}. Usando fonte padrão.")
            self.font = pygame.font.SysFont("consolas", 24)

        self.color = (255, 255, 255)  # Cor do texto (Branco)
        self.shadow_color = (60, 60, 60)  # Cor da sombra
        self.shadow_offset = 2  # Deslocamento da sombra em pixels

    def add(self, points: int):
        """Adiciona uma quantidade específica de pontos."""
        self.score += points

    def register_kill(self, enemy_type: str):
        """Registra a morte de um inimigo e adiciona pontos com base em seu tipo."""
        points = self.points_map.get(enemy_type, 0)
        self.add(points)

    def get_score(self) -> int:
        """Retorna a pontuação atual."""
        return self.score

    def reset(self):
        """Reseta a pontuação para zero."""
        self.score = 0

    def update(self, dt: float):
        """Atualiza a lógica de pontuação (ex: expirar combos - futuro)."""
        pass  # Nenhuma lógica de update por enquanto

    def draw(self, screen: pygame.Surface):
        x, y = 15, 10

        score_text = f"SCORE: {self.score:06d}"
        shadow = self.font.render(score_text, True, self.shadow_color)
        screen.blit(shadow, (x + self.shadow_offset, y + self.shadow_offset))
        screen.blit(self.font.render(score_text, True, self.color), (x, y))

        score_h = self.font.get_height()
        hp_y = y + score_h + 4

        hp_text = "HP: "
        hp_label = self.font.render(hp_text, True, self.color)
        screen.blit(self.font.render(hp_text, True, self.shadow_color),
                    (x + self.shadow_offset, hp_y + self.shadow_offset))
        screen.blit(hp_label, (x, hp_y))

        heart_size = score_h - 4
        heart_gap = 4
        label_w = self.font.size(hp_text)[0]
        hx = x + label_w

        player = self.gp.player
        for i in range(player.max_health):
            color = (220, 40, 40) if i < player.health else (80, 80, 80)
            pygame.draw.rect(screen, color, (hx, hp_y + 2, heart_size, heart_size - 2))
            hx += heart_size + heart_gap