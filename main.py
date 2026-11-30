"""
Computer Sciences I - Course Project 2026-III
Team 2 - Game: Rock Paper Scissors
Students: Rodriguez Duarte Irene Santiago, Lozano Nieto David Alejandro,
          Pardo Delgado Luis Manuel

main.py (root) -- Lets the game start with the single command `python main.py`.
The real code lives in src/ (see src/main.py).
"""

import os
import runpy
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, SRC)
runpy.run_path(os.path.join(SRC, "main.py"), run_name="__main__")
