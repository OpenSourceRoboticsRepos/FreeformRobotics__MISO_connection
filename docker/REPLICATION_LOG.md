---
venue: TRO
year: 2023
repo: FreeformRobotics__MISO_connection
url: https://github.com/FreeformRobotics/MISO_connection
commit: 3c19b9b
paper: Auto-Optimizing Connection Planning Method for Chain-Type Modular Self-Reconfiguration Robots
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, docker/Dockerfile, docker/demo.py, docker/common.py, docker/experiments.py, docker/run_upstream.py, docker/suggested_fixes.patch
base_image: python:3.8-slim-bullseye
gpu_required: "no"
data: synthetic (regenerated with the repository's generators and fixed seeds; the authors' 30 GB are not released)
demo: human example (n = 568), 40 random pairs, 200 small tree pairs against brute force, figure
run_command: docker build -f docker/Dockerfile -t miso-demo . && docker run --rm --init miso-demo
result: partial
result_detail: "Human example reproduced exactly, IM 91 and Modified Greedy-CM 99 steps, but with CNL_Pairing; POINTER_Pairing, which the README calls IM, gives 99. IM beats Modified Greedy-CM on 496 of 499 Matrix1 pairs (mean 297 vs 522). TBB as shipped is not always optimal (101 of 2986 small acyclic pairs miss the brute-force optimum) and finished 10 of 45 n=31 instances in 60 s"
fixes: "Dockerfile with 2021 package versions; output folders created; wrapper that makes Pointer() return its value for the configuration_pointer scripts; no upstream file changed"
image_size: 445 MB
build_minutes: 1
work_minutes: 80
date: "2026-12-30"
---

*This log was written before the full text of the paper was found. The section "Test of this branch" at the end corrects four points of it.*

## Summary
The polynomial algorithm of the paper works and its headline example is reproduced exactly: **91 steps for IM, 99 for Modified Greedy-CM**. IM is better than all three baselines tried on regenerated random data, and the described trends appear. The result is **partial** because
1. the file that the README names as IM (`POINTER_Pairing.py`) does not give the 91 steps (it gives 99); `CNL_Pairing.py` does, and the draw scripts, TBB and the package use that one;
2. TBB, "exact" in the paper, is not always optimal as shipped. Its search is exact on acyclic pairs once two small defects are bypassed;
3. near-optimality against TBB at n = 31 could not be confirmed: few instances finish, and TBB's cost is not the step count when a configuration contains cycles, as almost all generated ones do;
4. several shipped scripts stop with errors.

## Repository
Python scripts: IM variants and greedy baselines (`IM/`), branch and bound (`TBB/`), data generators, configuration pointers, enumeration, human example. Branch `package` (98b9eb5) is installable. Only the abstract of the paper was available, so targets come from the README. Not run: the ROS/Gazebo folder, DCOP, GA, QAP, global Procrustes, softassign, the Matlab files.

## Steps
1. Criterion written first (in a separate file): C1 human example 91/99; C2 IM better than Modified Greedy-CM and local Procrustes on Matrix1; C3 trends; C4 mean (IM-TBB)/TBB <= 15 %; C5 TBB = brute force and lower bound valid; C6 reported steps = own recount; C7 isomorphic pairs give 0 steps, pointers unique; C8 scripts run.
2. After the smoke runs, amendment 1 (separate file): both IM files are reported everywhere, because the README's one fails C1. The samples were fixed there too: Matrix1 every 2nd n (499), Matrix2 every 5th (200), Matrix3/4 every 3rd (162/161), Greedy-CM and Procrustes for n <= 230 every 5th (46), TBB 60 s and 2.5 GB per instance.
3. Main runs. The recount permutes F by the matching and counts differing connections on the original matrices.
4. One added check of causes (`cause.txt`), with my own variants of two functions.

## Result
| README / paper | Ours, CNL_Pairing | Ours, POINTER_Pairing | |
|---|---|---|---|
| Human example: IM 91 | **91** | 99 | C1: only CNL |
| Human example: Modified Greedy-CM 99 | **99** | | ok |
| Matrix1, IM better than Modified Greedy-CM | 297.3 vs 521.8; 496 / 3 / 0 (win/tie/loss) | 371.5 vs 521.8; 493 / 4 / 2 | C2 ok |
| Matrix1 n <= 230, vs local Procrustes 198.9 | 70.3 | 89.7 | C2 ok |
| Same pairs, vs Greedy-CM 193.0 | 70.3 | 89.7 | |
| Matrix2: far fewer steps for small b_hat | 190 (lowest tenth) vs mean 475 | 226 vs 592 | C3 ok |
| Matrix3: up, then down | 202, peak 883 at b = 168, 456 | 237, 959, 518 | C3 ok |
| Matrix4: no claim | rises 705 to 984 | 778 to 995 | |

