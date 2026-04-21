# enemy_spawner.py
import random
from entity.snake import Snake
from entity.gorilla import Gorilla
from entity.jaguar import Jaguar
from entity.eagle import Eagle


class EnemySpawner:

    def __init__(self, gp, diff_handler):
        self.gp = gp
        self.diff_handler = diff_handler
        self.random = random.Random()

        # Tipos implementados — adicione aqui ao criar novas classes
        self.active_types = {"snake", "Gorilla", "jaguar", "Eagle"}
        self.spawn_timers = {etype: 0.0 for etype in self.active_types}

        self.limit_width  = 646
        self.limit_height = 466

    def update(self, dt: float, total_elapsed_s: float, score: int, current_enemies: list) -> list:
        new_enemies_list = []
        budget = self.diff_handler.get_spawn_budget(elapsed_s=total_elapsed_s, score=score)

        for enemy_type, params in budget.items():
            if enemy_type not in self.active_types:
                continue

            self.spawn_timers.setdefault(enemy_type, 0.0)
            self.spawn_timers[enemy_type] -= dt

            if self.spawn_timers[enemy_type] <= 0:
                self.spawn_timers[enemy_type] = params['interval']

                current_count = sum(1 for e in current_enemies if e.type == enemy_type)

                if current_count < params['max_alive']:
                    to_spawn = min(params['batch'], params['max_alive'] - current_count)
                    for _ in range(to_spawn):
                        enemy = self.spawn_enemy(enemy_type, total_elapsed_s, score)
                        if enemy:
                            new_enemies_list.append(enemy)

        return new_enemies_list

    def spawn_enemy(self, enemy_type: str, total_elapsed_s: float, score: int):
        params = self.diff_handler.get_enemy_params(enemy_type, elapsed_s=total_elapsed_s, score=score)

        if enemy_type == 'snake':
            x, y = self._get_spawn_coords()
            return Snake(self.gp, x, y, params)

        if enemy_type == 'Gorilla':
            x, y = self._get_spawn_coords()
            return Gorilla(self.gp, x, y, params)

        if enemy_type == 'jaguar':
            x, y, direction = self._get_jaguar_spawn()
            return Jaguar(self.gp, x, y, direction, params)

        if enemy_type == 'Eagle':
            tx, ty = self._get_eagle_target()
            return Eagle(self.gp, tx, ty, params)

        return None

    # ------------------------------------------------------------------
    # Spawn padrão — nas bordas do mapa (cobra/gorila)
    # ------------------------------------------------------------------
    def _get_spawn_coords(self) -> tuple[int, int]:
        region = self.random.randint(0, 3)
        w, h   = self.gp.screen_width, self.gp.screen_height
        lw, lh = self.limit_width, self.limit_height

        if region == 0:
            return self.random.randint(0, w), self.random.randint(0, h - lh)
        elif region == 1:
            return self.random.randint(0, w), lh + self.random.randint(0, h - lh)
        elif region == 2:
            return self.random.randint(0, w - lw), self.random.randint(0, h)
        else:
            return lw + self.random.randint(0, w - lw), self.random.randint(0, h)

    # ------------------------------------------------------------------
    # Spawn da águia — escolhe um ponto alvo dentro da tela
    # ------------------------------------------------------------------
    def _get_eagle_target(self) -> tuple[float, float]:
        w, h   = self.gp.screen_width, self.gp.screen_height
        margin = 90
        tx = float(self.random.randint(margin, w - margin))
        ty = float(self.random.randint(margin, h - margin))
        return tx, ty

    # ------------------------------------------------------------------
    # Spawn da jaguar — entra pela borda, com direção oposta
    # ------------------------------------------------------------------
    def _get_jaguar_spawn(self) -> tuple[float, float, tuple[float, float]]:
        w, h   = self.gp.screen_width, self.gp.screen_height
        margin = 60  # pixels fora da tela

        edge = self.random.randint(0, 3)
        if edge == 0:   # borda esquerda → vai para direita
            return -margin, float(self.random.randint(0, h)), (1.0, 0.0)
        elif edge == 1: # borda direita  → vai para esquerda
            return float(w + margin), float(self.random.randint(0, h)), (-1.0, 0.0)
        elif edge == 2: # borda de cima  → vai para baixo
            return float(self.random.randint(0, w)), -margin, (0.0, 1.0)
        else:           # borda de baixo → vai para cima
            return float(self.random.randint(0, w)), float(h + margin), (0.0, -1.0)
