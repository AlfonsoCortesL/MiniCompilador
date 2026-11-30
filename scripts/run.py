#!/usr/bin/env python3
"""run out.tac [--max-steps N]"""
import argparse
import os
import sys

import _setup  # noqa: F401
from interpreter import run, TACError, TACRuntimeError


def main():
    ap = argparse.ArgumentParser(description="Mini-Lang TAC interpreter")
    ap.add_argument("tac")
    ap.add_argument("--max-steps", type=int, default=1_000_000)
    args = ap.parse_args()

    fname = os.path.basename(args.tac)
    try:
        with open(args.tac, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as e:
        print(f"error: cannot read {args.tac}: {e.strerror}", file=sys.stderr)
        return 2
    try:
        run(lines, max_steps=args.max_steps)
    except TACError as e:
        print(f"{fname}: invalid TAC: {e}", file=sys.stderr)
        return 1
    except TACRuntimeError as e:
        print(f"{fname}: runtime error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
