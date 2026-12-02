# Opponent algorithm: pseudocode, complexity and justification

Team 2 · Rock Paper Scissors · Computer Sciences I (2026-III)

This document feeds the "Data Structure and Algorithm Description", "Design
Decisions" and "Results and Testing" sections of the technical report. The
code is in `src/opponent_1.py` (linked list + baseline engine) and `src/opponent_2.py`
(hybrid engine + profiles); the numbers come from `experiments/simulate.py`
(see `results/simulation_results.md`).

## 1. Decision pipeline

```
player history  ->  linked list  ->  pattern detectors  ->  learned trust
                ->  weights  ->  weighted sampling  ->  counter-move
```

The assignment asks for *pattern recognition from player history with
weighted randomization*, using a *linked list* that is traversed to detect
patterns and exploited with the counter-choice. Each stage maps to one of
those requirements.

## 2. Linked list

```
STRUCTURE Node:        value: MOVE; result: RESULT; next: Node or NULL
STRUCTURE HistoryList: head, tail: Node or NULL; length, inserted: integer; max_size

FUNCTION insert(value, result):
    IF value not in MOVES OR result not in RESULTS: ERROR
    node <- Node(value, result, NULL)
    IF tail = NULL: head <- node ELSE tail.next <- node
    tail <- node;  length <- length + 1;  inserted <- inserted + 1
    IF max_size != NULL AND length > max_size: pop_front()

FUNCTION pop_front():
    node <- head
    IF node = NULL: RETURN NULL
    head <- node.next
    IF head = NULL: tail <- NULL
    length <- length - 1
    RETURN node

FUNCTION last_nodes(k):        # singly linked: walk from head
    skip <- max(0, length - k)
    FOR i, node IN traversal(head): IF i >= skip: YIELD node
```

Why a linked list: the history only grows at the end (O(1) with a tail
pointer) and the oldest round is dropped from the front (O(1)); every
algorithm reads it sequentially, so random access is never needed. The
`max_size` window (200 rounds) bounds memory and lets the AI forget old
behavior when a player changes habits.

## 3. Pattern detectors (each one traverses the list)

Every detector returns `counts[3]`, how many times each move (ROCK, PAPER,
SCISSORS) FOLLOWED the current context, or `NULL` if there is no evidence.

```
frequency(h, window=20):        counts[m] <- occurrences of m in the last 20 rounds
after_result(h):                FOR node IN h: IF node.next != NULL AND node.result = h.tail.result:
                                                   counts[node.next.value]++
after_move(h):                  same, but with node.value = h.tail.value
shift_after_result(h):          FOR node with node.result = h.tail.result:
                                    shifts[(idx(node.next) - idx(node)) mod 3]++
                                counts[(idx(h.tail) + s) mod 3] <- shifts[s]
ngram(h, k):                    context <- values of the last k nodes
                                FOR each start node: IF the next k values equal context
                                                        AND a following node exists:
                                                            counts[following.value]++
cycle(h, window=9):             steps[(idx(node) - idx(previous)) mod 3]++  (last 10 nodes)
                                counts[(idx(h.tail) + s) mod 3] <- steps[s]
```

What each one captures: `frequency` = favorite move; `after_result` = "after
losing he plays Rock"; `shift_after_result` = win-stay / lose-shift for any
move; `after_move`/`ngram2`/`ngram3` = sequences; `cycle` = R→P→S rotations
(step +1), repeating (+0) or reverse (+2).

Smoothing: `p(m) = (counts[m] + 1) / (sum(counts) + 3)`, so one observation
is not read as certainty.

## 4. Learned trust and weighted randomization

