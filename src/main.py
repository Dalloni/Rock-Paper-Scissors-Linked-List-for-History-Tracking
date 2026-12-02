"""
Computer Sciences I - Course Project 2026-III
Team 2 - Game: Rock Paper Scissors
Students: Rodriguez Duarte Irene Santiago, Lozano Nieto David Alejandro,
          Pardo Delgado Luis Manuel

main.py -- Entry point: wires the stored player profile, the game and the UI.

    python main.py                      # from the repository root
    python main.py --player Ana         # the AI keeps a separate profile per name
    python main.py --no-save            # do not read/write data/profiles.json
"""

import argparse
import os
import sys

from game import AIPlayer
from opponent_2 import ProfileStore

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SRC_DIR)
for module_dir in (SRC_DIR, PROJECT_ROOT):
    if module_dir not in sys.path:
        sys.path.insert(0, module_dir)

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "data", "profiles.json")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Piedra, Papel o Tijera contra una IA que aprende")
    parser.add_argument("--player", default="Jugador", help="nombre del jugador (perfil de aprendizaje)")
    parser.add_argument("--no-save", action="store_true", help="no guardar el aprendizaje en disco")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        import pygame  # noqa: F401
    except ImportError:
        print("Falta Pygame. Instálalo con: python -m pip install -r requirements.txt")
        return 1
    from frontend.ui import PygameInterface

    store = ProfileStore(None if args.no_save else DATA_FILE)
    model = store.get(args.player)                    # history + engine of THIS player
    ai = AIPlayer(engine=model.engine, history=model.history)
    try:
        PygameInterface(ai_player=ai, player_name=args.player).run()
    finally:
        store.save()                                  # also when the window is closed
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
