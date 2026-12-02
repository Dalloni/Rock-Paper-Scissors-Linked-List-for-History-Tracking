"""
Computer Sciences I - Course Project 2026-III
Team 2 - Game: Rock Paper Scissors
Students: Rodriguez Duarte Irene Santiago, Lozano Nieto David Alejandro,
          Pardo Delgado Luis Manuel

opponent_2.py -- Hybrid opponent logic: data structures + algorithms + decision making.

This module does NOT import pygame nor game.py. It only knows moves
("ROCK", "PAPER", "SCISSORS") and round results ("PLAYER_WON", "AI_WON",
"TIE"), so it can be tested on its own (see tests.py).

Contents
    HistoryList / Node   Singly linked list with the player's history.
    ev_* functions       Pattern detectors: each one TRAVERSES the list and
                         returns how many times each move followed a context.
    HybridEngine         "Final" engine: detectors + learned reliability +
                         weighted randomization (roulette-wheel sampling).
    OpponentModel        History + engine of one human player.
    ProfileStore         One OpponentModel per player name (JSON on disk).

Python's list/deque are NOT used to store the history; plain lists appear
only as short-lived outputs (3-element count vectors, JSON serialization).
"""

import json
import os
import random
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Optional

MOVES = ("ROCK", "PAPER", "SCISSORS")
RESULTS = ("PLAYER_WON", "AI_WON", "TIE")
IDX = {m: i for i, m in enumerate(MOVES)}
# PAPER beats ROCK, SCISSORS beats PAPER, ROCK beats SCISSORS.
COUNTER = {"ROCK": "PAPER", "PAPER": "SCISSORS", "SCISSORS": "ROCK"}


# Linked list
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
    iteration        O(n)      last_nodes(k)  O(n)  (singly linked: we must walk from the head)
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
            raise ValueError("Invalid move or result")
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
        """Yield the last k nodes in chronological order. O(n)."""
        skip = max(0, self.length - k)
        for i, node in enumerate(self):
            if i >= skip:
                yield node

    def get_last(self, k: int) -> list:
        """Last k nodes as a Python list (an output, not storage)."""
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


'''
Pattern detectors. Each traverses the list and returns a 3-vector with the
number of times each move (in MOVES order) FOLLOWED the current context, or
None when there is no evidence yet. All are O(n) except n-grams, O(n*k).
'''

def _nonzero(counts: List[int]) -> Optional[List[int]]:
    return counts if sum(counts) > 0 else None


def ev_frequency(h: HistoryList, window: int = 20):
    #Most used moves among the last `window` rounds.
    counts = [0, 0, 0]
    for node in h.last_nodes(window):
        counts[IDX[node.value]] += 1
    return _nonzero(counts)


def ev_after_result(h: HistoryList):
    #What did he play after the same result as the last round?.
    if h.tail is None:
        return None
    counts = [0, 0, 0]
    for node in h:
        if node.next is not None and node.result == h.tail.result:
            counts[IDX[node.next.value]] += 1
    return _nonzero(counts)


def ev_after_move(h: HistoryList):
    #What did he play after the same move as his last move?
    if h.tail is None:
        return None
    counts = [0, 0, 0]
    for node in h:
        if node.next is not None and node.value == h.tail.value:
            counts[IDX[node.next.value]] += 1
    return _nonzero(counts)


def ev_shift_after_result(h: HistoryList):
    """Relative version of ev_after_result: after this result, how does he
    CHANGE his move (+0 stay, +1, +2)? It captures win-stay / lose-shift for
    any move, which the absolute detector cannot see."""
    if h.tail is None:
        return None
    shifts = [0, 0, 0]
    for node in h:
        if node.next is not None and node.result == h.tail.result:
            shifts[(IDX[node.next.value] - IDX[node.value]) % 3] += 1
    if sum(shifts) == 0:
        return None
    base = IDX[h.tail.value]
    counts = [0, 0, 0]
    for s in range(3):
        counts[(base + s) % 3] = shifts[s]
    return counts


def make_ngram_evidence(k: int) -> Callable:
    """After the last k moves, what followed the previous times this same
    k-move sequence appeared? O(n*k)."""

    def ev_ngram(h: HistoryList):
        if h.length <= k:
            return None
        context = [n.value for n in h.last_nodes(k)]
        counts = [0, 0, 0]
        for start in h:
            cur, ok = start, True
            for m in context:
                if cur is None or cur.value != m:
                    ok = False
                    break
                cur = cur.next
            if ok and cur is not None:       # cur is the move that followed
                counts[IDX[cur.value]] += 1
        return _nonzero(counts)

    ev_ngram.__name__ = "ev_ngram%d" % k
    return ev_ngram


