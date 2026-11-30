"""Stage 3 - Semantic analysis: scopes, symbol table, type checking.
Annotates the AST in place (.uid on names, .type on expressions)."""
import re
from parser import (Decl, Assign, If, While, Print, Block,
                    Binary, Unary, Num, BoolLit, Var)

INT, BOOL = "int", "bool"
ARITH, REL = {"+", "-", "*", "/"}, {"<", "<=", ">", ">="}
EQ, LOGIC = {"==", "!="}, {"&&", "||"}


class SemanticError(Exception):
    """Holds every error found (list of 'line:col: description')."""
    def __init__(self, errors):
        self.errors = errors
        super().__init__("\n".join(errors))


class Analyzer:
    def __init__(self):
        self.scopes = []     # stack of dicts: name -> (type, uid, line, col)
        self.symbols = {}    # uid -> type  (global table, used by codegen)
        self.errors = []

    def err(self, node, msg):
        self.errors.append(f"{node.line}:{node.col}: {msg}")

    # --- symbol table ---
    def fresh_uid(self, name):
        # Unique storage name, so shadowed variables don't collide in TAC,
        # and user variables never clash with temporaries (t1) or labels (L1).
        uid, n = name, 0
        while uid in self.symbols or re.fullmatch(r"[tL]\d+", uid):
            n += 1
            uid = f"{name}.{n}"
        return uid

    def declare(self, d):
        if d.name in self.scopes[-1]:
            _, _, l, c = self.scopes[-1][d.name]
            self.err(d, f"'{d.name}' already declared in this scope (first at {l}:{c})")
            return
        uid = self.fresh_uid(d.name)
        self.scopes[-1][d.name] = (d.type, uid, d.line, d.col)
        self.symbols[uid] = d.type
        d.uid = uid

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    # --- statements ---
    def stmt(self, s):
        if isinstance(s, Block):
            self.scopes.append({})
            for x in s.stmts:
                self.stmt(x)
            self.scopes.pop()
        elif isinstance(s, Decl):
            self.declare(s)
        elif isinstance(s, Assign):
            t = self.expr(s.expr)
            sym = self.lookup(s.name)
            if sym is None:
                self.err(s, f"undeclared identifier '{s.name}'")
            else:
                s.uid = sym[1]
                if t is not None and t != sym[0]:
                    self.err(s, f"cannot assign {t} to '{s.name}' (declared {sym[0]})")
        elif isinstance(s, (If, While)):
            t = self.expr(s.cond)
            if t is not None and t != BOOL:
                kw = "if" if isinstance(s, If) else "while"
                self.err(s, f"{kw} condition must be bool, found {t}")
            if isinstance(s, If):
                self.stmt(s.then)
                if s.other:
                    self.stmt(s.other)
            else:
                self.stmt(s.body)
        elif isinstance(s, Print):
            self.expr(s.expr)

    # --- expressions: return "int", "bool", or None (already reported) ---
    def expr(self, e):
        if isinstance(e, Num):
            t = INT
        elif isinstance(e, BoolLit):
            t = BOOL
        elif isinstance(e, Var):
            sym = self.lookup(e.name)
            if sym is None:
                self.err(e, f"undeclared identifier '{e.name}'")
                t = None
            else:
                e.uid, t = sym[1], sym[0]
        elif isinstance(e, Unary):
            ot = self.expr(e.operand)
            want = BOOL if e.op == "!" else INT
            if ot is not None and ot != want:
                self.err(e, f"operator '{e.op}' needs {want}, found {ot}")
            t = want
        else:  # Binary
            lt, rt = self.expr(e.left), self.expr(e.right)
            if e.op in EQ:
                if lt and rt and lt != rt:
                    self.err(e, f"cannot compare {lt} with {rt}")
                t = BOOL
            else:
                want = BOOL if e.op in LOGIC else INT
                if lt not in (None, want) or rt not in (None, want):
                    self.err(e, f"operator '{e.op}' needs {want} operands, "
                                f"found {lt or '?'} and {rt or '?'}")
                t = BOOL if (e.op in REL or e.op in LOGIC) else INT
        e.type = t
        return t


def analyze(ast):
    a = Analyzer()
    a.stmt(ast)
    if a.errors:
        raise SemanticError(a.errors)
    return a.symbols
