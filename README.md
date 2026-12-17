# 32 Road Networks: Fastest Python Shortest Paths

[![make.fun bounty](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/Richkys1/road-networks-fastest-python/rank.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/Richkys1/road-networks-fastest-python/reward.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)


Entry for the make.fun bounty
[32 Road Networks: Fastest Python Shortest Paths](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
($2 in USDC, free entry). Referral: `xmc7n7gx`.

`main.py` reads the case from `/input/<id>.in` — up to 32 weighted
directed road networks, each with up to 10 dispatch hubs — and writes
one line per map to `/output/<id>.out`: how many nodes are reachable
from the nearest hub, and the sum of their shortest distances.

## How it goes fast

- The whole input is parsed in one C-level pass
  (`list(map(int, data.split()))`).
- Roads are packed into single ints, `(weight << 13) | target`, in
  plain adjacency lists; heap entries are packed the same way,
  `(distance << 13) | node`, using the C `_heapq` module so no
  `heapq.py` compile is paid on every run.
- Dense maps (more roads than node pairs) collapse parallel roads
  into a min-weight matrix and run an O(N²) Dijkstra with no heap.
- Small-weight maps (largest road ≤ 128, found via a 64-road sample
  before paying for the exact maximum) use Dial's circular-bucket
  Dijkstra, with a safety budget that hands queued nodes back to
  the heap if distances run far, as on a long small-weight chain.
- Count and distance sum accumulate as nodes settle; the search
  stops once every node has settled, and the cyclic GC is off
  (the program only builds acyclic lists and ints).

Verified against the kit's three public examples and fuzzed against
an independent oracle over dense, small-weight, zero-length, chain,
and large-weight random maps, including a forced tiny bucket budget
to exercise the bucket-to-heap switch.
