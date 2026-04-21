# key_handler.py
import pygame


class KeyHandler:
    """
    Versão Python (pygame) da sua KeyHandler.java.
    Mantém flags booleanas para teclas pressionadas,
    idêntico ao comportamento do KeyListener no Java.
    """
    def __init__(self):
        self.up_pressed = False
        self.down_pressed = False
        self.left_pressed = False
        self.right_pressed = False
        self.button_attack_pressed = False
        self.pause_button = False
        self.debug_button = False

    def handle_event(self, event: pygame.event.Event):
        """Recebe eventos do pygame e atualiza os estados."""
        if event.type == pygame.KEYDOWN:
            code = event.key
            if code in (pygame.K_UP, pygame.K_w):
                self.up_pressed = True
            elif code in (pygame.K_DOWN, pygame.K_s):
                self.down_pressed = True
            elif code in (pygame.K_LEFT, pygame.K_a):
                self.left_pressed = True
            elif code in (pygame.K_RIGHT, pygame.K_d):
                self.right_pressed = True
            elif code in (pygame.K_SPACE, pygame.K_z):
                self.button_attack_pressed = True
            elif code == pygame.K_RETURN:
                self.pause_button = True
            elif code == pygame.K_f:
                self.debug_button = not self.debug_button

        elif event.type == pygame.KEYUP:
            code = event.key
            if code in (pygame.K_UP, pygame.K_w):
                self.up_pressed = False
            elif code in (pygame.K_DOWN, pygame.K_s):
                self.down_pressed = False
            elif code in (pygame.K_LEFT, pygame.K_a):
                self.left_pressed = False
            elif code in (pygame.K_RIGHT, pygame.K_d):
                self.right_pressed = False
            elif code in (pygame.K_SPACE, pygame.K_z):
                self.button_attack_pressed = False
            elif code == pygame.K_RETURN:
                self.pause_button = False
            elif code == pygame.K_f:
                pass  # toggle já feito no KEYDOWN

    def __repr__(self):
        """Para debug opcional (F12 no Java)."""
        return (
            f"UP:{self.up_pressed} DOWN:{self.down_pressed} "
            f"LEFT:{self.left_pressed} RIGHT:{self.right_pressed} "
            f"ATK:{self.button_attack_pressed} "
            f"PAUSE:{self.pause_button} DEBUG:{self.debug_button}"
        )
