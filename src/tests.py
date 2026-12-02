"""
Computer Sciences I - Course Project 2026-III
Team 2 - Game: Rock Paper Scissors
Students: Rodriguez Duarte Irene Santiago, Lozano Nieto David Alejandro,
          Pardo Delgado Luis Manuel

tests.py -- Unit tests for the linked list, the rules and the opponent, plus
statistical simulations against players with known behavior. No Pygame needed.

    python src/tests.py
    python -m unittest discover -s src -p tests.py -v
"""

import os
import random
import sys
import tempfile
import unittest

# `frontend/` lives in the project root; append (not insert) so src/main.py wins over the root main.py.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import AIPlayer, Match, Round
from opponent_1 import COUNTER, IDX, MOVES, AIEngine, HistoryList, PatternAnalyzer
from opponent_2 import (HybridEngine, OpponentModel, ProfileStore, ev_after_result,
                        ev_cycle, ev_shift_after_result, make_ngram_evidence)


# ---------------------------------------------------------------------------
# Simulated players: next_move(last_move, last_result) -> move.
# last_result is PLAYER_WON / AI_WON / TIE from the human's point of view.
# ---------------------------------------------------------------------------
class AlwaysRock:
    def __init__(self, rng): pass
    def next_move(self, last, res): return "ROCK"


class Cycle:
    """ROCK -> PAPER -> SCISSORS -> ROCK ..."""
    def __init__(self, rng): self.i = -1
    def next_move(self, last, res):
        self.i += 1
        return MOVES[self.i % 3]


class WinStayLoseShift:
    """Won: repeats. Lost: moves to the next move in the cycle. Tie: random."""
    def __init__(self, rng): self.rng = rng
    def next_move(self, last, res):
        if last is None or res == "TIE":
            return self.rng.choice(MOVES)
        if res == "PLAYER_WON":
            return last
        return MOVES[(IDX[last] + 1) % 3]


class AfterLossPlaysRock:
    """Random, except after losing a round it always plays ROCK."""
    def __init__(self, rng): self.rng = rng
    def next_move(self, last, res):
        return "ROCK" if res == "AI_WON" else self.rng.choice(MOVES)


class BiasedToRock:
    """Plays ROCK 50% of the time, the rest uniformly (a frequency bias)."""
    def __init__(self, rng): self.rng = rng
    def next_move(self, last, res):
        return "ROCK" if self.rng.random() < 0.5 else self.rng.choice(MOVES)


class SwitchingPlayer:
    """ROCK for 100 rounds, then PAPER forever (tests adaptation)."""
    def __init__(self, rng): self.n = -1
    def next_move(self, last, res):
        self.n += 1
        return "ROCK" if self.n < 100 else "PAPER"


class PureRandom:
    def __init__(self, rng): self.rng = rng
    def next_move(self, last, res): return self.rng.choice(MOVES)


def play_rounds(player_cls, engine_cls, rounds=200, seed=0):
    """AI vs simulated player, round by round. Returns the list of results."""
    rng = random.Random(seed)
    player = player_cls(rng)
    history = HistoryList(200)
    engine = engine_cls(random.Random(seed + 1))
    last = res = None
    results = []
    for _ in range(rounds):
        move = player.next_move(last, res)
        ai_move = engine.choose_move(history)
        res = Round.resolve(move, ai_move)
        history.insert(move, res)
        results.append(res)
        last = move
    return results


def ai_win_rate(results):
    return sum(1 for r in results if r == "AI_WON") / len(results)


def ai_loss_rate(results):
    return sum(1 for r in results if r == "PLAYER_WON") / len(results)


def mean_over_seeds(player_cls, engine_cls, rounds=200, seeds=range(10), tail=None):
    wins = losses = 0.0
    for s in seeds:
        res = play_rounds(player_cls, engine_cls, rounds, s)
        if tail:
            res = res[-tail:]
        wins += ai_win_rate(res)
        losses += ai_loss_rate(res)
    return wins / len(seeds), losses / len(seeds)


def match_wins_by_index(player_cls, engine_cls, matches=10, seed=0):
    """Best-of-five matches that share ONE AIPlayer (learning persists).
    Returns a list with True when the AI won match k."""
    rng = random.Random(seed)
    player = player_cls(rng)
    ai = AIPlayer(engine_cls(random.Random(seed + 1)))
    last = res = None
    out = []
    for _ in range(matches):
        m = Match(ai_player=ai)
        while not m.finished:
            move = player.next_move(last, res)
            r = m.play_round(move)
            last, res = move, r.result
        out.append(m.winner == "AI")
    return out


