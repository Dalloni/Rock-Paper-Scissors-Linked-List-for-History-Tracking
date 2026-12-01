# Simulation results

The *Baseline AI* is the opponent_1 and *Hybrid AI* opponent_2, and can reproduce them with `python experiments/simulate.py`.

## 1. AI vs simulated players (200 rounds per game, mean of 20 seeds)

| Simulated player | Baseline AI wins % | Hybrid AI wins % | Hybrid AI loses % |
|---|---:|---:|---:|
| Always Rock | 97.9 | 98.7 | 0.7 |
| Cycle R-P-S | 47.5 | 98.3 | 0.8 |
| Win-stay / lose-shift | 35.1 | 96.1 | 1.7 |
| After losing plays Rock | 71.5 | 96.2 | 1.6 |
| 50% Rock bias | 51.1 | 59.6 | 19.1 |
| Rock x100, then Paper (last 50 rounds) | 58.4 | 100.0 | 0.0 |
| Pure random | 33.0 | 33.4 | 33.0 |

A random player gives about 33% wins / 33% losses / 33% ties: no engine can beat
randomness, and it is the expected result.

## 2. Learning across best-of-five matches (hybrid; one shared AIPlayer; 100 runs)

Percentage of matches won by the AI.

| Simulated player | Match 1 | Matches 2-3 | Matches 4-10 |
|---|---:|---:|---:|
| Always Rock | 92.0 | 100.0 | 100.0 |
| Cycle R-P-S | 91.0 | 100.0 | 100.0 |
| Win-stay / lose-shift | 58.0 | 94.5 | 99.0 |
| After losing plays Rock | 56.0 | 84.0 | 96.7 |
| 50% Rock bias | 67.0 | 81.0 | 87.6 |

## 3. Opponent vs opponent (hybrid vs baseline, 10 x 1000 rounds)

| Hybrid wins % | Baseline wins % | Ties % |
|---:|---:|---:|
| 33.7 | 32.9 | 33.4 |

## 4. Cost per decision

| History size | ms per decision (hybrid) | ms per decision (baseline) |
|---:|---:|---:|
| 50 | 0.041 | 0.009 |
| 100 | 0.070 | 0.015 |
| 200 | 0.125 | 0.027 |
| 1000 | 0.615 | 0.128 |
