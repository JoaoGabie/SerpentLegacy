from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict, Set, Literal

EntityType = Literal["player", "snake", "Gorilla", "Eagle", "jaguar"]

# ===========================================================================
# TABELA DE BALANCEAMENTO — edite aqui para ajustar a dificuldade
# ===========================================================================
#
#  score_min       : score mínimo para entrar neste tier
#  speed_mult      : multiplicador de velocidade dos inimigos  (1.0 = base)
#  health_mult     : multiplicador de vida dos inimigos        (1.0 = base)
#  damage_mult     : multiplicador de dano dos inimigos        (1.0 = base)
#  attack_cd_mult  : multiplicador do cooldown de ataque       (< 1 = mais agressivo)
#  spawn_interval  : segundos entre tentativas de spawn        (menor = mais rápido)
#  spawn_batch     : quantos inimigos por leva
#  spawn_max       : teto de inimigos simultâneos na tela
#
#  Nota: spawn_interval/batch/max são por tipo de inimigo —
#        cada tipo tem seu próprio budget base multiplicado por esses valores.
# ===========================================================================

DIFFICULTY_TIERS = [
    # score  speed   hp    dmg  atk_cd  interval  batch  max
    (   0,   1.00,  1.0,  1.0,  1.00,    3.5,     1,     3),  # Tier 1 — início   (lento)
    (  50,   1.00,  1.0,  1.0,  0.95,    3.0,     1,     5),  # Tier 2 — 10 kills
    ( 150,   1.10,  1.0,  1.0,  0.90,    2.5,     2,     7),  # Tier 3 — 30 kills (1º speed boost)
    ( 300,   1.20,  1.5,  1.0,  0.85,    2.0,     2,    10),  # Tier 4 — 60 kills
    ( 500,   1.30,  1.5,  1.0,  0.80,    1.6,     3,    13),  # Tier 5 — 100 kills
    ( 750,   1.40,  2.0,  2.0,  0.75,    1.2,     3,    16),  # Tier 6 — 150 kills
    (1000,   1.50,  2.0,  2.0,  0.70,    0.9,     4,    20),  # Tier 7 — 200 kills
]

# ===========================================================================
# Dataclasses de parâmetros (não edite — são estruturas internas)
# ===========================================================================

@dataclass
class CommonParams:
    speed: float
    health: int

@dataclass
class PlayerParams(CommonParams):
    dash_speed: float = 0.0
    base_damage: int = 1
    invulnerability_frames: int = 60
    attack_delay: float = 6.5
    attack_damage_frame: int = 4
    pickup_radius: float = 32.0

@dataclass
class EnemyParams(CommonParams):
    damage: int = 1
    attack_cooldown: int = 30
    attack_animation_speed: int = 3
    when_apply_damage_in_frames: Set[int] = None
    attack_range: float = 24.0
    follow_stop_distance: float = 0.0
    walking_animation_speed: int = 8
    touch_damage_only: bool = False
    curve_strength: float = 0.0   # jaguar: quanto curva em direção ao player por frame

@dataclass
class SpawnBudget:
    interval: float
    batch: int
    max_alive: int

# ===========================================================================
# DifficultyHandler
# ===========================================================================

