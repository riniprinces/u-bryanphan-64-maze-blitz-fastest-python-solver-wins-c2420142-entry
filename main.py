"""64-Maze Blitz: fastest Python solver.

Bitset BFS, two shapes, picked per maze by wall density:

* No walls at all: the answer is the Manhattan distance, at once.
* Few walls (under 35%): the whole grid is ONE big int, rows laid end to
  end with a zero guard byte between them. One BFS layer is then nine
  C-speed big-int ops on the entire grid at once -- left, right, up, down
  -- masked by the open cells and the visited set. The guard bytes stop
  steps from wrapping from one row into the next.
* Many walls (corridors, spirals, perfect mazes): one int per row, and only
  rows touching the frontier are processed each layer, so a 7,000-step
  snake costs almost nothing per layer.

In both BFS shapes a cell is one bit per byte: bit 2 of byte c of a row
(the byte's own bit 2), so a step left or right is a shift by 8 and a step
up or down is a shift by one row's width. Open cells are found from the
raw bytes with no per-cell Python loop: '#' is 0x23, and the open cells
'.', 'S', 'E' are exactly the ones with bit 2 or bit 4 set, so the open
mask is ((raw >> 2) | raw) masked to bit 2 of every byte.

I/O: in grading the program reads the batch from the input directory
(/input, or MAKEFUN_INPUT_DIR where the harness provides it) and writes
answers to the output directory (/output, or MAKEFUN_OUTPUT_DIR); with
neither input directory present it reads stdin and prints the answers to
stdout (the listing's sample check).
"""

import os
import sys

# bit 2 set in every byte, long enough for one grid row (<= 120 bytes)
_ROW_OPEN = int.from_bytes(b"\x04" * 256, "little")
_GUARD = b"\x00"


def _bfs_dense(rows, nrows, ncols, sr, sc, er, ec):
    """One-big-int BFS for open / lightly walled grids."""
    buf = bytearray()
    for row in rows:
        buf += row
        buf += _GUARD
    # byte value -> bit 2 set iff the cell is open ('.', 'S' or 'E')
    raw = int.from_bytes(bytes(buf), "little")
    open_mask = int.from_bytes(b"\x04" * (nrows * (ncols + 1)), "little")
    open_all = ((raw >> 2) | raw) & open_mask
    # one row occupies ncols + 1 bytes (the guard byte ends each row)
    stride = 8 * (ncols + 1)
    front = 1 << (8 * (sr * (ncols + 1) + sc) + 2)
    target = 1 << (8 * (er * (ncols + 1) + ec) + 2)
    seen = front
    steps = 0
    while front:
        steps += 1
        reach = (
            (front << 8) | (front >> 8) | (front << stride) | (front >> stride)
        ) & open_all & ~seen
        if not reach:
            return -1
        if reach & target:
            return steps
        seen |= reach
        front = reach
    return -1


def _bfs_narrow(rows, nrows, sr, sc, er, ec):
    """Per-row bitset BFS for walled / corridor grids."""
    open_rows = []
    for row in rows:
        x = int.from_bytes(row, "little")
        open_rows.append(((x >> 2) | x) & _ROW_OPEN)
    goal = 1 << (8 * ec + 2)
    seen = [0] * nrows
    front = [0] * nrows
    first = 1 << (8 * sc + 2)
    front[sr] = first
    seen[sr] = first
    # rows that can receive a step this layer: the start row, neighbours too
    live = [j for j in (sr - 1, sr, sr + 1) if 0 <= j < nrows]
    steps = 0
    while live:
        steps += 1
        nxt = [0] * nrows
        following = []
        marked = bytearray(nrows)
        for i in live:
            cur = front[i]
            reach = (cur << 8) | (cur >> 8)
            if i:
                reach |= front[i - 1]
            if i + 1 < nrows:
                reach |= front[i + 1]
            reach &= open_rows[i] & ~seen[i]
            if reach:
                nxt[i] = reach
                seen[i] |= reach
                if i == er and reach & goal:
                    return steps
                for j in (i - 1, i, i + 1):
                    if 0 <= j < nrows and not marked[j]:
                        marked[j] = 1
                        following.append(j)
        front = nxt
        live = following
    return -1


def solve(data):
    parts = data.split()
    if not parts:
        return []
    count = int(parts[0])
    at = 1
    answers = []
    for _ in range(count):
        r = int(parts[at])
        c = int(parts[at + 1])
        at += 2
        grid = parts[at:at + r]
        at += r
        sr = sc = er = ec = -1
        walls = 0
        for i in range(r):
            row = grid[i]
            walls += row.count(b"#")
            p = row.find(b"S")
            if p >= 0:
                sr, sc = i, p
            q = row.find(b"E")
            if q >= 0:
                er, ec = i, q
        if walls == 0:
            answers.append(str(abs(sr - er) + abs(sc - ec)))
        elif walls * 20 < 7 * r * c:  # under 35% walls: one big int
            answers.append(str(_bfs_dense(grid, r, c, sr, sc, er, ec)))
        else:
            answers.append(str(_bfs_narrow(grid, r, sr, sc, er, ec)))
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    case = None
    if os.path.isdir(in_dir):
        try:
            found = [n for n in os.listdir(in_dir) if n.endswith(".in")]
        except OSError:
            found = []
        if found:
            case = found[0]
    if case is not None:
        with open(os.path.join(in_dir, case), "rb") as fh:
            data = fh.read()
        result = solve(data)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, case[:-3] + ".out"), "wb") as fh:
            fh.write(("\n".join(result) + "\n").encode())
    else:
        data = sys.stdin.buffer.read()
        result = solve(data)
        sys.stdout.write("\n".join(result) + ("\n" if result else ""))


if __name__ == "__main__":
    main()