```
FUNCTION trust(d):             rel <- (hits[d] + 1) / (trials[d] + 2)
                               RETURN max(0, (rel - 1/3) / (2/3))     # chance level -> 0

FUNCTION observe(history):     # at the start of each decision
    IF a round arrived since the last prediction (history.inserted = pending_inserted + 1):
        FOR each detector d with a pending distribution p_d:
            hits[d]   += 1/|argmax p_d| IF the real move is in argmax p_d ELSE 0
            trials[d] += 1

FUNCTION weights(history):
    IF history.length < 3: RETURN {1, 1, 1}                  # uniform
    total[m] <- BASE (0.05) for each move
    FOR each detector d with evidence:
        total[m] += trust(d) * p_d(m)
    RETURN { m: total[m] ^ SHARPNESS (3) }

FUNCTION choose_move(history):
    observe(history)
    w <- weights(history)
    predicted <- weighted_sample(w)           # roulette wheel
    remember p_d of every detector and history.inserted
    RETURN counter(predicted)                 # PAPER beats ROCK, SCISSORS beats PAPER, ROCK beats SCISSORS

FUNCTION weighted_sample(w):
    target <- random() * sum(w);  acc <- 0
    FOR (move, weight) IN w: acc += weight; IF target < acc: RETURN move
```

Properties:

* **No exploitable randomness is wasted**: against a random player every
  detector hovers at chance level, trust is about 0, weights are about equal
  and the AI plays almost uniformly. Strong patterns get a large weight and
  sharpening (`^3`) makes the prediction very likely but never certain.
* **It learns which method works for each player**: trust is measured per
  detector from real outcomes, so the AI relies on n-grams for one player and
  on win-stay/lose-shift for another.
* **The AI never cheats**: the decision is computed before the current move
  is inserted into the list (tested: `engine.seen_lengths == 0..n`).

## 5. Complexity

Let `n` be the history length (at most `max_size`, 200 in the game) and `D = 7`
the number of detectors.

| Operation | Time | Extra space |
|---|---|---|
| `insert`, `pop_front`, `clear` | O(1) | O(1) |
| iteration, `last_nodes(k)`, `to_pairs` | O(n) | O(1) |
| each detector (frequency, after_result, after_move, shift, cycle) | O(n) | O(1) (3-vectors) |
| n-gram detector of order k | O(n·k) | O(k) |
| `observe` | O(D) | O(D) |
| `weights` + `weighted_sample` | O(D·n) + O(1) | O(D) |
| **`choose_move` (whole decision)** | **O(n)** (D and k are constants) | O(D) |
| Save/load one profile | O(n) | O(n) |
| History storage | | O(n), bounded by `max_size` |

Measured cost per decision (`results/simulation_results.md`, section 4):
0.05 ms at n = 50, 0.17 ms at n = 200, 0.78 ms at n = 1000 — linear growth,
and far below one frame (16 ms). Because `n ≤ 200`, the cost is effectively
constant in the game.

Trade-off: the list is singly linked, so reading "the last k rounds" costs
O(n) instead of O(k). A doubly linked list would make that O(k), but with
n ≤ 200 the saving is negligible and the simpler structure is easier to
explain and test.

## 6. Evolution of the design (for "Challenges and Solutions")

1. **Version 1 (`AIEngine`)** — one pass computing frequencies and transitions
   after the last result and last move, fixed weights `1 + 3·result + 2·move +
   1·frequency`, roulette sampling. It satisfies *weighted randomization* but
   cannot see rotations or win-stay/lose-shift: the weights mix signals that
   are individually informative (about 48% wins against a cycle player, 35%
   against win-stay/lose-shift).
2. **Hybrid (`HybridEngine`)** — keeps the same interface and the same roulette,
   but replaces fixed weights with relative detectors (shift, cycle, n-grams)
   and weights learned from each detector's real accuracy.
3. **Per-player profiles** — the history and the trust values are stored per
   player name (`ProfileStore`), so several people never contaminate each
   other and the AI keeps learning between matches (a best-of-five alone has
   too little data).

## 7. Limitations (state them in the report)

* Results use simulated players with known behavior; real humans are noisier
  and these numbers are not a prediction of win rate against people.
* Against a random player no algorithm beats about 33% wins; this is expected.
* The detectors are fixed; a player who deliberately studies the AI can still
  look for patterns it does not model.
* The graphical interface was exercised with a mocked Pygame in the automated
  tests; the real window must be checked by running the game.
