import os
import sys
from main.game_panel import GamePanel

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    game = GamePanel()
    game.start_game_loop()

if __name__ == "__main__":
    main()
k