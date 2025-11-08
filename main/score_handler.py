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
            'snake': 25,
            # Adicione outros tipos de inimigos e seus pontos aqui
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
        """Desenha o HUD de pontuação na tela com uma sombra."""
        score_text = f"SCORE: {self.score:06d}"  # Formata com 6 dígitos, ex: 000125

        # Posição (topo esquerdo)
        x, y = 15, 10

        # 1. Desenha a sombra
        text_surf_shadow = self.font.render(score_text, True, self.shadow_color)
        screen.blit(text_surf_shadow, (x + self.shadow_offset, y + self.shadow_offset))

        # 2. Desenha o texto principal
        text_surf = self.font.render(score_text, True, self.color)
        screen.blit(text_surf, (x, y))