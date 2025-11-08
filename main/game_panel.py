import pygame
import random
from pathlib import Path  # Adicionado para Path

# --- NOVOS IMPORTS ---
from score_handler import ScoreHandler
from difficulty_handler import DifficultyHandler
from enemy_spawner import EnemySpawner
# ---------------------

from key_handler import KeyHandler
from collision import CollisionChecker
from entity.player import Player
from entity.snake import Snake
from entity.entity import Entity


class GamePanel:
    # --- configurações de tela ---
    original_tile_size = 16
    scale = 3
    tile_size = original_tile_size * scale
    max_cols = 16
    max_rows = 12
    screen_width = tile_size * max_cols
    screen_height = tile_size * max_rows
    FPS = 60

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("SerpentLegacy")

        # lógica interna
        self.clock = pygame.time.Clock()
        self.running = True
        self.random = random.Random()
        self.start_time = pygame.time.get_ticks()  # Registra o tempo de início

        # --- ASSETS (Necessário para o ScoreHandler) ---
        # ATENÇÃO: Coloque o caminho correto da sua fonte aqui
        self.assets = {
            'fonts': {
                '8bit': 'assets/fonts/sua_fonte_8bit.ttf'  # <-- MUDE ISSO
            }
        }

        # --- NOVOS HANDLERS ---
        self.key_handler = KeyHandler()
        self.collision_checker = CollisionChecker(self)
        # Usa a nova inicialização do difficulty_handler.py
        self.difficulty_handler = DifficultyHandler(tile_size=self.tile_size, fps=self.FPS)
        self.score_handler = ScoreHandler(self)
        self.enemy_spawner = EnemySpawner(self, self.difficulty_handler)

        # limites do mapa (usados pelo spawner)
        self.limit_width = 646
        self.limit_height = 466

        # backgrounds
        try:
            base_path = Path(__file__).parent.parent / "assets" / "world"
            self.bg = pygame.image.load((base_path / "threes_tropical_top.png").resolve()).convert_alpha()
            self.bg = pygame.transform.scale(self.bg, (self.screen_width, self.screen_height))
            self.bg_top = pygame.image.load((base_path / "threes_tropical_down.png").resolve()).convert_alpha()
            self.bg_top = pygame.transform.scale(self.bg_top, (self.screen_width, self.screen_height))
        except Exception as e:
            print(f"⚠️ Erro ao carregar background: {e}")
            self.bg = self.bg_top = None

        # --- CRIAÇÃO DO PLAYER (usando DifficultyHandler) ---
        # Pega os parâmetros iniciais do player
        player_params = self.difficulty_handler.get_player_params(elapsed_s=0, score=0)
        # ATENÇÃO: self.player.__init__ precisa ser atualizado para aceitar 'player_params'
        self.player = Player(self, 100, 200, player_params)

        self.snakes: list[Snake] = []
        # A lista de inimigos agora é gerenciada pelo spawner e pelo update
        # self.manage_snakes(25) # <-- REMOVIDO

    # ==========================================================
    # loop principal
    # ==========================================================
    def start_game_loop(self):
        self.start_time = pygame.time.get_ticks()  # Garante que o tempo comece aqui
        while self.running:
            # Calcula o delta time (dt) e o tempo total
            dt = self.clock.tick(self.FPS) / 1000.0
            total_elapsed_s = (pygame.time.get_ticks() - self.start_time) / 1000.0

            self.handle_events()
            self.update(dt, total_elapsed_s)  # Passa o tempo para o update
            self.draw()
        pygame.quit()

    # ==========================================================
    # eventos
    # ==========================================================
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            self.key_handler.handle_event(event)

    # ==========================================================
    # lógica principal (update) - AGORA REFATORADO
    # ==========================================================
    def update(self, dt: float, total_elapsed_s: float):

        current_score = self.score_handler.get_score()

        # --- 1. Atualiza Handlers ---
        self.score_handler.update(dt)
        # O novo difficulty_handler (File 2) não possui método update()
        # self.difficulty_handler.update(...)

        # --- 2. Spawner de Inimigos ---
        # O spawner decide quando e quantos inimigos criar
        new_enemies = self.enemy_spawner.update(dt, total_elapsed_s, current_score, self.snakes)
        for new_enemy in new_enemies:
            if isinstance(new_enemy, Snake):
                self.snakes.append(new_enemy)
            # Adicione 'elif isinstance(new_enemy, Gorilla):' etc. aqui

        # --- 3. Atualiza Entidades e Colisões ---
        self.collision_checker.check_screen_limits(self.player)
        self.collision_checker.check_all_snakes_collision(self.snakes)
        self.collision_checker.check_attack_collision(self.player, self.snakes)

        # --- atualiza cada cobra ---
        for snake in self.snakes[:]:  # cópia para remoção segura
            snake.update(self.player)

            # # Colisão de toque (dano é gerenciado pelo player e seus iframes)
            # if self.collision_checker.check_collision(self.player, snake):
            #     self.player.take_damage(snake.damage)  # Assumindo que snake.damage existe

            # Verifica se a cobra morreu
            if not snake.is_alive():
                self.score_handler.register_kill(snake.type)  # <-- ADICIONA PONTOS
                self.snakes.remove(snake)

        # --- atualiza player ---
        self.player.update()
        if self.player.health <= 0:
            print("💀 Game Over")
            self.running = False

        # self.manage_snakes(5) # <-- REMOVIDO

    # ==========================================================
    # manage_snakes (REMOVIDO)
    # ==========================================================
    # O método manage_snakes() foi removido.
    # Sua lógica agora está em enemy_spawner.py

    # ==========================================================
    # desenho
    # ==========================================================
    def draw(self):
        # 1. LAYER BASE (cor sólida/fundo)
        self.screen.fill((0, 0, 0))

        # 2. LAYER INFERIOR
        if self.bg_top:
            self.screen.blit(self.bg_top, (0, 0, self.screen_height, self.screen_height))

        # 3. ENTIDADES
        for snake in self.snakes:
            snake.draw(self.screen, self.player)
        self.player.draw(self.screen)

        # 4. LAYER SUPERIOR
        if self.bg:
            self.screen.blit(self.bg, (0, 0, self.screen_width, self.screen_height))

        # --- 5. LAYER UI (HUD) ---
        self.score_handler.draw(self.screen)

        # 6. DEBUG (sempre por último)
        if self.key_handler.debug_button:
            self.draw_debug(pygame.time.get_ticks())  # Passa o tempo para o debug

        pygame.display.flip()

    # ==========================================================
    # debug overlay
    # ==========================================================
    def draw_debug(self, current_time_ticks):
        total_elapsed_s = (current_time_ticks - self.start_time) / 1000.0
        wave_info = self.difficulty_handler.current_wave_info(total_elapsed_s)
        wave_text = f"WAVE: {wave_info['active']} ({wave_info['time_left']:.1f}s)"

        font = pygame.font.SysFont("consolas", 16)
        debug_text = (
            f"Snakes: {len(self.snakes)} | "
            f"Vida: {self.player.health} | "
            f"Score: {self.score_handler.get_score()} | "
            f"Time: {total_elapsed_s:.1f}s | "
            f"{wave_text}"
        )
        text_surf = font.render(debug_text, True, (255, 255, 0))
        self.screen.blit(text_surf, (10, 10))