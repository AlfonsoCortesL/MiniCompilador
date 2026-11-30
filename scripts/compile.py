#!/usr/bin/env python3
"""compile input.src [-o out.tac]   (without -o the TAC goes to stdout)"""
import argparse
import os
import sys

import _setup  # noqa: F401
from lexer import LexError
from parser import ParseError
from semantics import SemanticError
from codegen import compile_source


def report(fname, stage, msg):
    pos, _, text = msg.partition(": ")
    print(f"{fname}:{pos}: {stage} error: {text}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="Mini-Lang compiler: .src -> .tac")
    ap.add_argument("source")
    ap.add_argument("-o", "--output", help="output .tac file (default: stdout)")
    args = ap.parse_args()

    fname = os.path.basename(args.source)
    try:
        with open(args.source, encoding="utf-8") as f:
            tac = compile_source(f.read())
    except OSError as e:
        print(f"error: cannot read {args.source}: {e.strerror}", file=sys.stderr)
        return 2
    except LexError as e:
        report(fname, "lexical", str(e))
        return 1
    except ParseError as e:
        report(fname, "syntax", str(e))
        return 1
    except SemanticError as e:
        for msg in e.errors:
            report(fname, "semantic", msg)
        return 1

    text = "\n".join(tac) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