# ---------------------------------------------------------------------------
# Linked list
# ---------------------------------------------------------------------------
class FixedEngine:
    def __init__(self, move):
        self.move = move
        self.seen_lengths = []

    def choose_move(self, history):
        self.seen_lengths.append(history.length)
        return self.move


class LinkedListTests(unittest.TestCase):
    def test_linked_list(self):
        h = HistoryList()
        self.assertIsNone(h.head)
        h.insert("ROCK", "TIE")
        self.assertIs(h.head, h.tail)
        first = h.head
        h.insert("PAPER", "PLAYER_WON")
        self.assertIs(first.next, h.tail)
        self.assertIsNone(h.tail.next)
        self.assertEqual(h.length, 2)
        self.assertEqual([n.value for n in h], ["ROCK", "PAPER"])
        h.clear()
        self.assertEqual(h.length, 0)
        self.assertIsNone(h.tail)

    def test_invalid_history(self):
        with self.assertRaises(ValueError):
            HistoryList().insert("LIZARD", "TIE")

    def test_get_last_and_len(self):
        h = HistoryList()
        for m in ("ROCK", "PAPER", "SCISSORS", "ROCK", "PAPER"):
            h.insert(m, "TIE")
        self.assertEqual([n.value for n in h.get_last(2)], ["ROCK", "PAPER"])
        self.assertEqual(len(h.get_last(50)), 5)
        self.assertEqual(len(h), 5)

    def test_max_size_drops_oldest(self):
        h = HistoryList(max_size=3)
        for m in ("ROCK", "PAPER", "SCISSORS", "ROCK", "PAPER"):
            h.insert(m, "TIE")
        self.assertEqual([n.value for n in h], ["SCISSORS", "ROCK", "PAPER"])
        self.assertEqual(h.length, 3)
        self.assertEqual(h.inserted, 5)

    def test_pop_front_empty_and_single(self):
        h = HistoryList()
        self.assertIsNone(h.pop_front())
        h.insert("ROCK", "TIE")
        h.pop_front()
        self.assertIsNone(h.head)
        self.assertIsNone(h.tail)

    def test_pairs_roundtrip(self):
        h = HistoryList()
        h.insert("ROCK", "AI_WON")
        h.insert("PAPER", "TIE")
        h2 = HistoryList.from_pairs(h.to_pairs())
        self.assertEqual(h.to_pairs(), h2.to_pairs())


# ---------------------------------------------------------------------------
# Rules and match
# ---------------------------------------------------------------------------
class RulesTests(unittest.TestCase):
    def test_all_rules(self):
        wins = {("ROCK", "SCISSORS"), ("PAPER", "ROCK"), ("SCISSORS", "PAPER")}
        for p in MOVES:
            for a in MOVES:
                expected = "TIE" if p == a else "PLAYER_WON" if (p, a) in wins else "AI_WON"
                self.assertEqual(Round.resolve(p, a), expected)

    def test_best_of_five_and_ties(self):
        engine = FixedEngine("ROCK")
        m = Match(ai_player=AIPlayer(engine))
        m.play_round("ROCK")
        self.assertEqual((m.player_wins, m.ai_wins, m.ties), (0, 0, 1))
        for move in ("PAPER", "SCISSORS", "PAPER", "SCISSORS"):
            m.play_round(move)
        self.assertFalse(m.finished)
        m.play_round("PAPER")
        self.assertTrue(m.finished)
        self.assertEqual(m.winner, "Player")
        self.assertEqual(engine.seen_lengths, list(range(6)))   # AI never sees the current move
        with self.assertRaises(RuntimeError):
            m.play_round("ROCK")

    def test_ai_win(self):
        m = Match(ai_player=AIPlayer(FixedEngine("PAPER")))
        for _ in range(3):
            m.play_round("ROCK")
        self.assertEqual(m.winner, "AI")

    def test_invalid_move_does_not_mutate(self):
        m = Match()
        with self.assertRaises(ValueError):
            m.play_round("invalid")
        self.assertEqual(m.ai.history.length, 0)

    def test_learning_persists_between_matches(self):
        ai = AIPlayer(FixedEngine("ROCK"))
        Match(ai_player=ai).play_round("PAPER")
        second = Match(ai_player=ai)
        self.assertEqual(second.ai.history.length, 1)
        self.assertEqual(second.player_wins, 0)

    def test_ai_player_reset(self):
        ai = AIPlayer()
        for _ in range(5):
            Match(ai_player=ai).play_round("ROCK")
        ai.reset()
        self.assertEqual(ai.history.length, 0)
        self.assertTrue(all(h == 0 and t == 0 for h, t in ai.engine.stats.values()))

    def test_default_engine_is_hybrid(self):
        self.assertIsInstance(AIPlayer().engine, HybridEngine)


