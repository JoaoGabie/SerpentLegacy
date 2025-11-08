# main.py
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/..")
def main():
    # garante que "res/" seja encontrado mesmo abrindo de outra pasta
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    #try:
    from main.game_panel import GamePanel
    game = GamePanel()
    game.start_game_loop()
    #except Exception as e:
    #print(f"[ERRO] Falha ao iniciar o jogo: {type(e).__name__} – {e}", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
