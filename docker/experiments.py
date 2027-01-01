"""Experiments on regenerated data; every record is one JSON line in /results/<name>.jsonl."""
import argparse
import itertools
import json
import multiprocessing as mp
import os
import pickle
import random
import resource
import signal
import sys

import numpy as np

import common
from utils import (Matrix_gen, Matrix_gen_B, Matrix_gen_B_explicit,
                   Matrix_gen_tree, human_F_568, human_I_568)

SETS = {"Matrix1": (3, 1000), "Matrix2": (3, 1000), "Matrix3": (3, 489), "Matrix4": (3, 485)}


class Timeout(Exception):
    """Raised by the alarm."""


def alarm(_sig, _frame):
    raise Timeout()


def generate(name, key):
    """One pair as in data_generation/<name>.py, seeded; dead ends of the generator are redrawn."""
    for attempt in range(50):
        seed = [int(name[-1]), key, attempt]
        np.random.seed(seed)
        random.seed(str(seed))
        try:
            if name == "Matrix1":
                return Matrix_gen(key), Matrix_gen(key), attempt
            if name == "Matrix2":
                return Matrix_gen_B(1000, key), Matrix_gen_B(1000, key), attempt
            if name == "Matrix3":
                return Matrix_gen_B_explicit(1000, key), Matrix_gen_B_explicit(1000, key), attempt
            low = random.randint(3, 489 - key)
            return Matrix_gen_B_explicit(1000, low), Matrix_gen_B_explicit(1000, low + key), attempt
        except ValueError:
            continue
    raise RuntimeError("generator failed 50 times")


def procrustes(mat_i, mat_f):
    """Call of other_algorithms/local_procrustes_and_softassign/local_procrustes.py."""
    from procrustes import permutation_2sided
    res = permutation_2sided(mat_i, mat_f, remove_zero_col=False, remove_zero_row=False, mode="normal1")
    return {"steps": float(res.error)}


def one(task):
    """All requested algorithms on one generated pair."""
    name, key, algs, limit = task
    rec = {"set": name, "key": key}
    signal.signal(signal.SIGALRM, alarm)
    try:
        signal.alarm(600)
        mat_i, mat_f, rec["redraws"] = generate(name, key)
        signal.alarm(0)
    except (RuntimeError, Timeout) as err:
        signal.alarm(0)
        rec["error"] = repr(err)
        return rec
    rec["cyclic"] = common.cyclic(mat_i) or common.cyclic(mat_f)
    for alg in algs:
        for depth in (1000, 20000):
            sys.setrecursionlimit(depth)
            try:
                signal.alarm(limit)
                out = procrustes(mat_i, mat_f) if alg == "procrustes" else common.solve(alg, mat_i, mat_f)
                signal.alarm(0)
                rec[alg] = {k: out[k] for k in out if k not in ("pairs", "D")}
                rec[alg]["deep"] = depth > 1000
                break
            except RecursionError:
                signal.alarm(0)
                rec[alg] = {"error": "RecursionError"}
            except Timeout:
                rec[alg] = {"error": "timeout"}
                break
            except Exception as err:  # recorded, not hidden
                signal.alarm(0)
                rec[alg] = {"error": repr(err)[:200]}
                break
    return rec


def write(path, records):
    with open(path, "w") as out:
        for rec in records:
            out.write(json.dumps(rec) + "\n")
            out.flush()


def cmd_sets(args):
    low, high = SETS[args.set]
    keys = list(range(low, min(high, args.max or high), args.stride))
    random.Random(0).shuffle(keys)
    tasks = [(args.set, k, args.algs.split(","), args.limit) for k in keys]
    with mp.Pool(args.jobs, maxtasksperchild=20) as pool:
        write(os.path.join(args.out, args.name + ".jsonl"), pool.imap_unordered(one, tasks))


def cmd_human(args):
    mat_i, mat_f = human_I_568(), human_F_568()
    res = {alg: common.solve(alg, mat_i, mat_f) for alg in ("POINTER", "CNL", "ModGreedy")}
    for name, alg in (("human_cnl", "CNL"), ("human_con", "ModGreedy")):
        with open("/data/results/%s.txt" % name, "wb") as out:
            pickle.dump([res[alg]["D"], res[alg]["steps"]], out)
    recs = [{"alg": a, "steps": r["steps"], "recount": r["recount"], "s": r["s"]} for a, r in res.items()]
    write(os.path.join(args.out, "human.jsonl"), recs)
    print(recs)