# ---------------------------------------------------------------------------
# Baseline engine (version 1)
# ---------------------------------------------------------------------------
class BaselineTests(unittest.TestCase):
    def test_transitions(self):
        h = HistoryList()
        for move, result in [("ROCK", "AI_WON"), ("PAPER", "PLAYER_WON"), ("ROCK", "TIE")]:
            h.insert(move, result)
        f, r, m = PatternAnalyzer().analyze(h)
        self.assertEqual(f, {"ROCK": 2, "PAPER": 1, "SCISSORS": 0})
        self.assertEqual(r["AI_WON"]["PAPER"], 1)
        self.assertEqual(r["PLAYER_WON"]["ROCK"], 1)
        self.assertEqual(m["ROCK"]["PAPER"], 1)
        self.assertEqual(sum(sum(x.values()) for x in m.values()), 2)

    def test_threshold_and_smoothing(self):
        h = HistoryList()
        engine = AIEngine(random.Random(123))
        self.assertEqual(engine.weights(h), dict.fromkeys(MOVES, 1.0))
        for _ in range(3):
            h.insert("ROCK", "AI_WON")
        self.assertEqual(engine.weights(h), {"ROCK": 14.0, "PAPER": 1.0, "SCISSORS": 1.0})
        engine.choose_move(h)
        self.assertAlmostEqual(sum(engine.last_probabilities.values()), 1)

    def test_repetitive_pattern_improves_prediction(self):
        h = HistoryList()
        for _ in range(20):
            h.insert("ROCK", "AI_WON")
        engine = AIEngine(random.Random(42))
        counts = dict.fromkeys(MOVES, 0)
        for _ in range(2000):
            counts[engine.choose_move(h)] += 1
        self.assertGreater(counts["PAPER"], 1800)
        self.assertGreater(counts["ROCK"], 0)
        self.assertGreater(counts["SCISSORS"], 0)

    def test_uniform_sampling_without_history(self):
        engine = AIEngine(random.Random(42))
        counts = dict.fromkeys(MOVES, 0)
        for _ in range(6000):
            counts[engine.choose_move(HistoryList())] += 1
        for count in counts.values():
            self.assertTrue(1800 < count < 2200)


# ---------------------------------------------------------------------------
# Detectors (each one is a traversal of the linked list)
# ---------------------------------------------------------------------------
def build(pairs):
    h = HistoryList()
    for m, r in pairs:
        h.insert(m, r)
    return h


class DetectorTests(unittest.TestCase):
    def test_after_result(self):
        # after AI_WON he played ROCK twice; last result is AI_WON
        h = build([("PAPER", "AI_WON"), ("ROCK", "TIE"), ("SCISSORS", "AI_WON"),
                   ("ROCK", "PLAYER_WON"), ("PAPER", "AI_WON")])
        self.assertEqual(ev_after_result(h), [2, 0, 0])

    def test_shift_after_result(self):
        # after PLAYER_WON he repeats (+0)
        h = build([("ROCK", "PLAYER_WON"), ("ROCK", "TIE"), ("PAPER", "PLAYER_WON"),
                   ("PAPER", "TIE"), ("SCISSORS", "PLAYER_WON")])
        # shifts after PLAYER_WON: R->R (+0), P->P (+0); last move SCISSORS -> predicts SCISSORS
        self.assertEqual(ev_shift_after_result(h), [0, 0, 2])

    def test_ngram(self):
        h = build([("ROCK", "TIE"), ("PAPER", "TIE"), ("SCISSORS", "TIE"),
                   ("ROCK", "TIE"), ("PAPER", "TIE")])
        self.assertEqual(make_ngram_evidence(2)(h), [0, 0, 1])    # ROCK,PAPER -> SCISSORS
        self.assertIsNone(make_ngram_evidence(5)(h))               # not enough history

    def test_cycle(self):
        h = build([("ROCK", "TIE"), ("PAPER", "TIE"), ("SCISSORS", "TIE"), ("ROCK", "TIE")])
        self.assertEqual(ev_cycle(h), [0, 3, 0])                   # next is PAPER (+1)

    def test_empty_history(self):
        h = HistoryList()
        self.assertIsNone(ev_after_result(h))
        self.assertIsNone(ev_cycle(h))


