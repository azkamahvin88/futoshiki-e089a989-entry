"""Futoshiki Blitz solver: queue-propagated bitmask domains, hidden singles, MRV.

Each cell's candidates are a bitmask (bit v-1 = value v). A work queue holds
cells whose domain shrank; processing a cell removes its value from row/column
peers when it is a singleton and pushes inequality bounds through empty cells
(for a < b: a keeps only values below max(b), b only values above min(a) --
exact arc consistency for a strict inequality, and seeding the queue with
every cell derives chain bounds such as a < b < c => a <= N-2 for free).
When the queue drains, hidden singles in each row/column are assigned and
propagation resumes; only then does search branch on the cell with the fewest
candidates left (ties broken by inequality degree), copying the domain list.
"""
import os
import sys

sys.setrecursionlimit(10000)

_TABLES = {}
# Masks are at most 8 bits wide: a table lookup beats int.bit_count()
# method calls in the MRV scan.
_POPCOUNT = tuple(bin(i).count("1") for i in range(256))


def tables(n):
    t = _TABLES.get(n)
    if t is None:
        peers = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple(
                    [r * n + cc for cc in range(n) if cc != c] +
                    [rr * n + c for rr in range(n) if rr != r]))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        full = (1 << n) - 1
        # keep_above[v]: values > v; keep_below[v]: values < v (v in 1..n)
        keep_above = [full ^ ((1 << v) - 1) for v in range(n + 1)]
        keep_below = [(1 << (v - 1)) - 1 if v else 0 for v in range(n + 1)]
        t = (peers, units, keep_above, keep_below)
        _TABLES[n] = t
    return t


def solve(n, givens, ineqs):
    peers, units, keep_above, keep_below = tables(n)
    m = n * n
    full = (1 << n) - 1
    succ = [[] for _ in range(m)]   # succ[a]: cells that must exceed a
    pred = [[] for _ in range(m)]   # pred[b]: cells that must be below b
    for a, b in ineqs:
        succ[a].append(b)
        pred[b].append(a)
    succ = [tuple(s) for s in succ]
    pred = [tuple(p) for p in pred]
    degree = [len(succ[i]) + len(pred[i]) for i in range(m)]
    dom = [full] * m
    for i, v in enumerate(givens):
        if v:
            dom[i] = 1 << (v - 1)

    def propagate(d, queue):
        # Local bindings for the hot loop; bounds are only computed for
        # cells that actually have inequality neighbours, and the keep
        # masks come from precomputed tables instead of shift arithmetic.
        inq = bytearray(m)
        for i in queue:
            inq[i] = 1
        append = queue.append
        pop = queue.pop
        peers_l = peers
        succ_l = succ
        pred_l = pred
        above = keep_above
        below = keep_below
        while queue:
            i = pop()
            inq[i] = 0
            mask = d[i]
            if not mask:
                return False
            if not mask & (mask - 1):  # singleton: clear peers
                for p in peers_l[i]:
                    pm = d[p]
                    if pm & mask:
                        nm = pm ^ mask
                        if not nm:
                            return False
                        d[p] = nm
                        if not inq[p]:
                            inq[p] = 1
                            append(p)
            s_list = succ_l[i]
            if s_list:
                # smallest candidate value; successors must exceed it
                keep = above[(mask & -mask).bit_length()]
                for s in s_list:
                    sm = d[s]
                    nm = sm & keep
                    if nm != sm:
                        if not nm:
                            return False
                        d[s] = nm
                        if not inq[s]:
                            inq[s] = 1
                            append(s)
            p_list = pred_l[i]
            if p_list:
                # largest candidate value; predecessors must stay below it
                keep = below[mask.bit_length()]
                for p in p_list:
                    pm = d[p]
                    nm = pm & keep
                    if nm != pm:
                        if not nm:
                            return False
                        d[p] = nm
                        if not inq[p]:
                            inq[p] = 1
                            append(p)
        return True

    def hidden_singles(d):
        """Assign values that fit in one cell of a row/column.

        Returns the list of changed cells, or None on contradiction (a value
        fits nowhere in a unit, or two such values share one cell).
        """
        changed = []
        for unit in units:
            once = 0
            twice = 0
            for i in unit:
                mask = d[i]
                twice |= once & mask
                once |= mask
            if once != full:
                return None
            hid = once & ~twice
            if hid:
                for i in unit:
                    mask = d[i]
                    inter = mask & hid
                    if inter and inter != mask:
                        if inter & (inter - 1):
                            return None
                        d[i] = inter
                        changed.append(i)
        return changed

    def search(d):
        while True:
            changed = hidden_singles(d)
            if changed is None:
                return None
            if not changed:
                break
            if not propagate(d, changed):
                return None
        best = -1
        best_count = n + 1
        best_degree = -1
        degree_l = degree
        popcount = _POPCOUNT
        for i, mask in enumerate(d):
            count = popcount[mask]
            if 1 < count < best_count or (
                    count == best_count and count > 1
                    and degree_l[i] > best_degree):
                best = i
                best_count = count
                best_degree = degree_l[i]
                if count == 2 and best_degree == 4:
                    break
        if best < 0:
            return d
        mask = d[best]
        while mask:
            bit = mask & -mask
            mask ^= bit
            nd = d[:]
            nd[best] = bit
            if propagate(nd, [best]):
                result = search(nd)
                if result is not None:
                    return result
        return None

    if not propagate(dom, list(range(m))):
        return None
    result = search(dom)
    if result is None:
        return None
    return [mask.bit_length() for mask in result]


def run(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos = 0
    t = nums[pos]
    pos += 1
    out = bytearray()
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        grid = solve(n, givens, ineqs)
        # Values are single digits (1..8): build each row as bytes
        # directly instead of allocating a str per cell.
        width = 2 * n - 1
        spaces = b" " * (n - 1)
        for r in range(n):
            line = bytearray(width)
            line[0::2] = bytes(v + 48 for v in grid[r * n:(r + 1) * n])
            line[1::2] = spaces
            out += line
            out.append(10)
    return bytes(out)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    except OSError:
        names = []
    if names:
        os.makedirs(out_dir, exist_ok=True)
        for name in sorted(names):
            with open(os.path.join(in_dir, name), "rb") as fh:
                data = fh.read()
            with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
                fh.write(run(data))
    else:
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.buffer.write(run(data))


if __name__ == "__main__":
    main()