def tbb_one(task):
    """TBB with a time limit on one pickle written by the upstream generator scripts."""
    path, limit = task
    resource.setrlimit(resource.RLIMIT_AS, (2500 * 2 ** 20,) * 2)
    with open(path, "rb") as src:
        mat_i, mat_f = pickle.load(src)
    tag = path.replace("/data/", "").replace("/", "_").replace(".txt", "_")
    rec = {"file": path, "cyclic": common.cyclic(mat_i) or common.cyclic(mat_f)}
    keep = {}
    for alg in ("POINTER", "CNL", "ModGreedy"):
        res = common.solve(alg, mat_i, mat_f)
        rec[alg], keep[alg] = res["steps"], res
        rec["ok_" + alg] = res["steps"] == res["recount"]
    runs = []
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(limit)
    try:
        res = common.solve_tbb(mat_i, mat_f, tag, bound=keep["CNL"], on_start=runs.append)
        signal.alarm(0)
        rec.update(TBB=res["steps"], TBB_recount=res["recount"], s=res["s"], lower=res["lower"], done=True)
    except (Timeout, MemoryError) as err:
        signal.alarm(0)
        rec.update(TBB=int(runs[0].UPPER), done=False, why=type(err).__name__)
    return rec


def cmd_tbb(args):
    files = ["/data/Matrix%d/%d.txt" % (m, k) for m, r in ((22, range(3, 31)), (23, range(3, 14)), (24, range(3, 9)))
             for k in r]
    tasks = [(f, args.limit) for f in files if os.path.exists(f)]
    with mp.Pool(args.jobs, maxtasksperchild=1) as pool:
        write(os.path.join(args.out, "tbb.jsonl"), pool.imap_unordered(tbb_one, tasks))


def small_one(task):
    """Brute force against every algorithm on one small random pair."""
    size, kind, seed = task
    np.random.seed([size, seed, 0 if kind == "Matrix_gen" else 1])
    gen = Matrix_gen if kind == "Matrix_gen" else Matrix_gen_tree
    try:
        mat_i, mat_f = gen(size), gen(size)
    except ValueError:
        return {"n": size, "kind": kind, "seed": seed, "error": "generator"}
    perms = np.array(list(itertools.permutations(range(size))))
    rec = {"n": size, "kind": kind, "seed": seed, "cyclic": common.cyclic(mat_i) or common.cyclic(mat_f),
           "opt": common.brute_force(mat_i, mat_f, perms),
           "pI": common.parents(mat_i).tolist(), "pF": common.parents(mat_f).tolist()}
    for alg in ("POINTER", "CNL", "ModGreedy", "Greedy"):
        try:
            res = common.solve(alg, mat_i, mat_f)
            rec[alg], rec[alg + "_re"] = res["steps"], res["recount"]
        except Exception as err:  # recorded, not hidden
            rec[alg + "_error"] = repr(err)[:120]
    tag = "small%d_%s_%d_" % (size, kind, seed)
    res = common.solve_tbb(mat_i, mat_f, tag)
    rec.update(TBB=res["steps"], TBB_re=res["recount"], lower=res["lower"])
    res = common.solve_tbb(mat_i, mat_f, tag, lower=0)
    rec.update(TBBnoLB=res["steps"], TBBnoLB_re=res["recount"])
    first = common.solve("CNL", mat_i, mat_f)
    first["steps"] = first["recount"]
    res = common.solve_tbb(mat_i, mat_f, tag, bound=first, lower=0)
    rec.update(TBBfixed=res["steps"], TBBfixed_re=res["recount"])
    for folder, prefix in (("CNL_Pairing", ""), ("EXP_Pairing", "further_optim_")):
        path = "/data/results/%s/%s%s0.txt" % (folder, prefix, tag)
        if os.path.exists(path):
            os.remove(path)
    return rec


