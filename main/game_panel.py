import pygame
import random
from pathlib import Path  # Adicionado para Path

# --- NOVOS IMPORTS ---
from main.score_handler import ScoreHandler
from main.difficulty_handler import DifficultyHandler
from main.enemy_spawner import EnemySpawner
# ---------------------

from main.key_handler import KeyHandler
from main.collision import CollisionChecker
from entity.player import Player
from entity.snake import Snake
from entity.gorilla import Gorilla
from entity.jaguar import Jaguar
from entity.eagle import Eagle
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
        self.game_state = 'playing'  # 'playing' | 'game_over'
        self.tpose_mode  = False
        self.tpose_phase = 0          # 0=frozen  1=attacking
        self.eagle_demo_mode   = False
        self.k_pattern_index   = 0
        self.k_pattern_label   = ''
        self.random = random.Random()
        self.start_time = pygame.time.get_ticks()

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
        self.corpses: list[Snake] = []
        self.max_corpses = 10
        # A lista de inimigos agora é gerenciada pelo spawner e pelo update
        # self.manage_snakes(25) # <-- REMOVIDO

    # ==========================================================
    # loop principal
    # ==========================================================
    def start_game_loop(self):
        self.start_time = pygame.time.get_ticks()
        while self.running:
            dt = self.clock.tick(self.FPS) / 1000.0
            total_elapsed_s = (pygame.time.get_ticks() - self.start_time) / 1000.0

            self.handle_events()
            if self.game_state == 'playing':
                self.update(dt, total_elapsed_s)
            self.draw()
        pygame.quit()

    # ==========================================================
    # eventos
    # ==========================================================
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if self.game_state == 'game_over' and event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self._restart_game()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_g:
                    self.score_handler.add(50)
                elif event.key == pygame.K_h:
                    self.player.god_mode = not self.player.god_mode
                elif event.key == pygame.K_j:
                    self.eagle_demo_mode = False
                    self._toggle_tpose()
                elif event.key == pygame.K_k:
                    self._spawn_eagle_pattern()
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

        # --- 2. Spawner (desativado no T-pose e eagle demo) ---
        if not self.tpose_mode and not self.eagle_demo_mode:
            new_enemies = self.enemy_spawner.update(dt, total_elapsed_s, current_score, self.snakes)
            for new_enemy in new_enemies:
                if isinstance(new_enemy, (Snake, Gorilla, Jaguar, Eagle)):
                    self.snakes.append(new_enemy)

        # Auto-sai do eagle_demo quando todas as águias terminaram
        if self.eagle_demo_mode and not self.snakes:
            self.eagle_demo_mode = False

        # --- 3. Atualiza Entidades e Colisões ---
        self.collision_checker.check_screen_limits(self.player)
        if not self.tpose_mode:
            self.collision_checker.check_all_snakes_collision(self.snakes)
        self.collision_checker.check_attack_collision(self.player, self.snakes)

        # --- atualiza cada inimigo ---
        for enemy in self.snakes[:]:
            if self.tpose_mode:
                if self.tpose_phase == 1:
                    self._tpose_attack_update(enemy)
                # phase 0 → congelado, sem update
            else:
                enemy.update(self.player)

            if not enemy.is_alive() and not enemy.kill_registered:
                self.score_handler.register_kill(enemy.type)
                enemy.kill_registered = True

            if enemy.is_done():
                self.snakes.remove(enemy)
                if not self.tpose_mode:
                    self.corpses.append(enemy)
                    if len(self.corpses) > self.max_corpses:
                        self.corpses.pop(0)

        # --- atualiza player ---
        self.player.update()
        if self.player.health <= 0:
            self.game_state = 'game_over'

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
        for corpse in self.corpses:
            corpse.draw(self.screen, self.player)
        for snake in self.snakes:
            snake.draw(self.screen, self.player)
        self.player.draw(self.screen)

        # 4. LAYER SUPERIOR
        if self.bg:
            self.screen.blit(self.bg, (0, 0, self.screen_width, self.screen_height))

        # --- 5. LAYER UI (HUD) ---
        self.score_handler.draw(self.screen)

        if self.game_state == 'game_over':
            self._draw_game_over()

        # --- HUD de modo especial ---
        if self.tpose_mode:
            phase_label = "[ ATACANDO - J para sair ]" if self.tpose_phase == 1 else "[ T-POSE - J para atacar ]"
            self._draw_mode_label(phase_label, (255, 220, 50))
        elif self.eagle_demo_mode and self.k_pattern_label:
            self._draw_mode_label(f"EAGLE: {self.k_pattern_label}  [ K = próximo ]", (100, 200, 255))

        # 6. DEBUG (sempre por último)
        if self.key_handler.debug_button:
            self.draw_debug(pygame.time.get_ticks())

        pygame.display.flip()

    # ==========================================================
    # debug overlay
    # ==========================================================
    def _draw_game_over(self):
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        font_big = pygame.font.SysFont("consolas", 64, bold=True)
        font_med = pygame.font.SysFont("consolas", 32)
        font_small = pygame.font.SysFont("consolas", 24)

        cx = self.screen_width // 2
        cy = self.screen_height // 2

        title = font_big.render("GAME OVER", True, (220, 40, 40))
        self.screen.blit(title, title.get_rect(center=(cx, cy - 70)))

        score_surf = font_med.render(f"SCORE: {self.score_handler.get_score():06d}", True, (255, 255, 255))
        self.screen.blit(score_surf, score_surf.get_rect(center=(cx, cy)))

        hint = font_small.render("ENTER para continuar", True, (200, 200, 200))
        self.screen.blit(hint, hint.get_rect(center=(cx, cy + 60)))

    def _toggle_tpose(self):
        if not self.tpose_mode:
            # 1ª pressão: entra no T-pose estático
            self.tpose_mode  = True
            self.tpose_phase = 0
            self._setup_tpose_enemies()
        elif self.tpose_phase == 0:
            # 2ª pressão: ativa animações de ataque
            self.tpose_phase = 1
        else:
            # 3ª pressão: sai do T-pose
            self.tpose_mode  = False
            self.tpose_phase = 0
            self.snakes.clear()
            self.corpses.clear()

    def _setup_tpose_enemies(self):
        self.snakes.clear()
        self.corpses.clear()

        cx       = self.screen_width  // 2
        baseline = self.screen_height // 2
        gap      = 140
        score    = self.score_handler.get_score()

        spawns = [
            ('snake',   cx - int(gap * 2.1)),
            ('Gorilla', cx - gap // 2),
            ('jaguar',  cx + gap // 2),
            ('Eagle',   cx + int(gap * 2.1)),
        ]
        for etype, x in spawns:
            try:
                params = self.difficulty_handler.get_enemy_params(etype, score=score)
                if etype == 'snake':
                    e = Snake(self, x, 0, params)
                elif etype == 'Gorilla':
                    e = Gorilla(self, x, 0, params)
                elif etype == 'jaguar':
                    e = Jaguar(self, x, 0, (0.0, 0.0), params)
                    e._entered_screen = True
                elif etype == 'Eagle':
                    # Para a águia, o target_y é a baseline — a zona aparece no nível certo
                    e = Eagle(self, float(x), float(baseline), params)
                    self.snakes.append(e)
                    continue  # pula o alinhamento por hitbox
                else:
                    continue

                # Alinha pelo bottom da hitbox
                r = e.get_rect()
                e.y = float(baseline - (r.y - int(e.y)) - r.height)
                self.snakes.append(e)
            except Exception as ex:
                print(f"[T-pose] spawn error {etype}: {ex}")

    def _tpose_attack_update(self, enemy) -> None:
        """Força animação de ataque no lugar (T-pose fase 1)."""
        if isinstance(enemy, Snake):
            if not enemy.is_attacking and not enemy.is_dying:
                enemy.facing_right              = (self.player.x > enemy.x)
                enemy.is_attacking              = True
                enemy.sprite_num                = 0
                enemy.sprite_counter            = 0
                enemy.damage_applied_this_attack = False
                enemy._attack_lock_x            = enemy.x
                enemy._attack_lock_y            = enemy.y
                enemy.cooldown_timer            = 0
            enemy.update(self.player)
        elif isinstance(enemy, Gorilla):
            if not enemy.is_attacking and not enemy.is_dying:
                enemy.facing_right              = (self.player.x > enemy.x)
                enemy.is_attacking              = True
                enemy.sprite_num                = 0
                enemy.sprite_counter            = 0
                enemy.damage_applied_this_attack = False
                enemy._attack_lock_x            = enemy.x
                enemy._attack_lock_y            = enemy.y
                enemy.cooldown_timer            = 0
            enemy.update(self.player)
        elif isinstance(enemy, Eagle):
            # Deixa a águia executar o mergulho normalmente
            enemy.update(self.player)
        # Jaguar: sem animação de ataque — mantém congelado

    _EAGLE_PATTERNS = ['SOLO', 'PARALLEL', 'V_FORMATION', 'DIAGONAL', 'COVERAGE']

    def _spawn_eagle_pattern(self) -> None:
        self.tpose_mode     = False
        self.tpose_phase    = 0
        self.eagle_demo_mode = True
        self.snakes.clear()
        self.corpses.clear()

        W, H   = self.screen_width, self.screen_height
        score  = self.score_handler.get_score()
        pattern = self._EAGLE_PATTERNS[self.k_pattern_index % len(self._EAGLE_PATTERNS)]
        self.k_pattern_index += 1
        self.k_pattern_label = pattern

        targets: list[tuple[float, float]] = {
            'SOLO':        [(W * 0.5,  H * 0.5)],
            'PARALLEL':    [(W * 0.25, H * 0.5),  (W * 0.5, H * 0.5), (W * 0.75, H * 0.5)],
            'V_FORMATION': [(W * 0.5,  H * 0.70), (W * 0.25, H * 0.3), (W * 0.75, H * 0.3)],
            'DIAGONAL':    [(W * 0.2,  H * 0.2),  (W * 0.4,  H * 0.4), (W * 0.6,  H * 0.6), (W * 0.8, H * 0.8)],
            'COVERAGE':    [(W / 3,    H / 3),    (2 * W / 3, H / 3),  (W / 3,   2 * H / 3), (2 * W / 3, 2 * H / 3)],
        }[pattern]

        base_params = self.difficulty_handler.get_enemy_params('Eagle', score=score)
        base_tele   = base_params['telegraph_duration']

        for i, (tx, ty) in enumerate(targets):
            params = dict(base_params)
            if pattern == 'DIAGONAL':
                # Sweep sequencial: cada águia mergulha 0.7s depois da anterior
                params['telegraph_duration'] = base_tele + i * 0.45
            self.snakes.append(Eagle(self, tx, ty, params))

    def _restart_game(self):
        player_params = self.difficulty_handler.get_player_params(elapsed_s=0, score=0)
        self.player.health = player_params['health']
        self.player.max_health = player_params['health']
        self.player.is_invulnerable = False
        self.player.invulnerability_timer = 0
        self.score_handler.reset()
        self.snakes.clear()
        self.corpses.clear()
        self.tpose_mode      = False
        self.tpose_phase     = 0
        self.eagle_demo_mode = False
        self.enemy_spawner = type(self.enemy_spawner)(self, self.difficulty_handler)
        self.start_time = pygame.time.get_ticks()
        self.game_state = 'playing'

    def _draw_mode_label(self, text: str, color: tuple) -> None:
        font = pygame.font.SysFont("consolas", 20, bold=True)
        surf = font.render(text, True, color)
        shadow = font.render(text, True, (0, 0, 0))
        cx = self.screen_width // 2
        y  = self.screen_height - 30
        self.screen.blit(shadow, shadow.get_rect(center=(cx + 1, y + 1)))
        self.screen.blit(surf,   surf.get_rect(center=(cx, y)))

    def draw_debug(self, current_time_ticks):
        total_elapsed_s = (current_time_ticks - self.start_time) / 1000.0
        wave_info = self.difficulty_handler.current_wave_info(total_elapsed_s)
        score = self.score_handler.get_score()
        tier_idx = self.difficulty_handler.get_tier_index(score)
        tier = self.difficulty_handler.get_tier(score)
        wave_text = f"WAVE: {wave_info['active']} ({wave_info['time_left']:.1f}s)"

        font = pygame.font.SysFont("consolas", 16)
        lines = [
            (f"Snakes: {len(self.snakes)} | HP: {self.player.health} | "
             f"Score: {score} | Time: {total_elapsed_s:.1f}s | {wave_text}"),
            (f"TIER {tier_idx + 1} (score>={tier[0]}) | "
             f"speed x{tier[1]:.2f} | hp x{tier[2]:.1f} | dmg x{tier[3]:.1f} | "
             f"cd x{tier[4]:.2f} | interval={tier[5]:.1f}s | "
             f"batch={tier[6]} | max={tier[7]}"),
        ]
        for i, line in enumerate(lines):
            surf = font.render(line, True, (255, 255, 0))
            self.screen.blit(surf, (10, 10 + i * 20))