**Run time** (load 3-7 on 8 threads, no comparison with the paper): CNL median 1.3 s near n = 1000, growing as about n^1.8 above n = 200, including tree construction.

**TBB, n = 31** (Matrix22-24, 45 instances): 10 finished in 60 s, 35 did not. On the finished ones the mean gap is 3.3 steps (44 %) for CNL and 5.1 (54 %) for POINTER: **C4 fails**, but on a small sample biased to easy cases, and TBB's own number equals the recount in only 4 of the 10.

**Brute force, 4200 random pairs, n = 3-8** (steps recounted):

| Optimal matchings | acyclic (2986) | with cycles (1214) |
|---|---|---|
| IM, CNL_Pairing | 2627 (88 %), worst +4 | 729 (60 %), worst +6 |
| IM, POINTER_Pairing | 2104 (70 %) | 576 |
| Modified Greedy-CM | 1782 (60 %) | 426 |
| TBB as shipped | 2885 (96.6 %) | 881 (73 %) |
| TBB, early stop at lower_bound() off | 2986 (100 %) | 914 |

Causes (C5, C6 fail):
- `lower_bound()` was above the true optimum in 1550 of 2986 acyclic pairs (by up to 4). It also adds the difference in the number of leaves, which counts the first in-degree term twice. TBB then stops early and returns the IM value: 101 non-optimal answers.
- `int(np.linalg.norm(D)**2)` truncates: 3 becomes 2, 149 becomes 148. About a fifth of the reported Matrix1 step counts are 1 too low (102 of 499 for CNL). All matchings were valid permutations. TBB takes this number as its bound, so it reported 1 step below the optimum in 142 acyclic pairs. With the recounted bound and no early stop, TBB's value was right in all 2986.
- With cycles, TBB works on the cut trees and does not count the cut connection, so its value can be above or below the true number. The package notes this in a comment. The generators exclude loops of length 1 and 2 only: 495 of 499 Matrix1 pairs contain a cycle.
- `Greedy_CM.Difference` also leaves out the cut connections (mostly 2 to 5 steps too few on the 46 pairs), which favours that baseline.

**Pointers (C7)**: the root pointer is unique and independent of labels for all 53 272 rooted trees with n <= 14. But isomorphic acyclic pairs do not always give 0 steps: CNL 547 of 641, POINTER 269 (275 in a repeat; ties are probably broken by memory order). For POINTER the cause is that a leaf and a module with one leaf both get pointer 0: giving leaves their own value makes it 641 of 641, and improves it on 50 Matrix1 pairs from 362 to 326 (CNL: 293), but the human example stays at 99.

**Baseline**: Modified Greedy-CM sorts children by `parent_C`, their index, although its comment says by connection number. Sorted by connection number (my variant) it needs 346 instead of 514 steps on 50 Matrix1 pairs, and 95 instead of 99 on the human example. IM (CNL) still wins, 48 / 2 / 0, by a smaller margin. Whether the paper intends the index order is not known.

**Shipped scripts (C8)**
- Run: the generators for Matrix22 and 23, `run_CON`, `CNL_CON`, `draw_initial_human`, the pointer draw script, the package's README example.
- `run_CNL`, `run_POINTER`, `run_Greedy_CM`: ran up to n = 239, where my Matrix1 files end.
- `Matrix24.py`: stopped at the 3rd of 6 instances (random generator reached a dead end, `'a' cannot be empty`); seed dependent. I drew the other four with the same function.
- `run_EXP`, `run_EXP_mp`: `TypeError`, argument `b` missing.
- `library_linear`: `Pointer()` returns None. It and `connection_planning_linear` run with the wrapper's fix. The `200` versions, which have the same call, were not run.
- `draw_final_human`: expects the matching in the file, but `CNL_CON` writes the step count.
- Package with `run_TBB=True`: `FileNotFoundError`, folder `TBB/results` missing.
- `space.py`: 54 values (n = 9 to 62) in the 200 s allowed; those for n = 9 to 14 agree with my enumeration (12485 and 32970 against 12486 and 32973, the difference being trees with more than 11 children).

