# SPDX-License-Identifier: MIT
"""Fastest multi-source Dijkstra for the 32 Road Networks bounty.

Reads the single case in /input/<id>.in and writes one
"<reachable> <distance sum>" line per map to /output/<id>.out.

Speed choices, all measured against the practice case and synthetic
maps shaped like the hidden ones (dense, grid, chain, zero-length):

* The whole input is parsed in one C-level pass with
  ``list(map(int, data.split()))``; that beat a hand-written scanner
  and a list comprehension.
* Roads are stored packed in one int, ``(weight << 13) | target``
  (targets are < 5000 < 8192), in plain adjacency lists.  Packed
  adjacency beat flat counting-sort arrays and tuple edges.
* Heap entries are packed too, ``(distance << 13) | node``, and the
  heap comes from ``_heapq`` (the C module) so importing it does not
  compile ``heapq.py`` on every run.
* Dense maps (more roads than node pairs, so most roads are parallel
  duplicates) collapse to a min-weight matrix and an O(N^2) Dijkstra
  with no heap at all.
* Small-weight maps use Dial's bucket Dijkstra (circular buckets,
  width a power of two above the largest road length), which is
  much cheaper than heap pushes on grids and zero-length roads.
  A safety budget switches back to the heap if distances run far
  (a long small-weight chain), so buckets can never crawl.
* Reachable count and distance sum are accumulated as nodes settle,
  so there is no final scan over all nodes, and the search stops
  as soon as every node has settled.
* The cyclic garbage collector is disabled: the program builds only
  acyclic lists and ints, and GC bookkeeping was measurable.
"""

import gc
from _heapq import heapify, heappop, heappush
from os import listdir

gc.disable()

INF = 1 << 62


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as handle:
        data = handle.read()
    a = list(map(int, data.split()))

    out = []
    i = 1
    for _ in range(a[0]):
        n, m, s = a[i], a[i + 1], a[i + 2]
        i += 3
        hubs = a[i:i + s]
        i += s
        start = i
        end = i + 3 * m
        i = end

        dist = [INF] * n
        for hub in hubs:
            dist[hub] = 0
        count = 0
        total = 0

        if m > n * n:
            # Dense map: keep only the shortest road of each parallel
            # bundle, then settle nodes by a plain scan.  Settled
            # nodes get distance -1, which no real distance can
            # undercut, so relaxations into them fail on their own.
            matrix = [[INF] * n for _ in range(n)]
            it = iter(a[start:end])
            for u, v, w in zip(it, it, it):
                row = matrix[u]
                if w < row[v]:
                    row[v] = w
            for _ in range(n):
                u = -1
                best = INF
                for x in range(n):
                    dx = dist[x]
                    if 0 <= dx < best:
                        best = dx
                        u = x
                if u < 0:
                    break
                dist[u] = -1
                count += 1
                total += best
                row = matrix[u]
                for v in range(n):
                    w = row[v]
                    if w < INF:
                        nd = best + w
                        if nd < dist[v]:
                            dist[v] = nd
            out.append(f"{count} {total}")
            continue

        graph = [[] for _ in range(n)]
        it = iter(a[start:end])
        for u, v, w in zip(it, it, it):
            graph[u].append((w << 13) | v)

        # Decide on Dial's algorithm from a sample of road lengths;
        # only a promising sample pays for the exact maximum (a
        # C-level slice + max).  Road order is random, so 64 samples
        # almost always expose a large-weight map.
        heap = None
        max_w = -1
        if m >= 800:
            sample = a[start + 2:start + 194:3]
            if sample and max(sample) <= 128:
                exact = max(a[start + 2:end:3])
                if exact <= 128:
                    max_w = exact

        if max_w >= 0:
            # Circular buckets: every queued distance lies in
            # [d, d + max_w], so a power-of-two width above max_w
            # keeps them in distinct buckets, indexed by masking.
            width = 1
            while width <= max_w:
                width <<= 1
            mask = width - 1
            buckets = [[] for _ in range(width)]
            buckets[0] = list(hubs)
            queued = s
            d = 0
            # If distances run past this budget (a long chain of
            # small roads), bucket stepping stops paying: hand the
            # queued nodes to the heap below and carry on there.
            # Settled nodes keep distance -1 and stay settled.
            budget = 4000 + m // 2
            while queued:
                bucket = buckets[d & mask]
                while bucket:
                    u = bucket.pop()
                    queued -= 1
                    if dist[u] != d:
                        continue
                    dist[u] = -1
                    count += 1
                    total += d
                    for q in graph[u]:
                        v = q & 8191
                        nd = d + (q >> 13)
                        if nd < dist[v]:
                            dist[v] = nd
                            buckets[nd & mask].append(v)
                            queued += 1
                if count == n:
                    break
                d += 1
                if d > budget and queued:
                    heap = [(dist[v] << 13) | v
                            for bucket in buckets for v in bucket
                            if dist[v] >= 0]
                    heapify(heap)
                    break
            if heap is None:
                heap = []
        else:
            # Hub entries pack as (0 << 13) | hub, i.e. the hub id.
            heap = list(hubs)
            heapify(heap)

        push = heappush
        pop = heappop
        while heap:
            entry = pop(heap)
            u = entry & 8191
            d = entry >> 13
            if d != dist[u]:
                continue
            # Mark settled, as in the bucket path: after a switch
            # the heap can hold two entries for one node at its
            # final distance, and the second must not settle again.
            dist[u] = -1
            count += 1
            total += d
            if count == n:
                break
            for q in graph[u]:
                v = q & 8191
                nd = d + (q >> 13)
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << 13) | v)
        out.append(f"{count} {total}")

    with open("/output/" + name[:-3] + ".out", "w") as handle:
        handle.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
