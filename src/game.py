"""
Computer Sciences I - Course Project 2026-III
Team 2 - Game: Rock Paper Scissors
Students: Rodriguez Duarte Irene Santiago, Lozano Nieto David Alejandro,
          Pardo Delgado Luis Manuel

game.py -- Game state, rules and win conditions (best of five).

The AI is injected through AIPlayer, so the rules can be tested with any
engine that offers choose_move(history).
"""

from dataclasses import dataclass
from typing import Optional

from opponent_1 import COUNTER, MOVES, HistoryList
from opponent_2 import HybridEngine

@dataclass
class Player:
    name: str = "Jugador"


class AIPlayer:
    """The computer player: a history (linked list) plus a decision engine.

    Pass `history` and `engine` to reuse a stored profile of a human player
    (see opponent_2.ProfileStore); otherwise a fresh one is created.
    """

    DEFAULT_MAX_HISTORY = 200

    def __init__(self, engine=None, history: Optional[HistoryList] = None):
        self.name = "IA"
        self.history = history if history is not None else HistoryList(self.DEFAULT_MAX_HISTORY)
        self.engine = engine if engine is not None else HybridEngine()

    def reset(self) -> None:
        """Forget everything learned (menu option 'Borrar aprendizaje')."""
        self.history.clear()
        reset = getattr(self.engine, "reset", None)
        if reset is not None:
            reset()


@dataclass(frozen=True)
class Round:
    player_move: str
    ai_move: str
    result: str

    @staticmethod
    def resolve(player_move, ai_move):
        if player_move not in MOVES or ai_move not in MOVES:
            raise ValueError("Movimiento no válido")
        if player_move == ai_move:
            return "TIE"
        return "PLAYER_WON" if COUNTER[ai_move] == player_move else "AI_WON"


class Match:
    TARGET_WINS = 3

    def __init__(self, player=None, ai_player=None):
        self.player = player if player is not None else Player()
        self.ai = ai_player if ai_player is not None else AIPlayer()
        self.rounds = []
        self.player_wins = 0
        self.ai_wins = 0
        self.ties = 0

    @property
    def finished(self):
        return max(self.player_wins, self.ai_wins) >= self.TARGET_WINS

    @property
    def winner(self):
        if not self.finished:
            return None
        return self.player.name if self.player_wins >= self.TARGET_WINS else self.ai.name

    def play_round(self, player_move):
        if self.finished:
            raise RuntimeError("La partida ya terminó")
        if player_move not in MOVES:
            raise ValueError("Movimiento no válido")
        # The AI ONLY sees previous rounds, never the current move.
        ai_move = self.ai.engine.choose_move(self.ai.history)
        result = Round.resolve(player_move, ai_move)
        current = Round(player_move, ai_move, result)
        self.rounds.append(current)
        if result == "PLAYER_WON":
            self.player_wins += 1
        elif result == "AI_WON":
            self.ai_wins += 1
        else:
            self.ties += 1
        self.ai.history.insert(player_move, result)
        return current