# ---------------------------------------------------------------------------
# Hybrid engine
# ---------------------------------------------------------------------------
class HybridTests(unittest.TestCase):
    def test_uniform_below_threshold(self):
        e = HybridEngine(random.Random(1))
        h = build([("ROCK", "TIE"), ("ROCK", "TIE")])
        self.assertEqual(e.weights(h), dict.fromkeys(MOVES, 1.0))

    def test_probabilities_sum_to_one(self):
        e = HybridEngine(random.Random(1))
        h = build([("ROCK", "AI_WON")] * 10)
        e.choose_move(h)
        self.assertAlmostEqual(sum(e.last_probabilities.values()), 1.0)

    def test_trust_starts_low_and_grows_with_hits(self):
        e = HybridEngine()
        t0 = e.trust("cycle")
        e.stats["cycle"] = [20.0, 20.0]
        self.assertGreater(e.trust("cycle"), t0)
        e.stats["cycle"] = [7.0, 21.0]                     # exactly chance level
        self.assertAlmostEqual(e.trust("cycle"), 0.0, places=1)

    def test_observe_scores_previous_prediction(self):
        e = HybridEngine(random.Random(3))
        h = HistoryList()
        for _ in range(4):
            h.insert("ROCK", "AI_WON")
        e.choose_move(h)                                    # predictions recorded
        h.insert("ROCK", "AI_WON")                          # the predicted move arrives
        e.observe(h)
        self.assertGreater(e.stats["frequency"][0], 0)
        self.assertEqual(e.stats["frequency"][1], 1)

    def test_strong_pattern_is_exploited_but_not_certain(self):
        e = HybridEngine(random.Random(42))
        h = HistoryList(200)
        counts = dict.fromkeys(MOVES, 0)
        for _ in range(300):
            m = e.choose_move(h)
            counts[m] += 1
            h.insert("ROCK", Round.resolve("ROCK", m))
        self.assertGreater(counts["PAPER"], 300 - 60)       # nearly always the counter
        self.assertGreater(counts["ROCK"] + counts["SCISSORS"], 0)

    def test_random_player_is_not_exploitable(self):
        wins, losses = mean_over_seeds(PureRandom, HybridEngine, 300, range(20))
        self.assertLess(wins, 0.40)
        self.assertLess(losses, 0.40)

    def test_same_seed_same_result(self):
        a = play_rounds(WinStayLoseShift, HybridEngine, 100, seed=7)
        b = play_rounds(WinStayLoseShift, HybridEngine, 100, seed=7)
        self.assertEqual(a, b)


# ---------------------------------------------------------------------------
# Persistence per player
# ---------------------------------------------------------------------------
class PersistenceTests(unittest.TestCase):
    def test_profiles_roundtrip_and_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "data", "profiles.json")
            store = ProfileStore(path)
            ana = store.get("ana")
            for m in ("ROCK", "ROCK", "PAPER", "ROCK", "SCISSORS"):
                move = ana.engine.choose_move(ana.history)
                ana.history.insert(m, Round.resolve(m, move))
            store.save()
            again = ProfileStore(path)
            self.assertEqual([n.value for n in again.get("ana").history],
                             ["ROCK", "ROCK", "PAPER", "ROCK", "SCISSORS"])
            self.assertEqual(len(again.get("luis").history), 0)   # separate profile
            self.assertEqual(again.get("ana").engine.stats.keys(), ana.engine.stats.keys())

    def test_corrupt_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "profiles.json")
            with open(path, "w") as f:
                f.write("{ not json")
            self.assertEqual(ProfileStore(path).profiles, {})

    def test_corrupt_profile_is_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "profiles.json")
            with open(path, "w") as f:
                f.write('{"bad": {"history": [["LIZARD", "TIE"]]}, "ok": {"history": []}}')
            store = ProfileStore(path)
            self.assertNotIn("bad", store.profiles)
            self.assertIn("ok", store.profiles)

    def test_model_history_is_bounded(self):
        model = OpponentModel(max_history=10)
        for _ in range(50):
            model.history.insert("ROCK", "TIE")
        self.assertEqual(model.history.length, 10)


