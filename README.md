# Mini-Lang Compiler

A complete compiler for a small imperative language, built as the final project for *Theory of Computation*. It translates `.src` programs into **Three-Address Code (TAC)** and includes an interpreter that executes the generated code.

```
.src source → Lexer → Parser → Semantic Analyzer → Code Generator → .tac → TAC Interpreter → output
```

Written in Python 3 using only the standard library. No external dependencies.

**Authors:** _(add team member names here)_

---

## Contents

1. [Pipeline overview](#1-pipeline-overview)
2. [Build and run](#2-build-and-run)
3. [Repository layout](#3-repository-layout)
4. [Module overview and interfaces](#4-module-overview-and-interfaces)
5. [TAC instruction set](#5-tac-instruction-set)
6. [Worked examples](#6-worked-examples)
7. [Trace of a sample program across all stages](#7-trace-of-a-sample-program-across-all-stages)
8. [Test suite](#8-test-suite)
9. [Error handling](#9-error-handling)
10. [Design decisions](#10-design-decisions)
11. [Limitations](#11-limitations)
12. [Mapping to the evaluation criteria](#12-mapping-to-the-evaluation-criteria)

The language itself is specified in [`language-spec.md`](language-spec.md).

---

## 1. Pipeline overview

```mermaid
flowchart LR
    A[".src<br/>source file"] --> B["Lexer<br/>list of tokens"]
    B --> C["Parser<br/>AST"]
    C --> D["Semantic analyzer<br/>annotated AST +<br/>symbol table"]
    D --> E["Code generator<br/>TAC lines"]
    E --> F[".tac<br/>file"]
    F --> G["TAC interpreter<br/>program output"]
```

The compiler (first four stages) and the runtime (interpreter) are **independent**: the only thing connecting them is the `.tac` text file. The interpreter never imports any compiler code.

A static version of this diagram is provided in `design-diagram.png`.

---

## 2. Build and run

**Requirements:** Python 3.10 or newer. There is nothing to build or install.

```bash
# compile a program to TAC
python scripts/compile.py tests/integ_1_primes.src -o out.tac

# execute the TAC
python scripts/run.py out.tac

# run the whole test suite
python tests/run_tests.py
```

| Command | Description |
|---|---|
| `compile.py input.src -o out.tac` | Compile. Without `-o`, the TAC is printed to standard output. |
| `run.py out.tac` | Execute a TAC file. Optional `--max-steps N` (default 1,000,000). |
| `tests/run_tests.py` | Run every test through the real command-line tools and compare results. |

**Exit codes** (both tools): `0` success, `1` the program was rejected (compile error, invalid TAC, or runtime error), `2` file could not be read.

On Windows, use `python` (or the full path to your Python executable) from PowerShell or Command Prompt; the commands are identical.

---

## 3. Repository layout

```
/src
  /lexer       lexer.py        source text  -> tokens
  /parser      parser.py       tokens       -> AST
  /semantics   semantics.py    AST          -> annotated AST + symbol table
  /ir          codegen.py      annotated AST -> TAC
  /runtime     interpreter.py  TAC          -> program output
/scripts       compile.py, run.py, _setup.py
/tests         *.src (programs), *.out (expected results), *.tac (expected TAC), run_tests.py
/docs          README.md, language-spec.md, design-diagram.png
/.github/workflows/ci.yml   runs the test suite on every push
```

---

## 4. Module overview and interfaces

| Stage | File | Input → Output | Errors raised |
|---|---|---|---|
| Lexical analysis | `src/lexer/lexer.py` | `str` → `list[Token]` | `LexError` |
| Parsing | `src/parser/parser.py` | `list[Token]` → AST (`Block`) | `ParseError` |
| Semantic analysis | `src/semantics/semantics.py` | AST → symbol table `{storage name: type}`; annotates the AST in place | `SemanticError` (holds all errors) |
| Code generation | `src/ir/codegen.py` | annotated AST + symbol table → `list[str]` (TAC lines) | none (input is already validated) |
| Execution | `src/runtime/interpreter.py` | `list[str]` (TAC lines) → output | `TACError`, `TACRuntimeError` |

### Data exchanged

- **Lexer → parser.** A list of `Token(kind, value, line, col)` ending with exactly one `EOF` token. `kind` is the keyword or operator text itself (`"if"`, `"<="`), or `"ID"` / `"INT"`.
- **Parser → semantic analyzer.** An AST built from dataclasses: `Decl`, `Assign`, `If`, `While`, `Print`, `Block`, `Binary`, `Unary`, `Num`, `BoolLit`, `Var`. A declaration such as `int a, b;` becomes one `Decl` node per variable. Nodes keep `line`/`col` for diagnostics.
- **Semantic analyzer → code generator.** The same AST, now annotated: every `Decl`, `Assign` and `Var` has a `.uid` (unique storage name), and every expression has a `.type` (`"int"` or `"bool"`). The symbol table maps each `uid` to its type.
- **Code generator → interpreter.** Plain text: a header of `#` comment lines (the symbol table) followed by TAC instructions, one per line.

### Invariants

1. The token stream always ends with exactly one `EOF`; every token carries a line and column.
2. After semantic analysis succeeds, every `Decl`/`Assign`/`Var` has a `uid` and every expression has a `type`. The code generator relies on this and performs no type checks of its own.
3. `uid` values never collide with generated temporaries (`t1, t2, …`) or labels (`L1, L2, …`): a user variable that looks like one of those is renamed (`t1` becomes `t1.1`). Shadowed variables get distinct uids (`x`, `x.1`).
4. Every label is placed exactly once, and every jump targets an existing label. The interpreter re-validates this when loading a `.tac` file, before executing anything.
5. The interpreter depends only on the `.tac` text. It does not import the compiler.

---

## 5. TAC instruction set

An **operand** is a variable or temporary name (`x`, `x.1`, `t3`), a non-negative integer literal (`42`), or a boolean literal (`true`, `false`). Negative numbers are produced by the unary minus instruction.

| Instruction | Meaning |
|---|---|
| `d := a` | Copy. |
| `d := a op b` | Binary operation. `op` is one of `+ - * /` (int) or `< <= > >= == !=` (result is bool). |
| `d := - a` | Integer negation. |
| `d := ! a` | Logical not. |
| `goto L` | Unconditional jump to label `L`. |
| `if c goto L` | Jump if condition `c` is true. |
| `ifFalse c goto L` | Jump if condition `c` is false. |
| `print a` | Write the value of `a` on its own line (`true`/`false` for booleans). |
| `L:` | Label definition (on its own line). |
| `# …` | Comment. The header `# symbol table` lists every variable and its type. |

A **condition** `c` is either a single operand (`ok`) or one comparison (`x < y`), so the assignment's example `if x < y goto L1` is expressed directly.

Logical `&&` and `||` do **not** exist at TAC level: the code generator compiles them to conditional jumps (short-circuit evaluation), so the interpreter only needs comparisons and jumps.

**Differences from the assignment's example layout** (both are equivalent):

- Labels sit on their own line (`L1:` followed by the next instruction) rather than on the same line as an instruction.
- `ifFalse` is an addition to the minimal `if … goto`. It lets `while` loops and `if` without `else` compile without an extra unconditional jump.

---

## 6. Worked examples

### Example 1: assignment and arithmetic

```
int a, x;
a = 4;
x = a + 3;
print(x);
```

TAC:

```
# symbol table (storage : type)
#   a : int
#   x : int
a := 0
x := 0
a := 4
t1 := a + 3
x := t1
print x
```

Output: `7`

The expression `a + 3` is evaluated into a temporary (`t1`) which is then copied into `x`, exactly as in the assignment's example.

### Example 2: conditional

```
int x, y, z;
x = 3;
y = 7;
if (x < y) { z = 1; } else { z = 0; }
print(z);
```

TAC (declaration initialisations omitted):

```
x := 3
y := 7
if x < y goto L1
z := 0
goto L2
L1:
z := 1
L2:
print z
```

Output: `1`

The `else` branch is emitted first and falls through to `goto L2`; the `then` branch lives at `L1`.

### Example 3: loop and short-circuit evaluation

```
int n, acc;
n = 5;
acc = 1;
while (n > 1) { acc = acc * n; n = n - 1; }
print(acc);
```

TAC (declaration initialisations omitted):

```
n := 5
acc := 1
L1:
ifFalse n > 1 goto L2
t1 := acc * n
acc := t1
t2 := n - 1
n := t2
goto L1
L2:
print acc
```

Output: `120`

Short-circuit evaluation. For `ok = x != 0 && 10 / x > 1;` with `x = 0`, the division must never run:

```
t1 := x != 0
t2 := t1
ifFalse t2 goto L1      # left side is false: jump over the right side
t3 := 10 / x
t4 := t3 > 1
t2 := t4
L1:
ok := t2
```

Output of `print(ok)`: `false`, with no division-by-zero error.

---

## 7. Trace of a sample program across all stages

Source (`trace.src`):

```
int x, y;
x = 2 + 3 * 4;
if (x > 10) { y = 1; } else { y = 0; }
print(y);
```

**Stage 1, Lexer.** First tokens (`kind@line:col`):

```
int@1:1  ID@1:5  ,@1:6  ID@1:8  ;@1:9  ID@2:1  =@2:3  INT@2:5  +@2:7  INT@2:9  *@2:11  INT@2:13  ;@2:14  if@3:1 …
```

**Stage 2, Parser.** The statement `x = 2 + 3 * 4;` becomes the tree below. The `*` sits deeper than the `+`, which is operator precedence at work:

```
Assign(x)
└── Binary(+)
    ├── Num(2)
    └── Binary(*)
        ├── Num(3)
        └── Num(4)
```

`int x, y;` becomes two `Decl` nodes, and the `if` statement becomes an `If` node holding the condition `Binary(>, Var(x), Num(10))` and two `Block` nodes.

**Stage 3, Semantic analyzer.** Checks that `x` and `y` are declared, that both assignments are int-to-int, and that `x > 10` is a `bool`. Produces the symbol table `{x: int, y: int}` and stamps every node with its `uid` and `type`.

**Stage 4, Code generator.** Output (`trace.tac`):

```
# symbol table (storage : type)
#   x : int
#   y : int
x := 0
y := 0
t1 := 3 * 4
t2 := 2 + t1
x := t2
if x > 10 goto L1
y := 0
goto L2
L1:
y := 1
L2:
print y
```

**Stage 5, Interpreter.** Loads the file, builds the label table (`L1` and `L2` become instruction indexes), then runs: `x` becomes 14, `14 > 10` is true so the jump to `L1` is taken, `y` becomes 1.

```
1
```

---

## 8. Test suite

Run with `python tests/run_tests.py`. Every test goes through the **real command-line tools** (`compile.py`, then `run.py`), so the suite exercises the complete pipeline, including argument handling and exit paths.

For each program `name.src`:

- `name.out` is the **expected result**: the program's output, or the exact diagnostics for programs that must fail. These were written **by hand** from the expected values (for example gcd(48, 18) = 6 and Collatz(27) = 111 steps), not copied from the compiler's output.
- `name.tac` is the expected TAC. These are *snapshots* of the compiler's output, reviewed manually. They detect unintended changes in code generation but are not an independent proof of correctness; the `.out` files are.

| Category | Tests | What they cover |
|---|---|---|
| Basic (4) | `basic_1_decl`, `basic_2_assign`, `basic_3_arith`, `basic_4_logic` | default values; assignment; precedence, parentheses, associativity, truncating division, unary minus; relational and logical operators |
| Control flow (4) | `flow_1_if_else`, `flow_2_nested_if`, `flow_3_while`, `flow_4_short_circuit` | if/else; nested conditionals; loops; `&&` and `\|\|` not evaluating the right side when unnecessary |
| Semantic errors (2) | `sem_1_undeclared`, `sem_2_type` | undeclared identifier; type mismatch in assignment and condition (three errors reported in one run) |
| Integration (2) | `integ_1_primes`, `integ_2_gcd_fib_collatz` | longer programs with nested loops and several algorithms in one file |
| Extra negative and edge cases (5) | `neg_1_shadowing`, `neg_2_syntax`, `neg_3_lex`, `neg_4_div_zero`, `neg_5_infinite_loop` | scope shadowing; syntax error; lexical error; runtime division by zero; step limit on an infinite loop |

The `.github/workflows/ci.yml` workflow runs the suite on every push.

**Checking that the tests can fail.** A test suite that cannot fail proves nothing, so it is worth breaking the compiler on purpose:

- In `src/runtime/interpreter.py`, replace the truncating division with Python floor division (`a // b`). `basic_3_arith` fails, because `-7 / 2` becomes `-4` instead of `-3`.
- In `src/ir/codegen.py`, make `&&` use `if` instead of `ifFalse`. `basic_4_logic` and `flow_4_short_circuit` fail.

Restore the original line afterwards and the suite returns to 17/17.

---

## 9. Error handling

Invalid programs are reported as diagnostics with a position and a short hint, not as Python stack traces (the one exception is extreme nesting; see [Limitations](#11-limitations)).

| Stage | Example | Message | Behaviour |
|---|---|---|---|
| Lexical | `x = 3 @ 4;` | `neg_3_lex.src:2:7: lexical error: unexpected character '@'` | Stops at the first error. |
| Syntax | `x = ;` | `neg_2_syntax.src:2:5: syntax error: unexpected ';' in expression.` | Stops at the first error. Messages include a hint such as *Missing ';' after assignment?* |
| Semantic | `x = true;` with `int x` | `sem_2_type.src:3:1: semantic error: cannot assign bool to 'x' (declared int)` | Reports **all** errors in one run. A broken subexpression yields no follow-up errors. |
| Invalid TAC | corrupted `.tac` file | `file.tac: invalid TAC: line 7: jump to undefined label 'L9'` | Detected while loading, before anything executes. |
| Runtime | `print(10 / a);` with `a = 0` | `neg_4_div_zero.tac: runtime error: line 5: division by zero` | The line number refers to the `.tac` file. |
| Runtime | `while (true) { }` | `…: runtime error: step limit (1000000) exceeded - infinite loop?` | Protects against non-terminating programs. |
| I/O | missing input file | `error: cannot read x.src: No such file or directory` | Exit code 2. |

Division by zero is a **runtime** error, not a semantic one: whether a divisor is zero is generally undecidable at compile time.

---

## 10. Design decisions

- **Hand-written recursive-descent parser.** The grammar is LL(1) (one token of lookahead decides every choice), so each grammar rule is one function. Precedence is encoded by one function per level, each calling the next-higher level, and left associativity comes from iteration instead of left recursion.
- **Separate semantic pass.** Syntax is context-free, but "declared before use" and type consistency are not expressible in a context-free grammar. A dedicated pass with a scope stack and a symbol table handles them.
- **Unique storage names (`uid`).** Two variables called `x` in different scopes must not share storage. The analyzer assigns each declaration a unique name once, and the code generator just reads it.
- **Error collection in the analyzer.** Reporting all semantic errors in one run is more useful than stopping at the first, and an `unknown` type marker prevents error avalanches.
- **Short-circuit `&&` / `||`.** Compiled to jumps so the right operand really is skipped (`x != 0 && 10 / x > 1` is safe when `x` is 0). This also keeps the interpreter minimal.
- **`ifFalse` in TAC.** A small extension that makes loops and `if` without `else` more direct.
- **Truncating integer division.** `-7 / 2` is `-3`, matching C and Java, instead of Python's floor division (`-4`).
- **Defaults for uninitialised variables.** Declarations emit `0` or `false`, so every program is deterministic and the rule is visible in the generated code.
- **Step limit in the interpreter.** An accidental infinite loop ends with an error instead of freezing the machine.
- **Validate before executing.** The TAC loader checks syntax and jump targets up front, so a damaged `.tac` file cannot fail halfway through a run.

---

## 11. Limitations

- Only `int` and `bool`. No floating point, strings, arrays, functions, or input statement.
- No multi-file programs or includes. Each `.src` file is compiled on its own.
- Integers are unbounded (Python integers), so there is no overflow behaviour to specify.
- A declaration re-initialises its variable every time it executes, including inside a loop body. A declaration cannot carry an initial value (`int x = 3;` is not valid; write `int x; x = 3;`).
- Lexical and syntax errors stop at the first problem; there is no error recovery. Only semantic errors are collected.
- Only `//` line comments. Source text must be ASCII outside comments.
- The lexer, parser and analyzer are recursive, so expressions or blocks nested thousands of levels deep exceed Python's recursion limit and end with a `RecursionError` instead of a diagnostic. Realistic programs are nowhere near this limit.
- The generated TAC is not optimised: every operation uses a fresh temporary and some copies are redundant (for example `t2 := t1`). Optimisation is out of scope.
- The interpreter stops after 1,000,000 instructions by default; legitimately longer programs need `--max-steps`.

---

## 12. Mapping to the evaluation criteria

**Functional correctness.** All five stages are implemented and integrated, and the 17 end-to-end tests pass (sections 6 to 8). Expected outputs for the test programs were computed independently of the compiler.

**Problem framing and scope control.** The language is deliberately small (int/bool, if/while, print) and each limitation is stated explicitly (section 11). Out-of-scope items from the assignment (optimisation, floating point, standard library) were left out on purpose.

**Solution design and justification.** Section 10 gives the reasoning behind each major choice: LL(1) recursive descent, a separate semantic pass, unique storage names, short-circuit compilation, and an interpreter that depends only on the `.tac` file. Section 4 documents the interfaces and invariants between stages.

**Interpretation of results and testing rigor.** The suite includes positive, negative and edge cases: lexical, syntax, semantic and runtime failures, scope shadowing, and non-termination. Section 8 explains which expected files are independent evidence and which are snapshots, and how to confirm the tests can detect real bugs.

**Application of tools and techniques.** Git with a tagged release (`v1.0`), a GitHub Actions workflow that runs the tests on every push, command-line tools built with `argparse`, and a test harness that drives the real tools.

**Code quality and documentation.** One small module per stage with a single responsibility, docstrings stating each stage's contract, clear diagnostics with line and column, and complete English documentation (this README and `language-spec.md`).

**Presentation and defense.** The worked examples (section 6) and the stage-by-stage trace (section 7) are designed to be reused in the live demo. The semantic-error demo is `sem_2_type.src` and the non-trivial program is `integ_2_gcd_fib_collatz.src`.
