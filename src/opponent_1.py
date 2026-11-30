"""
Part 1: History structures and basic engine for Rock, Paper, Scissors.

Includes Node, HistoryList, PatternAnalyzer, and AIEngine.
Does not require Pygame and has no dependencies on other modules of the video game.
"""

import random
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Optional

MOVES = ("ROCK", "PAPER", "SCISSORS")
RESULTS = ("PLAYER_WON", "AI_WON", "TIE")
IDX = {m: i for i, m in enumerate(MOVES)}
COUNTER = {"ROCK": "PAPER", "PAPER": "SCISSORS", "SCISSORS": "ROCK"}

@dataclass
class Node:
    """One round: the player's move, the round result and the next node."""
    value: str
    result: str
    next: Optional["Node"] = None


class HistoryList:
    """
    Singly linked list with head, tail and length.

    insert (append)  O(1)      pop_front  O(1)      clear  O(1)
    iteration        O(n)      last_nodes(k)  O(n)  (singly linked: we must
                                                     walk from the head)
    Optional `max_size` keeps only the newest rounds (sliding window), so the
    AI can adapt when a player changes behavior and memory stays bounded.
    `inserted` counts every insertion ever made (it is not reduced by
    pop_front); the engine uses it to know when a new round has arrived.
    """

    def __init__(self, max_size: Optional[int] = None):
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None
        self.length = 0
        self.inserted = 0
        self.max_size = max_size

    def insert(self, value: str, result: str) -> None:
        if value not in MOVES or result not in RESULTS:
            raise ValueError("Movimiento o resultado no válido")
        node = Node(value, result)
        if self.tail is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        self.length += 1
        self.inserted += 1
        if self.max_size is not None and self.length > self.max_size:
            self.pop_front()

    def pop_front(self) -> Optional[Node]:
        node = self.head
        if node is None:
            return None
        self.head = node.next
        if self.head is None:
            self.tail = None
        node.next = None
        self.length -= 1
        return node

    def __iter__(self) -> Iterator[Node]:
        node = self.head
        while node is not None:
            yield node
            node = node.next

    def __len__(self) -> int:
        return self.length

    def last_nodes(self, k: int) -> Iterator[Node]:
        #Yield the last k nodes in chronological order. O(n).
        skip = max(0, self.length - k)
        for i, node in enumerate(self):
            if i >= skip:
                yield node

    def get_last(self, k: int) -> list:
        #Last k nodes as a Python list (an output, not storage).
        return list(self.last_nodes(k))

    def clear(self) -> None:
        self.head = self.tail = None
        self.length = 0
        self.inserted = 0

    def to_pairs(self) -> list:
        return [[n.value, n.result] for n in self]

    @classmethod
    def from_pairs(cls, pairs, max_size: Optional[int] = None) -> "HistoryList":
        h = cls(max_size=max_size)
        for value, result in pairs:
            h.insert(value, result)
        return h


# ---------------------------------------------------------------------------
# Baseline analysis (v1): frequencies and transitions in one traversal
# ---------------------------------------------------------------------------
class PatternAnalyzer:
    def analyze(self, history):
        frequencies = dict.fromkeys(MOVES, 0)
        after_result = {r: dict.fromkeys(MOVES, 0) for r in RESULTS}
        after_move = {m: dict.fromkeys(MOVES, 0) for m in MOVES}
        previous = None
        for node in history:
            frequencies[node.value] += 1
            if previous is not None:
                after_result[previous.result][node.value] += 1
                after_move[previous.value][node.value] += 1
            previous = node
        return frequencies, after_result, after_move




class AIEngine:
    """Baseline engine (version 1): fixed weights
    weight(m) = 1 + 3*after_result + 2*after_move + 1*frequency
    followed by roulette-wheel sampling. Kept as the reference to compare the
    hybrid against (see experiments/simulate.py)."""

    MIN_THRESHOLD = 3
    RESULT_WEIGHT = 3.0
    TRANSITION_WEIGHT = 2.0
    FREQUENCY_WEIGHT = 1.0

    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.Random()
        self.analyzer = PatternAnalyzer()
        self.last_probabilities = dict.fromkeys(MOVES, 1 / 3)
        self.last_prediction = None

    def weights(self, history):
        if history.length < self.MIN_THRESHOLD:
            return dict.fromkeys(MOVES, 1.0)
        freq, by_result, by_move = self.analyzer.analyze(history)
        last = history.tail
        return {m: 1.0 + by_result[last.result][m] * self.RESULT_WEIGHT
                + by_move[last.value][m] * self.TRANSITION_WEIGHT
                + freq[m] * self.FREQUENCY_WEIGHT for m in MOVES}

    def weighted_sample(self, weights):
        """Roulette wheel. O(1) for 3 moves."""
        total = sum(weights.values())
        if total <= 0 or any(w < 0 for w in weights.values()):
            raise ValueError("Los pesos deben ser no negativos y sumar más de cero")
        target = self.rng.random() * total
        accumulated = 0.0
        for move, weight in weights.items():
            accumulated += weight
            if target < accumulated:
                return move
        return next(reversed(weights))

    def predict_player_move(self, history):
        weights = self.weights(history)
        total = sum(weights.values())
        self.last_probabilities = {m: weights[m] / total for m in MOVES}
        self.last_prediction = self.weighted_sample(weights)
        return self.last_prediction

    def choose_move(self, history):
        return COUNTER[self.predict_player_move(history)]
