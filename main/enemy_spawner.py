# enemy_spawner.py
import pygame
import random
from entity.snake import Snake  # Importa a classe Snake


class EnemySpawner:
    """
    Usa o DifficultyHandler para decidir quando e onde spawnar inimigos.
    Retorna uma lista de novos inimigos para o GamePanel adicionar.
    """

    def __init__(self, gp, diff_handler):
        self.gp = gp
        self.diff_handler = diff_handler
        self.random = random.Random()

        # Inicializa timers para todos os tipos de inimigos do DifficultyHandler
        self.spawn_timers = {etype: 0.0 for etype in self.diff_handler._spawn_base}

        # Limites de spawn (copiados do GamePanel)
        self.limit_width = 646
        self.limit_height = 466

    def update(self, dt: float, total_elapsed_s: float, score: int, current_enemies: list) -> list:
        """
        Verifica os timers e o orçamento de spawn.
        Retorna uma lista de [novos inimigos] para spawnar.
        """
        new_enemies_list = []
        budget = self.diff_handler.get_spawn_budget(elapsed_s=total_elapsed_s, score=score)
        for enemy_type, params in budget.items():
            # 1. Atualiza o timer
            self.spawn_timers[enemy_type] -= dt

            if self.spawn_timers[enemy_type] <= 0:
                # 2. Reseta o timer
                self.spawn_timers[enemy_type] = params['interval']

                # 3. Verifica o limite de inimigos vivos
                current_count = len([e for e in current_enemies if e.type == enemy_type])

                if current_count < params['max_alive']:
                    # 4. Calcula quantos spawnar
                    to_spawn = min(params['batch'], params['max_alive'] - current_count)

                    for _ in range(to_spawn):
                        new_enemy = self.spawn_enemy(enemy_type, total_elapsed_s, score)
                        if new_enemy:
                            new_enemies_list.append(new_enemy)

        return new_enemies_list

    def spawn_enemy(self, enemy_type: str, total_elapsed_s: float, score: int):
        """Cria uma nova instância de um inimigo com os parâmetros corretos."""

        # ALTERAÇÃO: Passar elapsed_s e score como argumentos nomeados
        enemy_params = self.diff_handler.get_enemy_params(enemy_type, elapsed_s=total_elapsed_s, score=score)

        # Pega a posição de spawn
        x, y = self._get_spawn_coords()

        if enemy_type == 'snake':
            # Cria a cobra passando os parâmetros
            return Snake(self.gp, x, y, enemy_params)

        return None

    def _get_spawn_coords(self) -> tuple[int, int]:
        """Lógica de coordenadas de spawn fora da tela."""
        region = self.random.randint(0, 3)
        x, y = 0, 0
        w, h = self.gp.screen_width, self.gp.screen_height
        lw, lh = self.limit_width, self.limit_height

        if region == 0:
            x, y = self.random.randint(0, w), self.random.randint(0, h - lh)
        elif region == 1:
            x, y = self.random.randint(0, w), lh + self.random.randint(0, h - lh)
        elif region == 2:
            x, y = self.random.randint(0, w - lw), self.random.randint(0, h)
        else:
            x, y = lw + self.random.randint(0, w - lw), self.random.randint(0, h)

        return x, y