# ---------------------------------------------------------------------------
# Behavior against simulated players (seeded, reproducible)
# ---------------------------------------------------------------------------
class SimulationTests(unittest.TestCase):
    def test_always_rock(self):
        self.assertGreater(mean_over_seeds(AlwaysRock, HybridEngine)[0], 0.95)

    def test_cycle(self):
        self.assertGreater(mean_over_seeds(Cycle, HybridEngine)[0], 0.90)

    def test_win_stay_lose_shift(self):
        self.assertGreater(mean_over_seeds(WinStayLoseShift, HybridEngine)[0], 0.85)

    def test_after_loss_plays_rock(self):
        self.assertGreater(mean_over_seeds(AfterLossPlaysRock, HybridEngine)[0], 0.85)

    def test_frequency_bias(self):
        # optimum against a 50%-rock player is 66.7% wins
        self.assertGreater(mean_over_seeds(BiasedToRock, HybridEngine)[0], 0.52)

    def test_adapts_when_player_changes(self):
        wins, _ = mean_over_seeds(SwitchingPlayer, HybridEngine, rounds=200, tail=50)
        self.assertGreater(wins, 0.90)

    def test_hybrid_beats_baseline_on_cycles(self):
        hyb = mean_over_seeds(Cycle, HybridEngine)[0]
        base = mean_over_seeds(Cycle, AIEngine)[0]
        self.assertGreater(hyb, base + 0.2)

    def test_learning_persists_across_matches(self):
        wins = sum(sum(match_wins_by_index(AlwaysRock, HybridEngine, 10, s)[5:])
                   for s in range(10))
        self.assertGreater(wins / 50, 0.9)         # matches 6-10 are almost all won