def ev_cycle(h: HistoryList, window: int = 9):
    """Looks at the step between consecutive moves (0, +1, +2) in the last
    rounds. R->P->S->R is always +1; always-the-same-move is always +0;
    S->P->R is always +2. Predicts last move + most common step."""
    steps = [0, 0, 0]
    prev = None
    for node in h.last_nodes(window + 1):
        if prev is not None:
            steps[(IDX[node.value] - IDX[prev.value]) % 3] += 1
        prev = node
    if prev is None or sum(steps) == 0:
        return None
    counts = [0, 0, 0]
    for s in range(3):
        counts[(IDX[prev.value] + s) % 3] = steps[s]
    return counts


DETECTORS: Dict[str, Callable] = {
    "frequency": ev_frequency,
    "after_result": ev_after_result,
    "after_move": ev_after_move,
    "shift_after_result": ev_shift_after_result,
    "ngram2": make_ngram_evidence(2),
    "ngram3": make_ngram_evidence(3),
    "cycle": ev_cycle,
}


def distribution(counts: List[int]) -> List[float]:
    """Laplace smoothing: 1 observation of 1 does not mean 100% certainty."""
    n = sum(counts)
    return [(c + 1) / (n + 3) for c in counts]


class HybridEngine:
    """
    Advanced independent engine (HybridEngine): pattern detectors + weighted randomization.

    1. Every detector traverses the history and proposes a distribution over
       the player's next move (Laplace-smoothed counts).
    2. Each detector has a TRUST in [0, 1] learned from how often it guessed
       the player's real moves: trust = max(0, (rel - 1/3) / (2/3)) with
       rel = (hits + 1) / (trials + 3). The neutral prior starts at chance,
       so detectors have zero trust until evidence supports them. A detector
       that is no better than chance (1/3) has trust 0 and is ignored.
    3. weight(m) = (BASE + sum_d trust_d * p_d(m)) ** SHARPNESS
    4. The predicted move is SAMPLED from those weights (roulette wheel);
       the AI plays the counter of the sample. Strong patterns make the
       prediction very likely but never certain.

    It exposes choose_move(history), without inheriting from AIEngine.
    The engine learns without extra calls: at the start of every decision it
    compares the previous predictions with the move that was actually added
    to the history (observe()).
    """

    # Tuned with experiments/simulate.py: SHARPNESS 3 exploits patterns much
    # better than 2 (e.g. win-stay/lose-shift 85% -> 95%) while a random
    # player is not assumed predictable before evidence supports a detector.
    BASE_WEIGHT = 0.05
    SHARPNESS = 3.0
    PRIOR_HITS = 1.0
    PRIOR_TRIALS = 3.0

    MIN_THRESHOLD = 3

    def __init__(self, rng=None, detectors: Optional[Dict[str, Callable]] = None):
        # Independent engine: does not inherit from or initialize AIEngine.
        self.rng = rng if rng is not None else random.Random()
        self.last_probabilities = dict.fromkeys(MOVES, 1 / 3)
        self.last_prediction = None
        self.detectors = dict(detectors if detectors is not None else DETECTORS)
        self.stats = {name: [0.0, 0.0] for name in self.detectors}   # hits, trials
        self.last_detector: Optional[str] = None   # most trusted active detector
        self._dists: Dict[str, List[float]] = {}
        self._pending: Dict[str, List[float]] = {}
        self._pending_inserted: Optional[int] = None

    def weighted_sample(self, weights):
        # Weighted selection (roulette wheel), independent of AIEngine.
        total = sum(weights.values())
        if total <= 0 or any(w < 0 for w in weights.values()):
            raise ValueError("Weights must be non-negative and sum to more than zero")
        target = self.rng.random() * total
        accumulated = 0.0
        for move, weight in weights.items():
            accumulated += weight
            if target < accumulated:
                return move
        return next(reversed(weights))

    # -- reliability --
    def trust(self, name: str) -> float:
        hits, trials = self.stats[name]
        rel = (hits + self.PRIOR_HITS) / (trials + self.PRIOR_TRIALS)
        return max(0.0, (rel - 1 / 3) / (2 / 3))

    def observe(self, history: HistoryList) -> None:
        """Score the previous predictions against the move that arrived."""
        if (self._pending and history.tail is not None
                and self._pending_inserted is not None
                and history.inserted == self._pending_inserted + 1):
            actual = IDX[history.tail.value]
            for name, dist in self._pending.items():
                best = max(dist)
                tied = [i for i in range(3) if dist[i] == best]
                self.stats[name][0] += (1.0 / len(tied)) if actual in tied else 0.0
                self.stats[name][1] += 1.0
        self._pending = {}
        self._pending_inserted = None

    # -- decision --
    def weights(self, history):
        self._dists = {}
        self.last_detector = None
        if history.length < self.MIN_THRESHOLD:
            return dict.fromkeys(MOVES, 1.0)
        total = [self.BASE_WEIGHT] * 3
        best_strength = 0.0
        for name, detect in self.detectors.items():
            counts = detect(history)
            if counts is None:
                continue
            dist = distribution(counts)
            self._dists[name] = dist
            trust = self.trust(name)
            for i in range(3):
                total[i] += trust * dist[i]
            if trust * max(dist) > best_strength:
                best_strength, self.last_detector = trust * max(dist), name
        return {m: total[i] ** self.SHARPNESS for i, m in enumerate(MOVES)}

    def predict_player_move(self, history):
        self.observe(history)
        weights = self.weights(history)
        self._pending = dict(self._dists)
        self._pending_inserted = history.inserted
        total = sum(weights.values())
        self.last_probabilities = {m: weights[m] / total for m in MOVES}
        self.last_prediction = self.weighted_sample(weights)
        return self.last_prediction

    def choose_move(self, history: HistoryList) -> str:
        return COUNTER[self.predict_player_move(history)]

    # -- persistence / reset --
    def reset(self) -> None:
        self.stats = {name: [0.0, 0.0] for name in self.detectors}
        self._dists, self._pending, self._pending_inserted = {}, {}, None
        self.last_detector = None
        self.last_probabilities = dict.fromkeys(MOVES, 1 / 3)
        self.last_prediction = None

    def to_dict(self) -> dict:
        return {"stats": self.stats}

    def load_dict(self, data: dict) -> None:
        for name, st in data.get("stats", {}).items():
            if name in self.stats and len(st) == 2:
                self.stats[name] = [float(st[0]), float(st[1])]