```
[demo] human example, n=568: IM (CNL_Pairing)       91 steps
[demo] human example, n=568: IM (POINTER_Pairing)   99 steps
[demo] human example, n=568: Modified Greedy-CM     99 steps
[demo] 200 tree pairs, n=7: IM (CNL_Pairing)       optimal in 151, mean excess 0.57 steps
[demo] RESULT: PASS (paper: IM 91, Modified Greedy-CM 99)
```
The demo's PASS covers the human example, valid matchings and IM < Modified Greedy-CM only, not the exactness of TBB.

## How to reproduce
```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/FreeformRobotics__MISO_connection.git
cd FreeformRobotics__MISO_connection
docker build -t osrr/freeformrobotics__miso_connection:demo .
mkdir -p out && chmod 777 out
docker run --rm --init -v "$PWD/out:/results" osrr/freeformrobotics__miso_connection:demo
docker run --rm --init -v "$PWD/out:/results" osrr/freeformrobotics__miso_connection:demo python docker/experiments.py small
docker run --rm --init -v "$PWD/out:/results" osrr/freeformrobotics__miso_connection:demo python docker/experiments.py sets --set Matrix1 --stride 2 --name matrix1
```

## Limitations / notes
- Random data are ours, so the curves can be compared with the paper only in shape. The README says up to eleven connections per module; the generators use six.
- The full text was not available: the figures were not compared, and the mapping of "IM" to `CNL_Pairing` rests on the 91 steps and on the code.
- 60 s per TBB instance is short; the paper's time budget is not known to us.
- Python 3.8 is kept because newer versions limit the conversion of very long digit strings, which the pointers need.

## Reviewer note (main session, 2026-12-30)
- The optimum of all 4200 small pairs was computed again by separately written brute force: equal in every case, and the counts of optimal answers above are confirmed (acyclic: CNL 2627, POINTER 2104, Modified Greedy-CM 1782, TBB as shipped 2885 of 2986). The Matrix1 means and wins were recomputed from the raw records and agree.
- `lower_bound()`: `A_C[0]` counts the modules without connections, which repeats the information in `A_C[1]` after the cumulative sum. The shipped formula exceeds the optimum in 1550 acyclic and 717 cyclic pairs; without the index 0 term it never does (0 of 4200). Summing from index 1 is therefore a sufficient repair for the bound on these pairs.

## Test of this branch
Tested on 2027-01-01/02 on a second computer (CPU only, 3 cores), at 3c19b9b, with the files of this branch. All numbers were computed again from the raw records with separate scripts, and the steps were counted again from the stored matchings as the nonzero elements of D = P^T X_F P - X_I.