# ---------------------------------------------------------------------------
# The opponent logic lives in TWO independent modules (opponent_1: list +
# baseline engine, opponent_2: hybrid engine + profiles) and each one carries
# its own copy of the constants and of Node/HistoryList. These tests make sure
# the copies cannot drift apart and that the pieces work together as in the game
# (game.py builds the list from opponent_1 and the engine from opponent_2).
# ---------------------------------------------------------------------------
class TwoModuleContractTests(unittest.TestCase):
    def setUp(self):
        import opponent_1 as o1
        import opponent_2 as o2
        self.o1, self.o2 = o1, o2

    def test_shared_constants_are_identical(self):
        for name in ("MOVES", "RESULTS", "IDX", "COUNTER"):
            self.assertEqual(getattr(self.o1, name), getattr(self.o2, name), name)

    def test_both_history_lists_behave_identically(self):
        rng = random.Random(5)
        a, b = self.o1.HistoryList(max_size=7), self.o2.HistoryList(max_size=7)
        for _ in range(40):
            move, res = rng.choice(MOVES), rng.choice(("PLAYER_WON", "AI_WON", "TIE"))
            a.insert(move, res)
            b.insert(move, res)
            self.assertEqual((a.to_pairs(), a.length, a.inserted),
                             (b.to_pairs(), b.length, b.inserted))
        self.assertEqual([n.value for n in a.get_last(3)], [n.value for n in b.get_last(3)])
        a.pop_front()
        b.pop_front()
        a.clear()
        b.clear()
        self.assertEqual((a.to_pairs(), a.length, a.inserted), (b.to_pairs(), b.length, b.inserted))
        for h in (a, b):
            with self.assertRaises(ValueError):
                h.insert("LIZARD", "TIE")

    def test_hybrid_decides_the_same_with_either_list_copy(self):
        rng = random.Random(9)
        sequence = [rng.choice(MOVES) for _ in range(60)]
        decisions = []
        for list_cls in (self.o1.HistoryList, self.o2.HistoryList):
            engine, history, out = self.o2.HybridEngine(random.Random(3)), list_cls(200), []
            for move in sequence:
                ai_move = engine.choose_move(history)
                out.append(ai_move)
                history.insert(move, Round.resolve(move, ai_move))
            decisions.append(out)
        self.assertEqual(decisions[0], decisions[1])

    def test_baseline_engine_accepts_either_list_copy(self):
        for list_cls in (self.o1.HistoryList, self.o2.HistoryList):
            h = list_cls()
            for _ in range(5):
                h.insert("ROCK", "AI_WON")
            self.assertIn(self.o1.AIEngine(random.Random(1)).choose_move(h), MOVES)

    def test_game_wiring_uses_both_modules(self):
        ai = AIPlayer()
        self.assertIsInstance(ai.history, self.o1.HistoryList)
        self.assertIsInstance(ai.engine, self.o2.HybridEngine)
        model = self.o2.OpponentModel()                     # what a stored profile gives main.py
        self.assertIsInstance(model.history, self.o2.HistoryList)
        m = Match(ai_player=AIPlayer(model.engine, model.history))
        while not m.finished:
            m.play_round("ROCK")
        self.assertEqual(model.history.length, len(m.rounds))

    def test_modules_do_not_depend_on_pygame_or_game(self):
        import ast
        for module in (self.o1, self.o2):
            with open(module.__file__, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertFalse(imported & {"pygame", "game", "frontend", "ui", "main"},
                             "%s imports %s" % (module.__name__, imported))


# ---------------------------------------------------------------------------
# UI / entry point smoke tests. Pygame is replaced by a mock, so they run
# anywhere. They check logic and that every screen draws without errors; they
# CANNOT check how the window looks (do that by running `python main.py`).
# ---------------------------------------------------------------------------
class UISmokeTests(unittest.TestCase):
    def setUp(self):
        import importlib
        import sys
        from unittest import mock
        self.mock = mock
        self.patcher = mock.patch.dict(sys.modules, {"pygame": mock.MagicMock()})
        self.patcher.start()
        sys.modules["pygame"].font.SysFont.return_value.size.return_value = (0, 0)
        sys.modules.pop("frontend.ui", None)
        self.ui = importlib.import_module("frontend.ui")

    def tearDown(self):
        import sys
        sys.modules.pop("frontend.ui", None)
        self.patcher.stop()

    def test_every_screen_draws(self):
        gui = self.ui.PygameInterface(player_name="Ana")
        for state in ("menu", "instructions", "game"):
            gui.set_state(state)
            gui.draw()
        gui.new_match()
        while not gui.match.finished:
            gui.play("ROCK")
            gui.draw()                       # result screen
            gui.next_screen()
        gui.draw()                           # end screen
        self.assertEqual(gui.state, "end")
        self.assertGreaterEqual(gui.ai.history.length, 3)

    def test_end_screen_works_with_any_engine(self):
        """Regression: the UI used to need engine.analyzer / engine.last_probabilities,
        which the standalone HybridEngine (and any custom engine) does not have."""
        gui = self.ui.PygameInterface(ai_player=AIPlayer(FixedEngine("ROCK")))
        gui.new_match()
        while not gui.match.finished:
            gui.play("PAPER")
            gui.next_screen()
        gui.draw()
        self.assertEqual(gui.state, "end")

    def test_reset_learning_clears_in_place(self):
        ai = AIPlayer()
        gui = self.ui.PygameInterface(ai_player=ai)
        gui.new_match()
        gui.play("ROCK")
        gui.reset_learning()
        self.assertIs(gui.ai, ai)
        self.assertEqual(ai.history.length, 0)

    def test_main_saves_profile_on_exit_and_reloads_it(self):
        import main as entry
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "profiles.json")
            outer = self

            class FakeGUI:
                def __init__(self, ai_player, player_name):
                    self.ai = ai_player

                def run(self):
                    for _ in range(4):
                        outer_move = self.ai.engine.choose_move(self.ai.history)
                        self.ai.history.insert("ROCK", Round.resolve("ROCK", outer_move))

            with self.mock.patch.object(entry, "DATA_FILE", path), \
                    self.mock.patch.object(self.ui, "PygameInterface", FakeGUI):
                self.assertEqual(entry.main(["--player", "Ana"]), 0)
                self.assertTrue(os.path.exists(path))
                self.assertEqual(len(ProfileStore(path).get("Ana").history), 4)
                entry.main(["--player", "Ana"])                     # 4 more rounds
                self.assertEqual(len(ProfileStore(path).get("Ana").history), 8)
                self.assertEqual(len(ProfileStore(path).get("Luis").history), 0)

    def test_no_save_flag_writes_nothing(self):
        import main as entry
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "profiles.json")

            class FakeGUI:
                def __init__(self, ai_player, player_name): pass
                def run(self): pass

            with self.mock.patch.object(entry, "DATA_FILE", path), \
                    self.mock.patch.object(self.ui, "PygameInterface", FakeGUI):
                entry.main(["--no-save"])
            self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main(verbosity=1)