# One model per human player + persistence
class OpponentModel:
    """History (linked list) and engine that belong to ONE human player."""

    def __init__(self, history: Optional[HistoryList] = None,
                 engine: Optional[HybridEngine] = None,
                 max_history: Optional[int] = 200):
        self.history = history if history is not None else HistoryList(max_size=max_history)
        self.engine = engine if engine is not None else HybridEngine()

    def to_dict(self) -> dict:
        self.engine.observe(self.history)      # score the last pending round
        return {"history": self.history.to_pairs(), "engine": self.engine.to_dict()}

    @classmethod
    def from_dict(cls, data: dict, max_history: Optional[int] = 200,
                  rng=None) -> "OpponentModel":
        history = HistoryList.from_pairs(data.get("history", []), max_size=max_history)
        engine = HybridEngine(rng)
        engine.load_dict(data.get("engine", {}))
        return cls(history, engine, max_history)


class ProfileStore:
    """
    A separate OpponentModel per player name, saved as JSON.

    Different people never mix: the AI learns each player's habits
    separately, and keeps them between matches and between program runs.
    """

    def __init__(self, path: Optional[str] = None, max_history: Optional[int] = 200):
        self.path = path
        self.max_history = max_history
        self.profiles: Dict[str, OpponentModel] = {}
        if path:
            self.load()

    def get(self, name: str) -> OpponentModel:
        if name not in self.profiles:
            self.profiles[name] = OpponentModel(max_history=self.max_history)
        return self.profiles[name]

    def save(self) -> None:
        if not self.path:
            return
        data = {name: model.to_dict() for name, model in self.profiles.items()}
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, self.path)

    def load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return                                  # missing or corrupt file
        if not isinstance(data, dict):
            return
        for name, d in data.items():
            if not isinstance(name, str) or not isinstance(d, dict):
                continue
            try:
                self.profiles[name] = OpponentModel.from_dict(d, self.max_history)
            except (ValueError, TypeError, KeyError, AttributeError):
                continue                            # skip a corrupt profile
