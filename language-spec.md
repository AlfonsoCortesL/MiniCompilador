# Mini-Lang Language Specification

Version 1.0. This document defines the lexical structure, grammar, typing rules and semantics of Mini-Lang, the language accepted by the compiler in this repository. For build instructions, the TAC instruction set and the compiler's architecture, see [`README.md`](README.md).

Mini-Lang is a small imperative language with two types (`int`, `bool`), assignments, conditionals, `while` loops and output. A program is a sequence of statements stored in a plain-text `.src` file.

---

## 1. Lexical structure

The scanner converts source text into tokens. Every token records its line and column (both starting at 1) for diagnostics.

### 1.1 Tokens

| Category | Tokens | Pattern |
|---|---|---|
| Keywords | `int` `bool` `if` `else` `while` `print` `true` `false` | reserved words |
| Identifiers | `ID` | `[a-zA-Z_][a-zA-Z0-9_]*` |
| Integer literals | `INT` | `[0-9]+` |
| Arithmetic operators | `+` `-` `*` `/` | |
| Relational operators | `<` `<=` `>` `>=` `==` `!=` | |
| Logical operators | `&&` `\|\|` `!` | |
| Assignment | `=` | |
| Delimiters | `;` `,` `(` `)` `{` `}` | |
| End of input | `EOF` | produced once, after the last token |

### 1.2 Rules

- **Keywords are reserved.** An identifier-shaped word that matches a keyword is a keyword, so `while` can never be a variable name.
- **Longest match.** `<=`, `>=`, `==`, `!=`, `&&` and `||` are single tokens, so `a<=b` is not `a < = b`.
- **Whitespace** (spaces, tabs, carriage returns, newlines) separates tokens and is otherwise ignored.
- **Comments** start with `//` and run to the end of the line.
- **Integer literals** are non-negative; a negative number is the unary `-` operator applied to a literal. Leading zeros are accepted (`007` is 7).
- **Case matters:** `x` and `X` are different identifiers; `True` is an identifier, while `true` is a keyword.
- Any other character is a lexical error (section 6).

### 1.3 Place in the Chomsky hierarchy

The token classes above are **regular languages**: each is described by a regular expression, and the scanner is equivalent to a finite automaton with longest-match disambiguation. The syntax in section 2 is **context-free**: nested blocks and parenthesised expressions need a stack, which no finite automaton has. The static rules in section 3 (declaration before use, type consistency) are **not context-free**: a grammar cannot check that the identifier on one side of a program matches a declaration far away on the other. They are enforced by a separate semantic pass.

---

## 2. Grammar

EBNF notation: `{ x }` means zero or more, `[ x ]` means optional, quotation marks denote tokens, and `ID`, `INT` are token classes.

```
program      = { statement } EOF ;

statement    = declaration
             | assignment
             | if_stmt
             | while_stmt
             | print_stmt
             | block ;

declaration  = ( "int" | "bool" ) ID { "," ID } ";" ;
assignment   = ID "=" expr ";" ;
if_stmt      = "if" "(" expr ")" block [ "else" block ] ;
while_stmt   = "while" "(" expr ")" block ;
print_stmt   = "print" "(" expr ")" ";" ;
block        = "{" { statement } "}" ;

expr         = or_expr ;
or_expr      = and_expr  { "||" and_expr } ;
and_expr     = eq_expr   { "&&" eq_expr } ;
eq_expr      = rel_expr  { ( "==" | "!=" ) rel_expr } ;
rel_expr     = add_expr  { ( "<" | "<=" | ">" | ">=" ) add_expr } ;
add_expr     = mul_expr  { ( "+" | "-" ) mul_expr } ;
mul_expr     = unary     { ( "*" | "/" ) unary } ;
unary        = ( "!" | "-" ) unary | primary ;
primary      = INT | "true" | "false" | ID | "(" expr ")" ;
```

### 2.1 Operator precedence and associativity

| Level | Operators | Associativity |
|---|---|---|
| 1 (lowest) | `\|\|` | left |
| 2 | `&&` | left |
| 3 | `==` `!=` | left |
| 4 | `<` `<=` `>` `>=` | left |
| 5 | `+` `-` | left |
| 6 | `*` `/` | left |
| 7 (highest) | unary `!` `-` | right |

Parentheses override precedence. So `2 + 3 * 4` is 14 and `(2 + 3) * 4` is 20; `10 - 4 - 3` is 3 because `-` is left-associative.

### 2.2 Notes on the grammar

- The grammar is **LL(1)**: one token of lookahead decides every alternative. A statement starts with `int`, `bool`, an identifier, `if`, `while`, `print`, or `{`, all distinct. The expression rules use repetition instead of left recursion.
- `if` and `while` bodies must be **blocks**, and `else` is followed by a block, so there is no dangling-`else` ambiguity.
- A declaration cannot include an initial value (`int x = 3;` is invalid). A bare `{ ... }` is a valid statement and introduces a new scope. The empty program is valid.

---

## 3. Static semantics

Static semantics are checked after parsing and before any code is generated. **All** violations are collected and reported together.

### 3.1 Declarations and scope

- A variable must be **declared before use**. Using a name that is not declared in the current or an enclosing block is an error, including a use that appears earlier in the same block than the declaration.
- The whole program is a block, and every `{ ... }` opens a new scope. A scope ends at its closing brace.
- **No duplicates in one scope:** declaring a name twice in the same block is an error.
- **Shadowing is allowed:** a name declared in an inner block hides the same name from an outer block until the inner block ends.
- A declaration has no value; at run time the variable starts as `0` (`int`) or `false` (`bool`) (section 4).

