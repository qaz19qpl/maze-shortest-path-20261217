"""Fastest maze shortest-path solver.

Reads every maze from the single file in the input directory and writes
one answer per maze (fewest moves from S to E, or -1) to the matching
file in the output directory.

Two searches, chosen by wall density:

* Dense mazes (at least 40% walls: perfect mazes, dense random walls)
  use bidirectional breadth-first search over a flat bytearray grid,
  one level at a time, always expanding the smaller frontier.  A wall
  border is padded around the grid (the newline ending each row is the
  right-hand wall column), so a cell is one integer index and its
  neighbours are index-1, index+1, index-stride and index+stride with
  no bounds checks.  Cells reached from S are marked 1, from E marked
  2; the first step onto the other side's mark gives the distance as
  the sum of the two frontier depths plus that step.  This is fast
  when frontiers stay narrow, and it proves "no path" as soon as the
  smaller side's whole region is explored.

* Open mazes use the same bidirectional search over Python integers
  as bit sets: one bit per cell (the newline column is a wall bit, so
  shifts never wrap a row), and a whole frontier expands with four
  shifts and a mask, in C.  That wins while frontiers are wide, but
  its cost per level is the grid size, so on a long thin corridor it
  would crawl.  Every 32 rounds the frontier widths are checked; if
  both are far below the break-even width for the grid size, the
  search converts its state to the byte grid and finishes as a plain
  level-by-level list search from the S frontier (cells already
  reached from E are simply open cells again for that finish).
"""

import os

_NEWLINE_TO_WALL = bytes.maketrans(b"\n", b"#")
_TO_BITS = bytes.maketrans(b"#.\nSE", b"01011")
_BITS_TO_GRID = bytes.maketrans(b"01", b"#.")


def _list_bidir(maze, start, goal, stride):
    """Bidirectional BFS on a padded byte grid; start/goal unpadded."""
    pad = b"#" * stride
    grid = bytearray(pad + maze.translate(_NEWLINE_TO_WALL) + pad)
    start += stride
    goal += stride
    grid[start] = 1
    grid[goal] = 2
    # fa/fb: frontiers, ma/mb: their markers, da/db: their depths.
    # The side in fa expands next; roles swap when fb is smaller.
    fa = [start]
    fb = [goal]
    ma = 1
    mb = 2
    da = 0
    db = 0
    g = grid
    w = stride
    while fa and fb:
        nxt = []
        append = nxt.append
        for u in fa:
            v = u - 1
            c = g[v]
            if c == 46:
                g[v] = ma
                append(v)
            elif c == mb:
                return da + db + 1
            v = u + 1
            c = g[v]
            if c == 46:
                g[v] = ma
                append(v)
            elif c == mb:
                return da + db + 1
            v = u - w
            c = g[v]
            if c == 46:
                g[v] = ma
                append(v)
            elif c == mb:
                return da + db + 1
            v = u + w
            c = g[v]
            if c == 46:
                g[v] = ma
                append(v)
            elif c == mb:
                return da + db + 1
        fa = nxt
        da += 1
        if len(fb) < len(fa):
            fa, fb = fb, fa
            ma, mb = mb, ma
            da, db = db, da
    return -1


def _list_finish(grid, front, goal, stride, depth):
    """Plain level BFS on a padded byte grid from a known frontier."""
    g = grid
    w = stride
    while front:
        nxt = []
        append = nxt.append
        depth += 1
        for u in front:
            v = u - 1
            if g[v] != 35:
                if v == goal:
                    return depth
                g[v] = 35
                append(v)
            v = u + 1
            if g[v] != 35:
                if v == goal:
                    return depth
                g[v] = 35
                append(v)
            v = u - w
            if g[v] != 35:
                if v == goal:
                    return depth
                g[v] = 35
                append(v)
            v = u + w
            if g[v] != 35:
                if v == goal:
                    return depth
                g[v] = 35
                append(v)
        front = nxt
    return -1


def _bit_bidir(maze, start, goal, stride):
    """Bidirectional BFS over integer bit sets, with a list finish."""
    n = len(maze)
    avail = int(maze.translate(_TO_BITS), 2)
    fa = 1 << (n - 1 - start)
    fb = 1 << (n - 1 - goal)
    seen_b = fb
    avail ^= fa | fb
    da = 0
    db = 0
    w = stride
    while True:
        raw = (fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)
        if raw & seen_b:
            return da + db + 1
        fa = raw & avail
        if not fa:
            return -1
        avail ^= fa
        da += 1
        raw = (fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)
        if raw & fa:
            return da + db + 1
        fb = raw & avail
        if not fb:
            return -1
        avail ^= fb
        seen_b |= fb
        db += 1
        if not da & 31 and n > 4000:
            pa = fa.bit_count()
            pb = fb.bit_count()
            if pa * 2000 < n and pb * 2000 < n and pa * 2 < da and pb * 2 < db:
                break
    # Frontiers are narrow and the path is long: finish with lists.
    # Unreached cells plus everything reached from E are open again;
    # the S frontier keeps its depth, so distances stay exact.
    remaining = avail | seen_b
    grid_bytes = format(remaining, "b").zfill(n).encode().translate(_BITS_TO_GRID)
    pad = b"#" * w
    grid = bytearray(pad + grid_bytes + pad)
    front_bytes = format(fa, "b").zfill(n).encode()
    front = []
    i = front_bytes.find(b"1")
    while i >= 0:
        front.append(i + w)
        i = front_bytes.find(b"1", i + 1)
    return _list_finish(grid, front, goal + w, w, da)


def solve(maze):
    """Return the shortest S-to-E distance in one maze, or -1."""
    nl = maze.find(b"\n")
    width = nl if nl >= 0 else len(maze)
    stride = width + 1
    start = maze.find(b"S")
    goal = maze.find(b"E")
    cells = len(maze) - maze.count(b"\n")
    if maze.count(b"#") * 5 >= cells * 2:
        return _list_bidir(maze, start, goal, stride)
    return _bit_bidir(maze, start, goal, stride)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    answers = [str(solve(maze)) for maze in data.rstrip(b"\n").split(b"\n\n")]
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as f:
        f.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
