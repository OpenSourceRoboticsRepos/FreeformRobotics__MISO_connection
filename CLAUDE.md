# CLAUDE.md

Connection planning for chain-type modular robots with MISO modules (TRO 2023, "Auto-Optimizing Connection
Planning Method for Chain-Type Modular Self-Reconfiguration Robots"). Pure Python scripts, no build, no tests.

## Architecture
- A configuration is an n x n 0/1 matrix; row i has a 1 at the module that i is attached to (all zeros: root).
- `IM/Matrix2tree.py`: matrix -> anytree forest, cuts cycles (it changes its input in place), connection-number lists, configuration pointers.
- `IM/CNL_Pairing.py`: polynomial IM matching; gives the 91 steps of the paper, and the draw scripts, TBB and the package use it.
  `IM/POINTER_Pairing.py`: variant with pointers and bipartite matching (README calls it IM; 99 steps on the human example).
  `IM/CON_Pairing.py`: Modified Greedy-CM. `IM/Greedy_CM.py`: the authors' Greedy-CM.
- `TBB/EXP_Pairing.py`: branch and bound; reads its upper bound from `../../data/results/CNL_Pairing/`.
- `data_generation/`: random matrices. `example_human/`: n = 568 example. Branch `package`: `MISO_planning(I, F)`.
- Scripts use paths relative to their own folder, or `/code`, `/data`, `/results`. State is kept in module `globals()`: one process, one problem at a time.

## Docker
```
docker build -t osrr/freeformrobotics__miso_connection:demo .
docker run --rm --init osrr/freeformrobotics__miso_connection:demo
```
- `docker/demo.py`: human example, random pairs, brute-force check, figure; prints `[demo] RESULT`.
- `docker/experiments.py {sets,human,tbb,small,iso,pointers}`: larger experiments, JSON lines in `/results`.
- `docker/run_upstream.py <script>`: runs an upstream script unchanged from its folder, with fixed seeds.
- Python 3.8 is on purpose: newer versions refuse to convert the very long pointer strings to integers.