class DifficultyHandler:

    def __init__(self, *, tile_size: int, fps: int = 60):
        self.tile_size = tile_size
        self.fps = fps
        T = tile_size

        # --- Player ---
        self._player = PlayerParams(
            speed=4,
            health=6,
            dash_speed=4.0,
            base_damage=1,
            invulnerability_frames=60,
            attack_delay=6.5,
            attack_damage_frame=4,
            pickup_radius=T * 0.6,
        )

        # --- Inimigos base (stats sem scaling) ---
        self._enemies: Dict[str, EnemyParams] = {
            "snake": EnemyParams(
                speed=1.5,
                health=1,
                damage=1,
                attack_cooldown=45,
                attack_animation_speed=3,
                when_apply_damage_in_frames={6, 8},
                attack_range=T * 0.45,
                follow_stop_distance=10,
                walking_animation_speed=8,
                touch_damage_only=False,
            ),
            "Gorilla": EnemyParams(
                speed=1.0,                          # lento
                health=4,
                damage=2,                           # base; sobe p/ 3 no tier 6+
                attack_cooldown=60,                 # 1s entre ataques @60fps
                attack_animation_speed=1,           # 1 tick por frame (50 frames total)
                when_apply_damage_in_frames={28,29,30},  # janela de dano (frames 28-30/50)
                attack_range=T * 1.1,               # alcance grande
                follow_stop_distance=20,
                walking_animation_speed=14,         # animação lenta
                touch_damage_only=False,
            ),
            "Eagle": EnemyParams(
                speed=3.2,
                health=2,
                damage=1,
                attack_cooldown=35,
                attack_animation_speed=2,
                when_apply_damage_in_frames={4, 5},
                attack_range=T * 0.75,
                follow_stop_distance=0,
                walking_animation_speed=6,
                touch_damage_only=True,
            ),
            "jaguar": EnemyParams(
                speed=5.0,                          # rápida
                health=2,
                damage=1,                           # base; sobe p/ 2 no tier 5+
                attack_cooldown=0,
                attack_animation_speed=1,
                when_apply_damage_in_frames=set(),
                attack_range=0,
                follow_stop_distance=0,
                walking_animation_speed=1,
                touch_damage_only=True,
                curve_strength=0.0,                 # sem curva no início
            ),
        }

        # Progressão de spawn por tipo — lista de (score_min, interval, batch, max_alive).
        # O sistema usa a última entrada cuja score_min <= score atual.
        # Tipos ausentes do dict ou sem entrada válida não spawnam.
        self._spawn_base: Dict[str, list] = {
            # score   interval  batch  max
            "snake": [
                (  0,   3.5,    1,    3),
                ( 50,   3.0,    1,    5),
                (150,   2.5,    2,    7),
                (300,   2.0,    2,   10),
                (500,   1.6,    3,   13),
                (750,   1.2,    3,   16),
                (1000,  0.9,    4,   20),
            ],
            "Gorilla": [
                # unlocks no Tier 4 (300 pts = ~60 kills)
                (300,   9.0,    1,    1),
                (500,   7.5,    1,    2),
                (750,   6.0,    1,    3),
                (1000,  5.0,    1,    3),
            ],
            "jaguar": [
                # score = kills * 5  →  kills necessários
                ( 50,   18.0,    1,    1),   # 10 kills  — aparece raramente
                (150,   14.0,    1,    1),   # 30 kills
                (300,   11.0,    1,    2),   # 60 kills  — segundo pode aparecer
                (500,    8.0,    1,    2),   # 100 kills
                (750,    6.0,    1,    3),   # 150 kills
                (1000,   4.5,    1,    3),   # 200 kills
            ],
            "Eagle": [
                # desbloqueada no mid-level (~60 kills)
                (300,   18.0,    1,    1),
                (500,   13.0,    1,    2),
                (750,    9.0,    1,    3),
                (1000,   6.0,    2,    4),
            ],
        }

        # Waves (boost temporário de spawn)
        self.wave_period_s   = 40
        self.wave_duration_s = 10
        self.wave_spawn_boost = 1.6   # multiplicador de batch durante a wave

    # -----------------------------------------------------------------------
    # Tier lookup
    # -----------------------------------------------------------------------

    def get_tier_index(self, score: int) -> int:
        """Retorna o índice do tier atual (0-based)."""
        idx = 0
        for i, row in enumerate(DIFFICULTY_TIERS):
            if score >= row[0]:
                idx = i
        return idx

    def get_tier(self, score: int) -> tuple:
        return DIFFICULTY_TIERS[self.get_tier_index(score)]

    # -----------------------------------------------------------------------
    # API pública
    # -----------------------------------------------------------------------

    def get_player_params(self, *, elapsed_s: float = 0, score: int = 0) -> dict:
        return asdict(self._player)

    def get_enemy_params(self, enemy_type: EntityType, *, elapsed_s: float = 0, score: int = 0) -> dict:
        base = self._enemies.get(enemy_type)
        if base is None:
            raise KeyError(f"Unknown enemy type: {enemy_type}")

        tier_idx = self.get_tier_index(score)
        _, speed_m, hp_m, dmg_m, cd_m, _, _, _ = self.get_tier(score)

        speed  = min(base.speed * 1.5, base.speed * speed_m)
        health = max(1, int(round(base.health * hp_m)))

        # Gorila tem dano próprio (2 base → 3 no tier 6+), sem escalar pelo dmg_m geral
        telegraph_duration = 0.0   # só Eagle usa
        if enemy_type == "Gorilla":
            damage    = 3 if tier_idx >= 5 else 2
            attack_cd = max(40, int(base.attack_cooldown * cd_m))  # mínimo ~0.67s
            atk_anim  = base.attack_animation_speed
            curve     = 0.0
        elif enemy_type == "jaguar":
            damage    = 2 if tier_idx >= 4 else 1
            attack_cd = 0
            atk_anim  = 1
            curve_table = {4: 0.012, 5: 0.022, 6: 0.032}
            curve = curve_table.get(tier_idx, 0.0)
        elif enemy_type == "Eagle":
            damage    = max(1, int(round(base.damage * dmg_m)))
            attack_cd = 0
            atk_anim  = 1
            curve     = 0.0
            # Quanto mais alto o tier, menor o tempo de aviso
            telegraph_table = {3: 2.2, 4: 1.7, 5: 1.2, 6: 0.8}
            telegraph_duration = telegraph_table.get(tier_idx, 2.2)
        else:
            damage    = max(1, int(round(base.damage * dmg_m)))
            attack_cd = max(15, int(base.attack_cooldown * cd_m))
            atk_anim  = max(2, int(base.attack_animation_speed * cd_m))
            curve     = 0.0

        anim_speed = max(2, int(base.walking_animation_speed * cd_m))

        return {
            "type": enemy_type,
            "speed": speed,
            "health": health,
            "damage": damage,
            "attack_cooldown": attack_cd,
            "attack_animation_speed": atk_anim,
            "when_apply_damage_in_frames": set(base.when_apply_damage_in_frames or set()),
            "attack_range": base.attack_range,
            "follow_stop_distance": base.follow_stop_distance,
            "walking_animation_speed": anim_speed,
            "touch_damage_only": base.touch_damage_only,
            "curve_strength": curve,
            "telegraph_duration": telegraph_duration,
        }

    def get_spawn_budget(self, *, elapsed_s: float, score: int) -> Dict[str, dict]:
        """Retorna budget por tipo, usando a progressão específica de cada inimigo."""
        wave_boost = self.wave_spawn_boost if self.is_wave_active(elapsed_s) else 1.0
        out: Dict[str, dict] = {}
        for etype, progression in self._spawn_base.items():
            config = None
            for (min_score, interval, batch, max_alive) in progression:
                if score >= min_score:
                    config = (interval, batch, max_alive)
            if config is None:
                continue  # tipo ainda não desbloqueado
            interval, batch, max_alive = config
            out[etype] = {
                "interval": interval,
                "batch": min(8, int(round(batch * wave_boost))),
                "max_alive": max_alive,
            }
        return out

    # -----------------------------------------------------------------------
    # Waves
    # -----------------------------------------------------------------------

    def is_wave_active(self, elapsed_s: float) -> bool:
        if self.wave_duration_s <= 0:
            return False
        return (elapsed_s % self.wave_period_s) < self.wave_duration_s

    def current_wave_info(self, elapsed_s: float) -> dict:
        active = self.is_wave_active(elapsed_s)
        time_left = max(0.0, self.wave_duration_s - (elapsed_s % self.wave_period_s)) if active else 0.0
        return {"active": active, "time_left": time_left}