### 3.2 Typing rules

Every expression has exactly one type, `int` or `bool`.

| Expression | Operand types | Result type |
|---|---|---|
| integer literal | n/a | `int` |
| `true`, `false` | n/a | `bool` |
| identifier | its declared type | its declared type |
| `a + b`, `a - b`, `a * b`, `a / b` | `int`, `int` | `int` |
| `a < b`, `a <= b`, `a > b`, `a >= b` | `int`, `int` | `bool` |
| `a == b`, `a != b` | both `int` or both `bool` | `bool` |
| `a && b`, `a \|\| b` | `bool`, `bool` | `bool` |
| `! a` | `bool` | `bool` |
| `- a` | `int` | `int` |

Statement rules:

- **Assignment** `x = e;` requires the type of `e` to equal the declared type of `x`.
- **Conditions:** the expression in `if (...)` and `while (...)` must have type `bool`. There is no implicit conversion from `int` to `bool`, so `if (x)` with an integer `x` is an error.
- **Print:** `print(e)` accepts an expression of either type.
- **Arity** is fixed by the grammar: `+ - * / < <= > >= == != && ||` are binary; `!` is unary; `-` is binary in `a - b` and unary in `-a`.

To avoid error avalanches, an operand that already produced an error does not cause further errors in the expressions that contain it.

---

## 4. Dynamic semantics

Programs execute their statements in order.

- **Initial values.** Executing a declaration sets the variable to `0` or `false`. This happens every time the declaration executes, so a declaration inside a loop body resets the variable on each iteration.
- **Assignment** evaluates the right-hand side, then stores the value.
- **`if`** evaluates the condition and executes the first block if it is true, otherwise the `else` block if present.
- **`while`** re-evaluates the condition before every iteration and stops when it is false.
- **`print(e)`** writes the value of `e` on its own line: decimal digits (with a leading `-` if negative) for `int`, and `true` or `false` for `bool`.
- **Short-circuit evaluation.** In `a && b`, `b` is evaluated only if `a` is true. In `a || b`, `b` is evaluated only if `a` is false. Hence `x != 0 && 10 / x > 1` never divides by zero.
- **Integer arithmetic.** Integers are unbounded: there is no overflow. Division **truncates toward zero** (`7 / 2` is `3`, `-7 / 2` is `-3`).
- **Division by zero** is a run-time error and stops the program.
- **Non-termination.** A running program is stopped after a fixed number of executed TAC instructions (1,000,000 by default) with a run-time error. This is an implementation limit, not part of the language.

### Example program

```
// factorial of 5
int n, acc;
n = 5;
acc = 1;
while (n > 1) {
    acc = acc * n;
    n = n - 1;
}
print(acc);        // prints 120
```

---

## 5. Compilation target

Programs are compiled to Three-Address Code. A statement such as `x = a + 3;` becomes `t1 := a + 3` followed by `x := t1`; `if` and `while` become labels and jumps; `&&` and `||` become conditional jumps. The TAC instruction set is documented in section 5 of [`README.md`](README.md).

---

## 6. Diagnostics

Every message carries `line:column` of the offending token. Lexical and syntax errors stop compilation at the first problem; semantic errors are all reported.

| Stage | Message form |
|---|---|
| Lexical | `unexpected character 'c'` |
| Syntax | `expected 'X' but found 'Y'. <hint>` |
| Syntax | `unexpected 'Y' at start of statement.` |
| Syntax | `unexpected 'Y' in expression.` |
| Semantic | `undeclared identifier 'x'` |
| Semantic | `'x' already declared in this scope (first at L:C)` |
| Semantic | `cannot assign T to 'x' (declared U)` |
| Semantic | `if condition must be bool, found T` (also for `while`) |
| Semantic | `operator 'op' needs T operands, found A and B` |
| Semantic | `operator 'op' needs T, found U` (unary operators) |
| Semantic | `cannot compare A with B` |

Run-time errors (division by zero, step limit) are reported by the interpreter with the line of the `.tac` file where they occurred.

---

## 7. Mapping to the evaluation criteria

**Problem framing and scope control.** The specification fixes a deliberately small language and states its limits (no initialisers, no floating point, ASCII source, unbounded integers), so every behaviour of the compiler is covered by a rule in this document.

**Solution design and justification.** The grammar is LL(1), which justifies the hand-written recursive-descent parser, and the separation of lexical (regular), syntactic (context-free) and semantic (context-sensitive) rules mirrors the course's formal-language hierarchy: each class of rule is checked by the technique that can express it.

**Functional correctness and testing.** The programs in `tests/` exercise the main rules of this specification: the operator and precedence rules, scoping and shadowing, short-circuit evaluation, truncating division, and the negative cases for undeclared identifiers (`sem_1_undeclared`), assignment and condition type errors (`sem_2_type`), lexical errors (`neg_3_lex`), syntax errors (`neg_2_syntax`), division by zero (`neg_4_div_zero`) and the step limit (`neg_5_infinite_loop`). The remaining diagnostics (duplicate declaration, operator and comparison type errors) are implemented in the semantic analyzer and can be triggered with one-line programs such as `int x; int x;`.

**Code quality and documentation.** The rules here are written in English, in the same terms the code uses (token kinds, node names, error messages), so the specification can be checked directly against the implementation.
