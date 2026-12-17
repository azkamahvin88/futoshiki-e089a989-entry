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
        t = (peers, units)
        _TABLES[n] = t
    return t


def solve(n, givens, ineqs):
    peers, units = tables(n)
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
        inq = bytearray(m)
        for i in queue:
            inq[i] = 1
        while queue:
            i = queue.pop()
            inq[i] = 0
            mask = d[i]
            if not mask:
                return False
            if not mask & (mask - 1):  # singleton: clear peers
                for p in peers[i]:
                    pm = d[p]
                    if pm & mask:
                        nm = pm ^ mask
                        if not nm:
                            return False
                        d[p] = nm
                        if not inq[p]:
                            inq[p] = 1
                            queue.append(p)
            lo = (mask & -mask).bit_length()  # smallest candidate value
            if lo > 1 or succ[i]:
                keep = full ^ ((1 << lo) - 1)  # values > lo
                for s in succ[i]:
                    sm = d[s]
                    nm = sm & keep
                    if nm != sm:
                        if not nm:
                            return False
                        d[s] = nm
                        if not inq[s]:
                            inq[s] = 1
                            queue.append(s)
            hi = mask.bit_length()  # largest candidate value
            if pred[i]:
                keep = (1 << (hi - 1)) - 1  # values < hi
                for p in pred[i]:
                    pm = d[p]
                    nm = pm & keep
                    if nm != pm:
                        if not nm:
                            return False
                        d[p] = nm
                        if not inq[p]:
                            inq[p] = 1
                            queue.append(p)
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
        for i, mask in enumerate(d):
            count = mask.bit_count()
            if 1 < count < best_count or (
                    count == best_count and count > 1
                    and degree[i] > best_degree):
                best = i
                best_count = count
                best_degree = degree[i]
                if count == 2 and degree[i] == 4:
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
    out_lines = []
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
        for r in range(n):
            out_lines.append(" ".join(map(str, grid[r * n:(r + 1) * n])))
    return ("\n".join(out_lines) + "\n").encode()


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
