"""Stage 5 - Execution: a TAC interpreter. Knows nothing about the compiler;
the only interface is the .tac text."""
import operator

BINOPS = {"+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!="}
RELOPS = {"<", "<=", ">", ">=", "==", "!="}
CMP = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
       ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


class TACError(Exception):
    """Malformed TAC file (caught before anything runs)."""


class TACRuntimeError(Exception):
    """Valid TAC that fails while running (division by zero, step limit...)."""


# ---------- loading: text -> instructions + label table ----------
def parse_tac(lines):
    prog, labels, jumps = [], {}, []
    for n, raw in enumerate(lines, 1):
        tok = raw.split()
        if not tok or tok[0].startswith("#"):
            continue
        if len(tok) == 1 and tok[0].endswith(":"):
            name = tok[0][:-1]
            if name in labels:
                raise TACError(f"line {n}: duplicate label '{name}'")
            labels[name] = len(prog)          # points at the NEXT instruction
        elif tok[0] == "goto" and len(tok) == 2:
            prog.append((n, "goto", tok[1]))
            jumps.append((n, tok[1]))
        elif tok[0] in ("if", "ifFalse") and len(tok) in (4, 6) and tok[-2] == "goto":
            cond = tok[1:-2]
            if len(cond) == 3 and cond[1] not in RELOPS:
                raise TACError(f"line {n}: bad condition '{' '.join(cond)}'")
            prog.append((n, tok[0], cond, tok[-1]))
            jumps.append((n, tok[-1]))
        elif tok[0] == "print" and len(tok) == 2:
            prog.append((n, "print", tok[1]))
        elif len(tok) in (3, 4, 5) and tok[1] == ":=":
            rhs = tok[2:]
            if len(rhs) == 2 and rhs[0] not in ("-", "!"):
                raise TACError(f"line {n}: unknown unary operator '{rhs[0]}'")
            if len(rhs) == 3 and rhs[1] not in BINOPS:
                raise TACError(f"line {n}: unknown operator '{rhs[1]}'")
            prog.append((n, "assign", tok[0], rhs))
        else:
            raise TACError(f"line {n}: cannot parse '{raw.strip()}'")
    for n, target in jumps:
        if target not in labels:
            raise TACError(f"line {n}: jump to undefined label '{target}'")
    return prog, labels


# ---------- execution ----------
def operand(tok, env, n):
    if tok == "true":
        return True
    if tok == "false":
        return False
    if tok.isdigit():
        return int(tok)
    if tok in env:
        return env[tok]
    raise TACRuntimeError(f"line {n}: '{tok}' used before assignment")


def apply_op(op, a, b, n):
    if op == "+": return a + b
    if op == "-": return a - b
    if op == "*": return a * b
    if op == "/":
        if b == 0:
            raise TACRuntimeError(f"line {n}: division by zero")
        q = abs(a) // abs(b)                  # truncate toward zero, like C/Java
        return -q if (a < 0) != (b < 0) else q
    return CMP[op](a, b)


def fmt(v):
    return "true" if v is True else "false" if v is False else str(v)


def run(lines, emit=print, max_steps=1_000_000):
    """Execute TAC. Output goes through emit(); returns the final variables."""
    prog, labels = parse_tac(lines)
    env, pc, steps = {}, 0, 0
    while pc < len(prog):
        steps += 1
        if steps > max_steps:
            raise TACRuntimeError(f"step limit ({max_steps}) exceeded - infinite loop?")
        n, kind, *a = prog[pc]
        pc += 1
        if kind == "goto":
            pc = labels[a[0]]
        elif kind in ("if", "ifFalse"):
            cond, target = a
            if len(cond) == 1:
                v = operand(cond[0], env, n)
            else:
                v = apply_op(cond[1], operand(cond[0], env, n),
                             operand(cond[2], env, n), n)
            if bool(v) == (kind == "if"):
                pc = labels[target]
        elif kind == "print":
            emit(fmt(operand(a[0], env, n)))
        else:                                  # assign
            dest, rhs = a
            if len(rhs) == 1:
                val = operand(rhs[0], env, n)
            elif len(rhs) == 2:
                x = operand(rhs[1], env, n)
                val = -x if rhs[0] == "-" else (not x)
            else:
                val = apply_op(rhs[1], operand(rhs[0], env, n),
                               operand(rhs[2], env, n), n)
            env[dest] = val
    return env
