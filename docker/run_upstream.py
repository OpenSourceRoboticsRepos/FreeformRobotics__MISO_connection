"""Run an unmodified upstream script from its own folder, with fixed seeds.

--pointer-fix: Matrix2tree.Pointer() returns nothing upstream, but the scripts in
configuration_pointer/ iterate over its result; return the pointers of the roots instead.
"""
import argparse
import os
import random
import runpy
import sys

import numpy as np

CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("--pointer-fix", action="store_true")
    args = parser.parse_args()
    path = os.path.join(CODE, args.script)
    os.chdir(os.path.dirname(path))
    sys.path.insert(0, os.path.dirname(path))
    np.random.seed(0)
    random.seed(0)
    if args.pointer_fix:
        sys.path.append(os.path.join(CODE, "IM"))
        import Matrix2tree
        upstream = Matrix2tree.Matrix2tree.Pointer

        def pointer(self):
            upstream(self)
            self.Pointer_int(printer=False)
            return [self.nodes[r].pointer for r in self.roots]

        Matrix2tree.Matrix2tree.Pointer = pointer
    runpy.run_path(path, run_name="__main__")


if __name__ == "__main__":
    main()
