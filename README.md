[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/azkamahvin88/futoshiki-e089a989-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/azkamahvin88/futoshiki-e089a989-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz: Fastest Inequality Grid Solver

[![make.fun requirements](https://img.shields.io/badge/make.fun-requirements-blue)](https://make.fun/api/competitions/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/requirements)

Entry for the make.fun competition
`u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989`
(program/v1, `main.py`, free entry, deadline 2026-12-21T01:00Z).

Reads a batch of Futoshiki puzzles (T up to 32, N 4..8) from
`/input/<id>.in` (or `MAKEFUN_INPUT_DIR`) and writes solved grids to
`/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`); run by hand it also reads
stdin and writes stdout.

## Solver

- Bitmask candidate domains per cell (bit v-1 = value v).
- Queue-driven propagation: a singleton clears its row/column peers, and
  each inequality a < b trims a below max(b) and b above min(a), carrying
  bounds through empty cells (exact arc consistency for strict inequality;
  seeding the queue with every cell derives chain bounds for free).
- Hidden singles in every row/column assigned whenever the queue drains.
- Branching on the minimum-remaining-values cell (inequality degree breaks
  ties), copying the small domain list per guess.

Deterministic, standard library only, no network.
