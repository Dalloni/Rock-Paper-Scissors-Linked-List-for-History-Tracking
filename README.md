# Rock, Paper, Scissors with Pattern-Based AI

Computer Sciences I · Universidad Distrital Francisco José de Caldas · 2026-III · **Team 2**

Rodriguez Duarte Irene Santiago · Lozano Nieto David Alejandro · Pardo Delgado Luis Manuel

A best-of-five game of Rock, Paper, Scissors (built with Python + Pygame) against an AI that stores your moves in a **linked list**. It traverses this list to **detect patterns** (e.g., "after losing, the player chooses Rock") and exploits them using **weighted randomness**. The core of the project lies in the data structure and the opponent's algorithm, rather than the graphics.

## Execution

Requirements: Python 3.10 or higher and Pygame (the only external dependency). For Python 3.13 or higher, `requirements.txt` installs `pygame-ce`—the actively maintained version of Pygame. It is imported the same way (`import pygame`) and includes installers for these newer Python versions; the original `pygame` package could not be installed on Python 3.14.

```sh
python -m pip install -r requirements.txt
python main.py                  # "Player" profile
python main.py --player Ana     # The AI ​​learns each player's patterns separately
python main.py --no-save        # Do not read or write to data/profiles.json
```

On macOS/Linux, you may need to use `python3`; on Windows, you can use `py`.

### Controls

* Mouse: buttons and move selection.
* `1` Rock · `2` Paper · `3` Scissors.
* `Enter` or Spacebar: proceed from the round result screen.
* `Esc`: return to the menu.

### Rules

Rock beats Scissors, Scissors beats Paper, and Paper beats Rock. The first to win 3 rounds wins the game; ties do not award points and result in a replay of the round. The AI ​​only sees
previous rounds; it never sees the current move.

## Structure

```
main.py            Entry point (python main.py); delegates to src/main.py
src/
  main.py          Connects saved profiles, the game, and the interface
  game.py          Rules, Player, AIPlayer, Round, and Match (best-of-five)
  opponent_1.py    Linked list (Node/HistoryList), PatternAnalyzer, and base engine AIEngine (v1)
  opponent_2.py    Hybrid engine (HybridEngine): detectors, learned confidence, profiles
  tests.py         Unit tests and simulations (does not require Pygame)
frontend/
  ui.py            Pygame interface (menu, instructions, gameplay, results, end screen)
experiments/
  simulate.py      Reproducible experiments -> experiments/results.md
  results.md       Output of the last simulation run
docs/
  ALGORITHM.md     Pseudocode, complexity, and design rationale
data/              Saved profiles (profiles.json, created at runtime, ignored by Git)
```

`opponent_1.py` and `opponent_2.py` do not import Pygame or `game.py`, nor do they depend on each other; they are tested independently. Each includes its own copy of the linked list and constants; `tests.py` verifies that both copies behave identically.

## How the AI ​​makes decisions

1. **Linked list** (`HistoryList`/`Node`): Each round stores the player's move and the outcome. Insertion is O(1); it does not use Python’s built-in `list` or `deque`.
2. **Detectors**: Seven types of list traversal (frequency, reaction to the outcome, moves following a specific play, shifts based on the outcome, 2-move and 3-move sequences, and cycles). Each detector proposes a probability distribution for the next move. 3. **Learned confidence**: Each detector gains or loses confidence based on how
many times it made a correct prediction against *that specific* player. Against a random player, all detectors remain at a baseline (chance) level, and the AI ​​plays in an almost uniform manner (making it unexploitable).
4. **Weighted randomness**: The prediction is selected using a weighted probability distribution (like a roulette wheel), and the AI ​​then plays the move that beats that prediction.

Pseudocode and complexity analysis: [`docs/ALGORITHM.md`](docs/ALGORITHM.md).

### Learning across games and multiple players

A "best-of-five" match provides very little data, so the history is preserved between matches. Each player name has its own profile (history + confidence levels for each detector) stored in `data/profiles.json`, ensuring that data from different individuals remains separate. The history is limited to the last 200 rounds, allowing the AI ​​to adapt if a player changes their style. The menu includes an option to clear the learned data.

## Testing

```sh
python src/tests.py
python -m unittest discover -s src -p tests.py -v
python experiments/simulate.py        # regenerates experiments/results.md
```

Tests cover linked lists, game rules, best-of-five logic, detectors, the game engine, data persistence, and simulations against players with known behaviors (using fixed seeds). Summary (AI win rates, 200 rounds, averaged over 20 seeds):

| Simulated Player | AI Version 1 | Hybrid AI |
|---|---:|---:|
| Always Rock | 97.9% | 98.7% |
| R-P-S Cycle | 47.5% | 98.3% |
| Win-stays / Lose-switches | 35.1% | 96.1% |
| Plays Rock after a loss | 71.5% | 96.2 % |
| Purely random | 33.0 % | 33.4 % |

Against a random player, ~33% is the expected outcome; no algorithm outperforms this.
These are simulated players; against real people, the results will be lower.
Full details in [`experiments/results.md`](experiments/results.md).

## License

MIT. See [`LICENSE`](LICENSE).

## Workflow

Branches are organized by component (`feature/...`, `docs/...`, `analysis/...`) and merged into `main` via Pull Requests, subject to review by another team member.
