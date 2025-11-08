# entity/enemy.py
from __future__ import annotations
import math
import pygame
from .entity import Entity


class Enemy(Entity):
    """
    Enemy.java (base de inimigos):
    - tem lógica padrão de perseguição (seek) até o player
    - draw básico (placeholder)
    - Snake vai herdar desta classe
    """

    def __init__(self, x: int, y: int, speed: int, damage: int, health: int, size=(28, 28)) -> None:
        super().__init__(x, y, speed, damage, health, size=size)
        # cor padrão: vermelha
        self.image.fill((220, 40, 40))

    def seek_player_step(self, player: "Player") -> None:
        px, py = player.get_pos()
        dx = px - self.x
        dy = py - self.y
        dist = math.hypot(dx, dy) or 1.0
        self.x += (dx / dist) * self.speed
        self.y += (dy / dist) * self.speed

    def update(self, player: "Player") -> None:
        if not self.is_alive():
            return
        self.seek_player_step(player)

    def draw(self, screen: pygame.Surface, *args, **kwargs) -> None:
        screen.blit(self.image, self.get_rect())
