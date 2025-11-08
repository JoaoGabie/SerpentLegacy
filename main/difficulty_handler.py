# difficulty_handler.py
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict, Set, Literal

EntityType = Literal["player", "snake", "gorilla", "eagle", "jaguar"]

# ---------------------------
# Dataclasses de parâmetros
# ---------------------------

@dataclass
class CommonParams:
    speed: float
    health: int

@dataclass
class PlayerParams(CommonParams):
    # movimentação
    dash_speed: float = 0.0
    # dano/iframes
    base_damage: int = 1
    invulnerability_frames: int = 45  # ~0.75s @60fps
    # combate
    attack_delay: float = 6.5 # <-- ADICIONADO AQUI
    attack_damage_frame: int = 4 # Frame que ativa a hitbox
    # UI / QoL
    pickup_radius: float = 32.0
@dataclass
class EnemyParams(CommonParams):
    damage: int = 1
    # ataque
    attack_cooldown: int = 30
    attack_animation_speed: int = 3
    when_apply_damage_in_frames: Set[int] = None  # {6, 8}
    attack_range: float = 24.0
    follow_stop_distance: float = 0.0
    # animação de movimento
    walking_animation_speed: int = 8
    # caps específicos (opcionais)
    touch_damage_only: bool = False  # p/ inimigo que só “encosta”

# Orçamento de spawn por tipo
@dataclass
class SpawnBudget:
    interval: float      # segundos entre tentativas
    batch: int           # quantos por leva
    max_alive: int       # teto simultâneo

# ---------------------------
# Handler de Dificuldade
# ---------------------------