**Corrections after reading the paper.** The authors offer the manuscript on their site (https://freeformrobotics.org/wp-content/uploads/2022/11/22-0303_04_MS.pdf). It changes four points of the log above:
1. *Modified Greedy-CM is right as it is.* Alg. 3 matches children by the index of the connection point, to imitate modules whose connection points differ. Sorting by index is therefore intended, and only the comment in the code is misleading.
2. *C4 used another measure than the paper.* The paper gives the gain of TBB over IM relative to 2n (4 to 9 %), with up to 24 hours per pair. Our finished n = 31 pairs give 6.5 % with TBB's own number and 5.2 % with recounted steps. C4 as written before the runs still fails (here 48 %, 3.8 steps, on 10 pairs), but there is no contradiction with the paper. The sample is small and biased to easy pairs.
3. *The figures can be compared.* Fig. 12(a), read from the pixels of the figure, rises by 0.592 steps per module for IM and 1.042 for Modified Greedy-CM. Ours: 0.591 (CNL_Pairing), 1.043, and 0.734 for POINTER_Pairing. In issue #1 the first author also explains that CNL_Pairing.py generates the results.
4. *POINTER_Pairing does not always give 99* on the human example: 97 in 4 and 99 in 26 of 30 new processes. Ties seem to be broken by the memory order of the nodes. Its other numbers also change a little from run to run (2064 to 2080 optimal acyclic pairs here, 2104 above). CNL_Pairing always gave 91.

**Runs**
| | Result |
|---|---|
| Demo | PASS: 91, 99 (POINTER_Pairing 99), CNL 151 of 200 optimal |
| Matrix1, 499 pairs | CNL 297.3, POINTER 370.2, Modified Greedy-CM 521.8; CNL better in 496, equal in 3; 495 pairs with cycles; 102 CNL values reported 1 too low |
| Matrix1, n <= 230, 46 pairs | CNL 70.3, POINTER 89.8, Modified Greedy-CM 118.7, Greedy-CM 193.0, local Procrustes 198.6 |
| 4200 small pairs, acyclic (2986) | CNL 2627 optimal, Modified Greedy-CM 1782, TBB 2885; TBB's number 1 too low in 142 more pairs |
| same, with cycles (1214) | CNL 729, Modified Greedy-CM 426, TBB 881 |
| TBB, n = 31, 60 s | 10 of 45 finished; number = recount in 4 of the 10 |

**Corrections tried in a copy** (`docker/suggested_fixes.patch`; to test it: `git apply docker/suggested_fixes.patch`, build, run `docker/experiments.py small`):
| Acyclic pairs, of 2986 | Optimal matching | Number = optimum |
|---|---|---|
| TBB as shipped | 2885 | 2743 |
| only `round()` | 2909 | 2909 |
| only the bound without index 0 | 2986 | 2844 |
| both | 2986 | 2986 |
- Without the index 0 term the sum is a valid bound: one step changes the in-degree of one module by one. Computed on the complete matrices it was above the optimum in 0 of the 4200 pairs, against 1550 acyclic and 717 cyclic pairs with the index 0 term. The code computes it after cutting the cycles; there it is still above the true optimum in 124 of the 1214 pairs with cycles (290 as shipped), for the same reason as the cost below.
- Time: 1.7 s instead of 1.6 s for all acyclic small pairs. At n = 31, 7 instead of 10 pairs finish in 60 s: two no longer stop at once, one no longer stops at 18 s. One other pair took 51 s instead of 29 s.
- Pairs with cycles: with both corrections TBB's matching is optimal in 945 of 1214 pairs, but its number in only 196, because the cut connection is not in the cost.
- Branch `package` (folder `TBB/results` created): number = optimum in 2431 of 2986 acyclic pairs. It starts from `IM_bound = n` and returns no matrix in 464 pairs, where it does not find less than n or stops at once. With both corrections and `IM_bound = 2n`: 2986 of 2986.
- Pointers with the digits 0 and 1, as in Fig. 7 of the paper: POINTER_Pairing is optimal in 2598 instead of 2075 acyclic pairs, and needs 326 instead of 368 steps on average on 50 Matrix1 pairs (own implementation of the rules; CNL_Pairing 293). The human example stays at 97 to 99.
- Scripts: `run_EXP.py`, `library_linear.py` and `connection_planning_linear.py` stop as shipped and run with the patch (`run_EXP.py` was stopped after 120 s at n = 26). `run_EXP_mp.py` has the same correction but was not run.

**Not repeated here**: Matrix2, Matrix3, Matrix4, the isomorphic pairs, the pointer enumeration and `space.py`. Lines 6 to 18 of Alg. 1 (all root and bifurcation modules as start) are not in the released files and were not tested.

**Final test**: fresh clone of this branch, new image. The demo ended with PASS in 15 s (91, 99, POINTER_Pairing 99), and `experiments.py small` took 24 s and gave the counts above for CNL_Pairing, Modified Greedy-CM and TBB. With the patch applied and a new build, TBB was optimal, with the right number, in 2986 of 2986 acyclic pairs.

## Reviewer note, pull request (2027-01-02)

Repeated on a second computer, and the full text of the paper was found on the authors' site. I recomputed the optimum of all 4200 small pairs with my own brute force (4200 of 4200 equal) and recounted every stored matching:
TBB as shipped is optimal in 2885 of 2986 pairs without cycles, and matching and number are both right in 2743; with `round()` 2909, with the corrected bound 2986 (2844 right numbers), with both 2986 and 2986.
CNL 2627, POINTER 2075, Modified Greedy-CM 1782. Matrix1, 499 pairs: 297.3 / 370.1 / 521.8 steps, CNL better in 496, equal in 3. n = 31: 10 of 45 finished; advantage of TBB 6.5 % and 5.2 % of 2n when CNL is recounted too, 6.1 % and 4.8 % with its printed number.
**Two statements of the first version are corrected.** Modified Greedy-CM sorts by index as Alg. 3 of the paper says, so this is no defect; and the 15 % limit for IM against TBB used another measure than the paper's (gain relative to 2n).
In upstream issue #1 the author names `CNL_Pairing.py` as the missing IM file. The label stays `partial`: POINTER, TBB as shipped and the limit at n = 31 failed our criterion, and only 10 pairs could be compared there.
