"""Stage 4 - Code generation: annotated AST -> Three-Address Code (list of lines)."""
from parser import (Decl, Assign, If, While, Print, Block,
                    Binary, Unary, Num, BoolLit, Var, parse)
from semantics import analyze

REL_OPS = {"<", "<=", ">", ">=", "==", "!="}


class CodeGen:
    def __init__(self):
        self.code = []
        self.ntemp = 0
        self.nlabel = 0

    # --- emission helpers ---
    def temp(self):
        self.ntemp += 1
        return f"t{self.ntemp}"

    def label(self):
        self.nlabel += 1
        return f"L{self.nlabel}"

    def emit(self, line):
        self.code.append(line)

    def place(self, label):
        self.code.append(f"{label}:")

    # --- statements ---
    def stmt(self, s):
        if isinstance(s, Block):
            for x in s.stmts:
                self.stmt(x)
        elif isinstance(s, Decl):
            self.emit(f"{s.uid} := {'0' if s.type == 'int' else 'false'}")
        elif isinstance(s, Assign):
            v = self.expr(s.expr)
            self.emit(f"{s.uid} := {v}")
        elif isinstance(s, Print):
            self.emit(f"print {self.expr(s.expr)}")
        elif isinstance(s, If):
            c = self.cond(s.cond)
            if s.other:
                then, end = self.label(), self.label()
                self.emit(f"if {c} goto {then}")
                self.stmt(s.other)
                self.emit(f"goto {end}")
                self.place(then)
                self.stmt(s.then)
                self.place(end)
            else:
                end = self.label()
                self.emit(f"ifFalse {c} goto {end}")
                self.stmt(s.then)
                self.place(end)
        elif isinstance(s, While):
            top, end = self.label(), self.label()
            self.place(top)
            c = self.cond(s.cond)
            self.emit(f"ifFalse {c} goto {end}")
            self.stmt(s.body)
            self.emit(f"goto {top}")
            self.place(end)

    # --- conditions: a comparison stays inline, anything else becomes an operand ---
    def cond(self, e):
        if isinstance(e, Binary) and e.op in REL_OPS:
            l = self.expr(e.left)
            r = self.expr(e.right)
            return f"{l} {e.op} {r}"
        return self.expr(e)

    # --- expressions: emit code, return the operand holding the result ---
    def expr(self, e):
        if isinstance(e, Num):
            return str(e.value)
        if isinstance(e, BoolLit):
            return "true" if e.value else "false"
        if isinstance(e, Var):
            return e.uid
        if isinstance(e, Unary):
            o = self.expr(e.operand)
            t = self.temp()
            self.emit(f"{t} := {e.op} {o}")
            return t
        if e.op in ("&&", "||"):               # short-circuit
            l = self.expr(e.left)
            t, end = self.temp(), self.label()
            self.emit(f"{t} := {l}")
            self.emit(f"{'ifFalse' if e.op == '&&' else 'if'} {t} goto {end}")
            r = self.expr(e.right)
            self.emit(f"{t} := {r}")
            self.place(end)
            return t
        l = self.expr(e.left)
        r = self.expr(e.right)
        t = self.temp()
        self.emit(f"{t} := {l} {e.op} {r}")
        return t


def generate(ast, symbols):
    g = CodeGen()
    g.stmt(ast)
    header = ["# symbol table (storage : type)"]
    header += [f"#   {name} : {typ}" for name, typ in symbols.items()]
    return header + g.code


def compile_source(src):
    """Front half of the pipeline: source -> TAC lines."""
    ast = parse(src)
    symbols = analyze(ast)
    return generate(ast, symbols)
