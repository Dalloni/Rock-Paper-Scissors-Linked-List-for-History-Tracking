"""
Computer Sciences I - Course Project 2026-III
Team 2 - Game: Rock Paper Scissors
Students: Rodriguez Duarte Irene Santiago, Lozano Nieto David Alejandro,
          Pardo Delgado Luis Manuel

experiments/simulate.py -- Reproducible experiments for "Results and Testing".

    python experiments/simulate.py            # prints and writes results/simulation_results.md

1. AI vs simulated players: baseline engine (v1) vs hybrid engine.
2. Learning across best-of-five matches (one AIPlayer shared by all matches).
3. Opponent vs opponent: both engines play each other (each sees only the
   other's moves).
4. Cost: time per decision as the history grows (complexity check).
"""

import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from game import Round                                                   # noqa: E402
from opponent_1 import AIEngine, HistoryList                              # noqa: E402
from opponent_2 import HybridEngine                                       # noqa: E402
from tests import (AfterLossPlaysRock, AlwaysRock, BiasedToRock, Cycle,   # noqa: E402
                   PureRandom, SwitchingPlayer, WinStayLoseShift,
                   match_wins_by_index, mean_over_seeds)

PLAYERS = [
    ("Always Rock", AlwaysRock, None),
    ("Cycle R-P-S", Cycle, None),
    ("Win-stay / lose-shift", WinStayLoseShift, None),
    ("After losing plays Rock", AfterLossPlaysRock, None),
    ("50% Rock bias", BiasedToRock, None),
    ("Rock x100, then Paper (last 50 rounds)", SwitchingPlayer, 50),
    ("Pure random", PureRandom, None),
]
ROUNDS, SEEDS = 200, range(20)


def pct(x):
    return "%.1f" % (100 * x)


def table_vs_players():
    rows = ["| Simulated player | Baseline AI wins % | Hybrid AI wins % | Hybrid AI loses % |",
            "|---|---:|---:|---:|"]
    for name, cls, tail in PLAYERS:
        b = mean_over_seeds(cls, AIEngine, ROUNDS, SEEDS, tail)
        h = mean_over_seeds(cls, HybridEngine, ROUNDS, SEEDS, tail)
        rows.append("| %s | %s | %s | %s |" % (name, pct(b[0]), pct(h[0]), pct(h[1])))
    return "\n".join(rows)


def table_matches():
    rows = ["| Simulated player | Match 1 | Matches 2-3 | Matches 4-10 |", "|---|---:|---:|---:|"]
    for name, cls, _ in PLAYERS[:5]:
        by = [match_wins_by_index(cls, HybridEngine, 10, s) for s in range(100)]
        def rate(lo, hi):
            vals = [r for run in by for r in run[lo:hi]]
            return pct(sum(vals) / len(vals))
        rows.append("| %s | %s | %s | %s |" % (name, rate(0, 1), rate(1, 3), rate(3, 10)))
    return "\n".join(rows)


def opponent_vs_opponent(rounds=1000, seeds=range(10)):
    """A = hybrid, B = baseline. Each one's history holds the OTHER's moves."""
    a_w = b_w = ties = 0
    for s in seeds:
        a = HybridEngine(random.Random(s))
        b = AIEngine(random.Random(1000 + s))
        ha, hb = HistoryList(200), HistoryList(200)    # ha: B's moves seen by A
        for _ in range(rounds):
            ma, mb = a.choose_move(ha), b.choose_move(hb)
            r = Round.resolve(mb, ma)                  # result from B's point of view
            ha.insert(mb, r)
            hb.insert(ma, Round.resolve(ma, mb))
            if r == "AI_WON":
                a_w += 1
            elif r == "PLAYER_WON":
                b_w += 1
            else:
                ties += 1
    total = rounds * len(seeds)
    return a_w / total, b_w / total, ties / total


def cost_table():
    rows = ["| History size | ms per decision (hybrid) | ms per decision (baseline) |", "|---:|---:|---:|"]
    for n in (50, 100, 200, 1000):
        h = HistoryList()
        rng = random.Random(0)
        for _ in range(n):
            h.insert(rng.choice(("ROCK", "PAPER", "SCISSORS")), "TIE")
        out = []
        for engine in (HybridEngine(random.Random(1)), AIEngine(random.Random(1))):
            t = time.perf_counter()
            for _ in range(50):
                engine.choose_move(h)
            out.append((time.perf_counter() - t) / 50 * 1000)
        rows.append("| %d | %.3f | %.3f |" % (n, out[0], out[1]))
    return "\n".join(rows)


def main():
    a, b, t = opponent_vs_opponent()
    text = "\n".join([
        "# Simulation results",
        "",
        "Reproducible with `python experiments/simulate.py` (fixed seeds).",
        "",
        "## 1. AI vs simulated players (%d rounds per game, mean of %d seeds)" % (ROUNDS, len(SEEDS)),
        "",
        table_vs_players(),
        "",
        "A random player gives about 33% wins / 33% losses / 33% ties: no engine can beat",
        "randomness, and it is the expected result.",
        "",
        "## 2. Learning across best-of-five matches (hybrid; one shared AIPlayer; 100 runs)",
        "",
        "Percentage of matches won by the AI.",
        "",
        table_matches(),
        "",
        "## 3. Opponent vs opponent (hybrid vs baseline, 10 x 1000 rounds)",
        "",
        "| Hybrid wins % | Baseline wins % | Ties % |",
        "|---:|---:|---:|",
        "| %s | %s | %s |" % (pct(a), pct(b), pct(t)),
        "",
        "## 4. Cost per decision",
        "",
        cost_table(),
        "",
    ])
    out = os.path.join(ROOT, "results", "simulation_results.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
