"""Puts every src/<stage> folder on sys.path so stages can import each other."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for stage in ("lexer", "parser", "semantics", "ir", "runtime"):
    sys.path.insert(0, os.path.join(ROOT, "src", stage))