def cmd_small(args):
    tasks = [(n, k, s) for n in range(3, 9) for k in ("Matrix_gen", "Matrix_gen_tree")
             for s in range(args.pairs if n < 8 else args.pairs // 4)]
    with mp.Pool(args.jobs) as pool:
        recs = list(pool.imap_unordered(small_one, tasks, chunksize=10))
    write(os.path.join(args.out, "small.jsonl"), recs)
    for cyc in (False, True):
        part = [r for r in recs if r.get("cyclic") is cyc]
        print("%d pairs %s cycles" % (len(part), "with" if cyc else "without"))
        for alg in ("CNL", "POINTER", "ModGreedy", "TBB"):
            print("  %-9s optimal matching in %d, reported number of steps = optimum in %d"
                  % (alg, sum(r[alg + "_re"] == r["opt"] for r in part), sum(r[alg] == r["opt"] for r in part)))
        print("  lower_bound() above the optimum in %d" % sum(r["lower"] > r["opt"] for r in part))


def forests(total, largest, memo):
    """All multisets of rooted trees with `total` nodes, trees as nested sorted tuples."""
    if (total, largest) not in memo:
        found = [()] if total == 0 else []
        for size in range(min(total, largest), 0, -1):
            trees = forests(size - 1, size - 1, memo)
            for count in range(1, total // size + 1):
                rest = forests(total - size * count, size - 1, memo)
                for group in itertools.combinations_with_replacement(trees, count):
                    found.extend(group + r for r in rest)
        memo[(total, largest)] = found
    return memo[(total, largest)]


def to_matrix(shape, size, rng):
    """Adjacency matrix of a nested-tuple tree with random labels."""
    label, matrix = list(rng.permutation(size)), np.zeros((size, size))
    stack = [(shape, label.pop())]
    root = stack[0][1]
    while stack:
        node, ident = stack.pop()
        for child in node:
            name = label.pop()
            matrix[name, ident] = 1
            stack.append((child, name))
    return matrix, root


def widest(shape):
    return max([len(shape)] + [widest(c) for c in shape])


def cmd_pointers(args):
    rng, memo, recs = np.random.RandomState(0), {}, []
    for size in range(1, args.max + 1):
        seen, unstable, collisions, coll6 = {}, 0, [], 0
        shapes = forests(size - 1, size - 1, memo)
        for shape in shapes:
            values = []
            for _ in range(2):
                matrix, root = to_matrix(shape, size, rng)
                values.append(common.tree(matrix, "x", True).nodes[root].pointer)
            unstable += values[0] != values[1]
            if values[0] in seen:
                collisions.append([str(values[0]), repr(seen[values[0]]), repr(shape)])
                coll6 += widest(shape) <= 6 and widest(seen[values[0]]) <= 6
            seen[values[0]] = shape
        recs.append({"n": size, "trees": len(shapes), "unstable": unstable, "collisions": len(collisions),
                     "collisions_max6children": coll6, "examples": collisions[:3]})
        print(recs[-1])
    write(os.path.join(args.out, "pointers.jsonl"), recs)


def cmd_iso(args):
    recs = []
    for size in (5, 10, 20, 50, 100):
        for kind, gen in (("Matrix_gen", Matrix_gen), ("Matrix_gen_tree", Matrix_gen_tree)):
            for seed in range(100):
                np.random.seed([size, seed])
                mat = gen(size)
                perm = np.random.permutation(size)
                other = mat[np.ix_(perm, perm)]
                recs.append({"n": size, "kind": kind, "cyclic": common.cyclic(mat),
                             **{a: common.solve(a, mat, other)["steps"] for a in ("POINTER", "CNL", "ModGreedy")}})
    write(os.path.join(args.out, "iso.jsonl"), recs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=["sets", "human", "tbb", "small", "pointers", "iso"])
    parser.add_argument("--set", default="Matrix1", choices=sorted(SETS))
    parser.add_argument("--name", default="sets")
    parser.add_argument("--algs", default="CNL,POINTER,ModGreedy")
    parser.add_argument("--stride", type=int, default=1)
    parser.add_argument("--max", type=int, default=0)
    parser.add_argument("--limit", type=int, default=120)
    parser.add_argument("--pairs", type=int, default=400)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--out", default="/results")
    args = parser.parse_args()
    globals_map = {"sets": cmd_sets, "human": cmd_human, "tbb": cmd_tbb, "small": cmd_small,
                   "pointers": cmd_pointers, "iso": cmd_iso}
    globals_map[args.what](args)


if __name__ == "__main__":
    main()
