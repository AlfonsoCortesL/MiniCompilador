"""Stage 2 - Syntactic analysis: tokens -> AST (recursive descent)."""
from dataclasses import dataclass
from typing import Any, List, Optional
from lexer import tokenize


# ---------- AST ----------
@dataclass
class Decl:   type: str; name: str; line: int; col: int
@dataclass
class Assign: name: str; expr: Any; line: int; col: int
@dataclass
class If:     cond: Any; then: Any; other: Optional[Any]; line: int; col: int
@dataclass
class While:  cond: Any; body: Any; line: int; col: int
@dataclass
class Print:  expr: Any; line: int; col: int
@dataclass
class Block:  stmts: List[Any]
@dataclass
class Binary: op: str; left: Any; right: Any; line: int; col: int
@dataclass
class Unary:  op: str; operand: Any; line: int; col: int
@dataclass
class Num:    value: int
@dataclass
class BoolLit: value: bool
@dataclass
class Var:    name: str; line: int; col: int


class ParseError(Exception):
    """Message format: 'line:col: description'."""


class Parser:
    def __init__(self, tokens):
        self.toks, self.i = tokens, 0

    # --- helpers ---
    def peek(self): return self.toks[self.i]

    def next(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def match(self, *kinds):
        if self.peek().kind in kinds:
            return self.next()
        return None

    def expect(self, kind, hint=""):
        t = self.peek()
        if t.kind != kind:
            found = t.value or "end of file"
            raise ParseError(f"{t.line}:{t.col}: expected '{kind}' but found '{found}'. {hint}".strip())
        return self.next()

    # --- statements ---
    def program(self):
        stmts = []
        while self.peek().kind != "EOF":
            stmts.extend(self.stmt())
        return Block(stmts)

    def stmt(self):
        """Returns a list (a declaration like 'int a, b;' makes several nodes)."""
        t = self.peek()
        if t.kind in ("int", "bool"):
            self.next()
            decls = []
            while True:
                n = self.expect("ID", "Variable name expected.")
                decls.append(Decl(t.kind, n.value, n.line, n.col))
                if not self.match(","):
                    break
            self.expect(";", "Missing ';' after declaration?")
            return decls
        if t.kind == "ID":
            self.next()
            self.expect("=", "Statements starting with a name must be assignments.")
            e = self.expr()
            self.expect(";", "Missing ';' after assignment?")
            return [Assign(t.value, e, t.line, t.col)]
        if t.kind == "if":
            self.next()
            self.expect("("); c = self.expr(); self.expect(")")
            then = self.block()
            other = self.block() if self.match("else") else None
            return [If(c, then, other, t.line, t.col)]
        if t.kind == "while":
            self.next()
            self.expect("("); c = self.expr(); self.expect(")")
            return [While(c, self.block(), t.line, t.col)]
        if t.kind == "print":
            self.next()
            self.expect("("); e = self.expr(); self.expect(")")
            self.expect(";", "Missing ';' after print?")
            return [Print(e, t.line, t.col)]
        if t.kind == "{":
            return [self.block()]
        raise ParseError(f"{t.line}:{t.col}: unexpected '{t.value or 'end of file'}' at start of statement.")

    def block(self):
        self.expect("{", "Blocks need braces.")
        stmts = []
        while self.peek().kind not in ("}", "EOF"):
            stmts.extend(self.stmt())
        self.expect("}", "Unclosed block?")
        return Block(stmts)

    # --- expressions (one function per precedence level) ---
    def binary_level(self, ops, sub):
        left = sub()
        while self.peek().kind in ops:
            o = self.next()
            left = Binary(o.kind, left, sub(), o.line, o.col)
        return left

    def expr(self):       return self.binary_level(("||",), self.and_)
    def and_(self):       return self.binary_level(("&&",), self.equality)
    def equality(self):   return self.binary_level(("==", "!="), self.relational)
    def relational(self): return self.binary_level(("<", "<=", ">", ">="), self.additive)
    def additive(self):   return self.binary_level(("+", "-"), self.term)
    def term(self):       return self.binary_level(("*", "/"), self.unary)

    def unary(self):
        o = self.match("!", "-")
        if o:
            return Unary(o.kind, self.unary(), o.line, o.col)
        return self.primary()

    def primary(self):
        t = self.next()
        if t.kind == "INT":   return Num(int(t.value))
        if t.kind == "true":  return BoolLit(True)
        if t.kind == "false": return BoolLit(False)
        if t.kind == "ID":    return Var(t.value, t.line, t.col)
        if t.kind == "(":
            e = self.expr()
            self.expect(")", "Unclosed parenthesis?")
            return e
        raise ParseError(f"{t.line}:{t.col}: unexpected '{t.value or 'end of file'}' in expression.")


def parse(src):
    return Parser(tokenize(src)).program()
