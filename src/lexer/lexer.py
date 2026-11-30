"""Stage 1 - Lexical analysis: source text -> list of Token."""
import re
from dataclasses import dataclass

KEYWORDS = {"int", "bool", "if", "else", "while", "print", "true", "false"}

TOKEN_SPEC = [
    ("COMMENT", r"//[^\n]*"),
    ("NEWLINE", r"\n"),
    ("SKIP",    r"[ \t\r]+"),
    ("INT",     r"[0-9]+"),
    ("ID",      r"[a-zA-Z_][a-zA-Z0-9_]*"),
    ("OP",      r"<=|>=|==|!=|&&|\|\||[+\-*/<>=!;,(){}]"),
    ("BAD",     r"."),
]
PATTERN = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPEC))


@dataclass
class Token:
    kind: str    # "ID", "INT", a keyword, an operator, or "EOF"
    value: str
    line: int
    col: int


class LexError(Exception):
    """Message format: 'line:col: description'."""


def tokenize(src):
    tokens, line, line_start = [], 1, 0
    for m in PATTERN.finditer(src):
        kind, text = m.lastgroup, m.group()
        col = m.start() - line_start + 1
        if kind == "NEWLINE":
            line += 1
            line_start = m.end()
        elif kind in ("SKIP", "COMMENT"):
            continue
        elif kind == "BAD":
            raise LexError(f"{line}:{col}: unexpected character {text!r}")
        elif kind == "ID":
            tokens.append(Token(text if text in KEYWORDS else "ID", text, line, col))
        elif kind == "INT":
            tokens.append(Token("INT", text, line, col))
        else:
            tokens.append(Token(text, text, line, col))
    tokens.append(Token("EOF", "", line, len(src) - line_start + 1))
    return tokens
