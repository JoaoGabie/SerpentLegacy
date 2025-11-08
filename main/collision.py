from entity.player import Player
from entity.snake import Snake


class CollisionChecker:
    def __init__(self, gp):
        self.gp = gp  # GamePanel (referência principal)

    # ---------------------------------------------------------
    # Verifica se entidade (player ou cobra) colide com bordas
    # ---------------------------------------------------------
    def check_screen_limits(self, entity):
        if entity.x < 0:
            entity.x = 0
        if entity.y < 0:
            entity.y = 0

        if entity.x + entity.w > self.gp.screen_width:
            entity.x = self.gp.screen_width - entity.w

        if entity.y + entity.h > self.gp.screen_height:
            entity.y = self.gp.screen_height - entity.h

    # ---------------------------------------------------------
    # Colisão player × cobra
    # ---------------------------------------------------------
    def check_collision(self, player, snake):
        import pygame
        player_rect = player.get_rect()
        snake_rect = snake.get_rect()

        if player_rect.colliderect(snake_rect):
            self.resolve_collision(player, snake)
            return True
        return False

    def resolve_collision(self, player, snake):
        player_rect = player.get_rect()
        snake_rect = snake.get_rect()

        overlap_x = min(player_rect.right, snake_rect.right) - max(player_rect.left, snake_rect.left)
        overlap_y = min(player_rect.bottom, snake_rect.bottom) - max(player_rect.top, snake_rect.top)

        if overlap_x < overlap_y:
            if player.x < snake.x:
                snake.x += overlap_x
            else:
                snake.x -= overlap_x
        else:
            if player.y < snake.y:
                snake.y += overlap_y
            else:
                snake.y -= overlap_y

    # ---------------------------------------------------------
    # Atualiza hitbox conforme posição
    # ---------------------------------------------------------
    def update_solid_area(self, entity):
        # no pygame, o rect é atualizado por get_rect(),
        # então aqui é redundante, mas mantido por compatibilidade
        pass

    # ---------------------------------------------------------
    # Colisão entre todas as cobras
    # ---------------------------------------------------------
    def check_all_snakes_collision(self, snakes):
        for i in range(len(snakes)):
            snake1 = snakes[i]
            for j in range(i + 1, len(snakes)):
                snake2 = snakes[j]
                if self.check_collision_between_snakes(snake1, snake2):
                    self.resolve_snake_collision(snake1, snake2)

    def check_collision_between_snakes(self, snake1, snake2):
        return snake1.get_rect().colliderect(snake2.get_rect())

    def resolve_snake_collision(self, snake1, snake2):
        r1 = snake1.get_rect()
        r2 = snake2.get_rect()

        overlap_x = min(r1.right, r2.right) - max(r1.left, r2.left)
        overlap_y = min(r1.bottom, r2.bottom) - max(r1.top, r2.top)

        if overlap_x < overlap_y:
            if snake1.x < snake2.x:
                snake1.x -= overlap_x / 2
                snake2.x += overlap_x / 2
            else:
                snake1.x += overlap_x / 2
                snake2.x -= overlap_x / 2
        else:
            if snake1.y < snake2.y:
                snake1.y -= overlap_y / 2
                snake2.y += overlap_y / 2
            else:
                snake1.y += overlap_y / 2
                snake2.y -= overlap_y / 2

    # ---------------------------------------------------------
    # Verifica ataques (player × cobras)
    # ---------------------------------------------------------
    def check_attack_collision(self, player: Player, snakes: list[Snake]):
        for snake in snakes[:]:  # cópia da lista (para remoção segura)
            atk_rect = player.get_attack_rect()
            if not atk_rect:
                continue

            if atk_rect.colliderect(snake.get_rect()):
                print(f"Colisão detectada com: {snake.__class__.__name__}")
                snake.health -= player.damage

                if snake.health <= 0:
                    snakes.remove(snake)
