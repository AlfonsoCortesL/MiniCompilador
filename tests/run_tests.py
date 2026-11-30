#!/usr/bin/env python3
"""End-to-end test harness. For every tests/*.src it runs the real CLIs:
     scripts/compile.py  ->  scripts/run.py
and compares:
  <name>.out  hand-written expected result: program stdout, or the diagnostics on stderr
  <name>.tac  golden TAC snapshot (only for programs that compile)
Usage:  python tests/run_tests.py            run everything
        python tests/run_tests.py --update   regenerate the .tac snapshots (review the diff!)
"""
import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
PY = sys.executable


def sh(*cmd):
    p = subprocess.run([PY, *cmd], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main():
    update = "--update" in sys.argv
    sources = sorted(glob.glob(os.path.join(HERE, "*.src")))
    passed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for src in sources:
            name = os.path.splitext(os.path.basename(src))[0]
            tac = os.path.join(tmp, name + ".tac")
            golden = os.path.join(HERE, name + ".tac")
            problems = []

            code, _, err = sh(os.path.join(SCRIPTS, "compile.py"), src, "-o", tac)
            if code == 0:
                if update:
                    with open(golden, "w", encoding="utf-8") as f:
                        f.write(read(tac))
                elif not os.path.exists(golden):
                    problems.append("missing golden .tac")
                elif read(tac) != read(golden):
                    problems.append("TAC differs from golden snapshot")
                code, out, err = sh(os.path.join(SCRIPTS, "run.py"), tac)
                actual = out if code == 0 else err
            else:
                actual = err
                if os.path.exists(golden):
                    problems.append("expected to compile but failed")

            expected = read(os.path.join(HERE, name + ".out"))
            if actual != expected:
                problems.append(f"output mismatch\n    expected: {expected!r}\n    actual:   {actual!r}")

            if problems:
                print(f"FAIL  {name}")
                for p in problems:
                    print("   -", p)
            else:
                print(f"PASS  {name}")
                passed += 1
    print(f"\n{passed}/{len(sources)} passed")
    return 0 if passed == len(sources) else 1


if __name__ == "__main__":
    sys.exit(main())
