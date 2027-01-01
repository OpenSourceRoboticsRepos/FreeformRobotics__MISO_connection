"""Helpers around the unmodified upstream algorithms."""
import contextlib
import io
import os
import pickle
import sys
import time

import numpy as np

CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(CODE, "IM"), os.path.join(CODE, "TBB")]

import CNL_Pairing  # noqa: E402
import CON_Pairing  # noqa: E402
import EXP_Pairing  # noqa: E402
import Greedy_CM  # noqa: E402
import Matrix2tree  # noqa: E402
import POINTER_Pairing  # noqa: E402

PAIRING = {
    "CNL": CNL_Pairing.CNL_Pairing,
    "POINTER": POINTER_Pairing.POINTER_Pairing,
    "ModGreedy": CON_Pairing.CON_Pairing,
}


def parents(matrix):
    """Parent index of every module, -1 for a root."""
    return np.where(matrix.any(axis=1), matrix.argmax(axis=1), -1)


def cyclic(matrix):
    """True when following the parents from some module never ends."""
    par = parents(matrix)
    for node in range(len(par)):
        for _ in range(len(par) + 1):
            if node < 0:
                break
            node = par[node]
        if node >= 0:
            return True
    return False


def recount(mat_i, mat_f, pairs):
    """Steps of a matching, from the ORIGINAL matrices; None if it is no permutation."""
    size = len(mat_i)
    if sorted(p[0] for p in pairs) != list(range(size)):
        return None
    if sorted(p[1] for p in pairs) != list(range(size)):
        return None
    to_f = dict(pairs)
    par_i, par_f = parents(mat_i), parents(mat_f)
    common = sum(1 for m in range(size)
                 if par_i[m] >= 0 and par_f[to_f[m]] == to_f[par_i[m]])
    return int((par_i >= 0).sum() + (par_f >= 0).sum() - 2 * common)


def tree(matrix, name, pointer):
    """The upstream preprocessing, on a copy (Matrix2tree cuts cycles in place)."""
    obj = Matrix2tree.Matrix2tree(matrix.copy(), name)
    obj.matrix2tree(printer=False)
    obj.CNL_cal()
    obj.tree_render(printer=False, draw=False)
    if pointer:
        obj.Pointer()
        obj.Pointer_int(printer=False)
    return obj


def solve(alg, mat_i, mat_f):
    """Run one polynomial algorithm: steps, own recount, seconds, matching, D."""
    start = time.time()
    pointer = alg != "ModGreedy"
    ta, tb = tree(mat_i, "Initial", pointer), tree(mat_f, "Final", pointer)
    if alg == "Greedy":
        run = Greedy_CM.CM(ta, tb)
        run.UV(printer=False)
        diff, steps = run.Difference(printer=False)
        pairs = list(zip(run.results[0], run.results[1]))
    else:
        run = PAIRING[alg](ta, tb)
        run.Virtual_roots(printer=False)
        diff, steps = run.Difference(printer=False)
        pairs = [node.Match for node in run.csg]
    seconds = time.time() - start
    return {"steps": int(steps), "recount": recount(mat_i, mat_f, pairs),
            "s": round(seconds, 4), "pairs": pairs, "D": diff}


def solve_tbb(mat_i, mat_f, tag, bound=None, lower=None, on_start=None):
    """Upstream TBB; the bound is the CNL_Pairing result, as upstream reads it from a file.

    lower=0 switches off the early stop at lower_bound().
    """
    first = bound or solve("CNL", mat_i, mat_f)
    os.chdir(os.path.join(CODE, "TBB"))
    with open("../../data/results/CNL_Pairing/%s0.txt" % tag, "wb") as out:
        pickle.dump([first["steps"], 0], out)
    start = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        ta, tb = tree(mat_i, "Initial", False), tree(mat_f, "Final", False)
        run = EXP_Pairing.EXP_Pairing(ta, tb, 0, matrix_type=tag)
        low = int(run.LOWER)
        if lower is not None:
            run.LOWER = lower
        if on_start:
            on_start(run)
        run.EXP_pairing(printer=False)
    pairs = run.best_match or first["pairs"]
    return {"steps": int(run.UPPER), "recount": recount(mat_i, mat_f, pairs),
            "s": round(time.time() - start, 4), "lower": low}


def brute_force(mat_i, mat_f, perms):
    """Exact optimum over all permutations (rows of perms: module -> vacancy)."""
    par_i, par_f = parents(mat_i), parents(mat_f)
    kids = np.nonzero(par_i >= 0)[0]
    common = (par_f[perms[:, kids]] == perms[:, par_i[kids]]).sum(axis=1)
    return int((par_i >= 0).sum() + (par_f >= 0).sum() - 2 * common.max())
