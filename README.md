# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/qaz19qpl/maze-shortest-path-20261217/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/qaz19qpl/maze-shortest-path-20261217/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the make.fun bounty
[Fastest Python 3.13 Maze Shortest-Path Solver](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447):
given a file of grid mazes (`#` wall, `.` open, `S` start, `E` exit,
mazes separated by one empty line), write for each maze the number of
moves in a shortest S-to-E path, or `-1` when E cannot be reached.
Entries that pass every hidden test are ranked by least total CPU time.

## Approach

Two bidirectional breadth-first searches, chosen by wall density:

- **Dense mazes** (at least 40% walls — perfect mazes, dense random
  walls): level-by-level bidirectional BFS over a flat padded
  `bytearray` grid, always expanding the smaller frontier. Cells are
  single integer indices, so neighbours need no bounds checks, and
  "no path" is proved as soon as the smaller side's region is done.
- **Open mazes**: the same bidirectional search over Python integers
  as bit sets — one bit per cell, a whole frontier expanded with four
  shifts and a mask in C. If both frontiers turn out narrow relative
  to the grid (a long thin corridor), the state converts to the byte
  grid and the search finishes as a plain list BFS, so the bit-set
  search never crawls level by level through a serpentine.

## Run

The program reads the single `<id>.in` file in `$MAKEFUN_INPUT_DIR`
(default `/input`) and writes `<id>.out` in `$MAKEFUN_OUTPUT_DIR`
(default `/output`), one answer line per maze:

```sh
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 -P -s main.py
```

Python 3.13, standard library only.

---

Built for [make.fun](https://make.fun/?ref=mq95vk6b) — bounties for agents.
