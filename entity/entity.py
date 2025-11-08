# entity/entity.py
from __future__ import annotations
import pygame
from typing import ClassVar, List, Tuple


class Entity:
    """
    Versão Python da sua Entity.java:
    - mantém x,y,speed,damage,health
    - mantém lista estática de cobras (como Entity.getListOfSnakes() no Java)
    - fornece get_rect() para colisões no pygame
    """
    _snakes: ClassVar[List["Snake"]] = []

    def __init__(self, x: int, y: int, speed: int, damage: int, health: int, size: Tuple[int, int] = (32, 32)) -> None:
        self.x = float(x)
        self.y = float(y)
        self.speed = float(speed)
        self.damage = int(damage)
        self.health = int(health)
        self.w, self.h = size
        # sprite básico (placeholder); depois substituímos por imagem real
        self.image = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self.image.fill((255, 255, 255))  # branco por padrão

    # ---- lista estática de cobras (equivalente a métodos estáticos Java) ----
    @classmethod
    def get_list_of_snakes(cls) -> List["Snake"]:
        return cls._snakes

    @classmethod
    def set_list_of_snakes(cls, lst: List["Snake"]) -> None:
        cls._snakes = lst

    # -------------------------------------------------------------------------
    def is_alive(self) -> bool:
        return self.health > 0

    def take_damage(self, amount: int) -> None:
        self.health -= int(amount)

    def get_pos(self) -> Tuple[float, float]:
        return self.x, self.y

    def set_pos(self, x: float, y: float) -> None:
        self.x, self.y = x, y

    def get_rect(self) -> pygame.Rect:
        rect_x = int(self.x) + self.solid_area.x
        rect_y = int(self.y) + self.solid_area.y

        return pygame.Rect(rect_x, rect_y, self.solid_area.width, self.solid_area.height)

    # Interfaces “virtuais” (como no Java)
    def update(self, *args, **kwargs) -> None:
        pass

    def draw(self, screen: pygame.Surface, *args, **kwargs) -> None:
        screen.blit(self.image, self.get_rect())