class DifficultyHandler:
    """
    Mantém T-O-D-O-S os parâmetros de entidades e a curva de dificuldade.
    Não importe GamePanel aqui. Passe dependências via __init__.
    """

    def __init__(self, *, tile_size: int, fps: int = 60):
        self.tile_size = tile_size
        self.fps = fps

        T = tile_size

        # ====== BASELINE: Player ======
        self._player = PlayerParams(
            speed=4,
            health=6,
            dash_speed=4.0,
            base_damage=1,
            invulnerability_frames=0.5,  # 0.75s
            attack_delay=6.5,  # <-- ADICIONADO AQUI
            attack_damage_frame=4,  # <-- ADICIONADO AQUI
            pickup_radius=T * 0.6,
        )

        # ====== BASELINE: Snake ======
        self._snake = EnemyParams(
            speed=2,
            health=1,
            damage=1,
            attack_cooldown=45,                # 0.5s
            attack_animation_speed=3,
            when_apply_damage_in_frames={6,8}, # 0-based nos 10 frames
            attack_range=T * 0.45,
            follow_stop_distance=10,
            walking_animation_speed=8,
            touch_damage_only=False,
        )

        # ====== BASELINE: Gorilla (exemplo: mais lento, bate forte) ======
        self._gorilla = EnemyParams(
            speed=2,
            health=3,
            damage=1,
            attack_cooldown=30,  # 0.5s
            attack_animation_speed=3,
            when_apply_damage_in_frames={6, 8},  # 0-based nos 10 frames
            attack_range=T * 0.45,
            follow_stop_distance=0,
            walking_animation_speed=8,
            touch_damage_only=False,
        )

        # ====== BASELINE: Eagle (exemplo: rápido, dive) ======
        self._eagle = EnemyParams(
            speed=3.2,
            health=2,
            damage=1,
            attack_cooldown=35,
            attack_animation_speed=2,
            when_apply_damage_in_frames={4,5},
            attack_range=T * 0.75,
            follow_stop_distance=0,
            walking_animation_speed=6,
            touch_damage_only=True,  # pode ser “toque” no dive
        )

        # ====== BASELINE: Jaguar (rápido e agressivo) ======
        self._jaguar = EnemyParams(
            speed=3.0,
            health=5,
            damage=2,
            attack_cooldown=28,
            attack_animation_speed=2,
            when_apply_damage_in_frames={5,6},
            attack_range=T * 0.6,
            follow_stop_distance=0,
            walking_animation_speed=6,
        )

        # ====== SPAWN baseline por tipo ======
        self._spawn_base: Dict[str, SpawnBudget] = {
            "snake":   SpawnBudget(interval=3.0, batch=1, max_alive=6),
            "gorilla": SpawnBudget(interval=7.0, batch=1, max_alive=3),
            "eagle":   SpawnBudget(interval=4.0, batch=2, max_alive=8),
            "jaguar":  SpawnBudget(interval=5.0, batch=1, max_alive=5),
        }

        # ====== Parâmetros de escalonamento (tempo/score) ======
        self.time_scale_per_min = 0.10   # +10% a cada minuto
        self.score_scale_per_500 = 0.08  # +8% a cada 500 pts

        # ====== Waves ======
        self.wave_period_s   = 40
        self.wave_duration_s = 10
        self.wave_spawn_boost = 1.8

    # ---------------------------
    # API de leitura ("export")
    # ---------------------------

    def get_player_params(self, *, elapsed_s: float = 0, score: int = 0) -> dict:
        """
        Retorna dict para o Player; pode aplicar scaling leve (ex.: vida não escalar).
        """
        p = self._player
        # exemplo: não escalar health do player; pode escalar pickup_radius levemente
        scale = self._scale_factor(elapsed_s, score, clamp=1.2)  # clamp suave
        out = asdict(p)
        out["pickup_radius"] = p.pickup_radius * (1.0 + 0.05 * (scale - 1.0))
        return out

    def get_enemy_params(self, enemy_type: EntityType, *, elapsed_s: float = 0, score: int = 0) -> dict:
        """
        Retorna dict para uma entidade inimiga já com scaling aplicado.
        """
        base = self._get_base_enemy(enemy_type)
        scale = self._scale_factor(elapsed_s, score, clamp=2.0)

        # Exemplo de política de scaling:
        speed  = min(base.speed  * min(1.5, scale), base.speed + 1.2)
        health = int(round(base.health * min(2.0, scale)))
        damage = int(round(base.damage * min(2.0, scale)))

        attack_cd = max(18, int(base.attack_cooldown / min(1.3, scale)))  # ataca um pouco mais rápido
        walk_spd  = max(5, int(base.walking_animation_speed / min(1.2, scale)))
        atk_anim  = max(2, int(base.attack_animation_speed  / min(1.2, scale)))

        return {
            "speed": speed,
            "health": health,
            "damage": damage,
            "attack_cooldown": attack_cd,
            "attack_animation_speed": atk_anim,
            "when_apply_damage_in_frames": set(base.when_apply_damage_in_frames or set()),
            "attack_range": base.attack_range,
            "follow_stop_distance": base.follow_stop_distance,
            "walking_animation_speed": walk_spd,
            "touch_damage_only": base.touch_damage_only,
        }

    def get_spawn_budget(self, *, elapsed_s: float, score: int) -> Dict[str, dict]:
        """
        Orçamento de spawn (interval/batch/max_alive) por tipo + waves.
        """
        scale = self._scale_factor(elapsed_s, score, clamp=2.0)
        wave_boost = self.wave_spawn_boost if self.is_wave_active(elapsed_s) else 1.0

        out: Dict[str, dict] = {}
        for etype, base in self._spawn_base.items():
            interval = max(0.8, base.interval / min(2.0, scale) / wave_boost)
            batch    = min(6, int(round(base.batch * min(2.2, scale) * wave_boost)))
            max_alive = min(30, int(round(base.max_alive * min(2.0, scale))))
            out[etype] = {"interval": interval, "batch": batch, "max_alive": max_alive}
        return out

    # ---------------------------
    # Waves & scaling helpers
    # ---------------------------

    def is_wave_active(self, elapsed_s: float) -> bool:
        if self.wave_duration_s <= 0:
            return False
        phase = elapsed_s % self.wave_period_s
        return phase < self.wave_duration_s

    def current_wave_info(self, elapsed_s: float) -> dict:
        return {
            "active": self.is_wave_active(elapsed_s),
            "time_left": max(0.0, self.wave_duration_s - (elapsed_s % self.wave_period_s)) if self.is_wave_active(elapsed_s) else 0.0,
        }

    def _scale_factor(self, elapsed_s: float, score: int, *, clamp: float = 2.0) -> float:
        tmin = max(0.0, elapsed_s) / 60.0
        time_mult  = 1.0 + self.time_scale_per_min * tmin
        score_mult = 1.0 + self.score_scale_per_500 * (score // 500)
        return min(clamp, max(1.0, time_mult * score_mult))

    def _get_base_enemy(self, enemy_type: EntityType) -> EnemyParams:
        if enemy_type == "snake":   return self._snake
        if enemy_type == "gorilla": return self._gorilla
        if enemy_type == "eagle":   return self._eagle
        if enemy_type == "jaguar":  return self._jaguar
        raise KeyError(f"Unknown enemy type: {enemy_type}")
