"""Demo: the paper's human example, random configurations, and a brute-force check.

Writes demo.png and demo.json to $DEMO_OUT (default /results).
"""
import itertools
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

import common
from utils import Matrix_gen, Matrix_gen_tree, human_F_568, human_I_568

ALGS = ("CNL", "POINTER", "ModGreedy")
NAMES = {"CNL": "IM (CNL_Pairing)", "POINTER": "IM (POINTER_Pairing)", "ModGreedy": "Modified Greedy-CM"}
STYLE = {"CNL": ("#2a78d6", "-"), "POINTER": ("#1baf7a", "--"), "ModGreedy": ("#eb6834", "-")}


def main():
    out_dir = os.environ.get("DEMO_OUT", "/results")
    mat_i, mat_f = human_I_568(), human_F_568()
    human = {a: common.solve(a, mat_i, mat_f)["recount"] for a in ALGS}
    for alg in ALGS:
        print("[demo] human example, n=568: %-22s %d steps" % (NAMES[alg], human[alg]))

    np.random.seed(1)
    sizes, curves = list(range(10, 401, 10)), {a: [] for a in ALGS}
    for size in sizes:
        mat_i, mat_f = Matrix_gen(size), Matrix_gen(size)
        for alg in ALGS:
            curves[alg].append(common.solve(alg, mat_i, mat_f)["recount"])
    valid = all(v is not None for a in ALGS for v in curves[a])
    means = {a: float(np.mean(curves[a])) for a in ALGS} if valid else {}
    print("[demo] random pairs, n=10..400: mean steps", {NAMES[a]: round(m, 1) for a, m in means.items()})

    perms = np.array(list(itertools.permutations(range(7))))
    gaps = {a: [] for a in ALGS}
    for _ in range(200):
        mat_i, mat_f = Matrix_gen_tree(7), Matrix_gen_tree(7)
        best = common.brute_force(mat_i, mat_f, perms)
        for alg in ALGS:
            gaps[alg].append(common.solve(alg, mat_i, mat_f)["recount"] - best)
    for alg in ALGS:
        print("[demo] 200 tree pairs, n=7: %-22s optimal in %d, mean excess %.2f steps"
              % (NAMES[alg], gaps[alg].count(0), np.mean(gaps[alg])))

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for alg in ALGS:
        color, line = STYLE[alg]
        axes[0].plot(sizes, curves[alg], line, color=color, lw=2, label=NAMES[alg])
    axes[0].set(xlabel="modules n", ylabel="reconfiguration steps", title="Random configurations (one pair per n)")
    axes[0].legend(frameon=False)
    top = max(max(g) for g in gaps.values())
    for k, alg in enumerate(ALGS):
        count = np.bincount(gaps[alg], minlength=top + 1)
        axes[1].bar(np.arange(top + 1) + (k - 1) * 0.27, count, 0.25, color=STYLE[alg][0], label=NAMES[alg])
    axes[1].set(xlabel="steps above the exact optimum", ylabel="pairs", title="200 tree pairs with n = 7, brute force")
    axes[1].legend(frameon=False)
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "demo.png"), dpi=130)
    with open(os.path.join(out_dir, "demo.json"), "w") as out:
        json.dump({"human": human, "sizes": sizes, "curves": curves, "excess": gaps}, out, default=int)

    checks = [
        ("human example, IM (CNL_Pairing) = 91 steps", human["CNL"] == 91),
        ("human example, Modified Greedy-CM = 99 steps", human["ModGreedy"] == 99),
        ("all matchings are permutations", valid),
        ("random pairs, mean steps of IM (CNL_Pairing) < Modified Greedy-CM",
         valid and means["CNL"] < means["ModGreedy"]),
        ("no result below the brute-force optimum", min(min(g) for g in gaps.values()) >= 0),
    ]
    for text, good in checks:
        print("[demo] %s  %s" % ("PASS" if good else "FAIL", text))
    passed = all(good for _, good in checks)
    print("[demo] RESULT: %s (paper: IM 91, Modified Greedy-CM 99)" % ("PASS" if passed else "FAIL"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
