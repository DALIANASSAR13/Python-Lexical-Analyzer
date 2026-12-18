# Mini Java Compiler

A Python-based compiler front end for a simplified Java-like language, developed for **CSCI415 — Compiler Design, Fall 2026** at Nile University. The project integrates lexical, syntax, and semantic analysis in a single workflow, with both a command-line interface and an interactive desktop GUI.

> The compiler validates source code and displays its internal analysis results. It does not generate executable Java bytecode or run Java programs.

## Overview

| Phase | Responsibility | Output |
| --- | --- | --- |
| 01 — Lexical analysis | Recognizes tokens, identifiers, literals, operators, and delimiters; handles comments and whitespace | Token stream, identifier table, lexical diagnostics |
| 02 — Syntax analysis | Validates the token sequence using a hand-written recursive descent parser | Parse tree, syntax diagnostics |
| 03 — Semantic analysis | Resolves declarations and scopes and checks type compatibility, expressions, methods, and arrays | Scoped symbol table, annotated parse tree, semantic errors and warnings |

All three phases are implemented in Python using custom analysis logic, without parser generators or third-party compiler frameworks.

## Features

### Interactive desktop interface

- Java source editor with syntax highlighting, file loading, and clearing.
- Single **Run Compiler** action for the integrated analysis pipeline.
- Lexical token search, identifier table, and lexical error display.
- Visual parse tree with full and simplified views, zoom controls, and fit-to-view.
- Detailed parse tree with token line and column information.
- Hierarchical semantic symbol table with class, method, and block scopes.
- Visual annotated parse tree with inferred types, symbol references, and scope information.
- Separate syntax and semantic diagnostic panels, including warnings.

### Supported language constructs

- Classes, fields, methods, parameters, and local variables.
- Primitive types: `int`, `float`, `boolean`, `char`, and `String`; `void` method returns, declared class types, and array types.
- Variable initialization, assignments, arithmetic, comparisons, logical expressions, and unary operators.
- Conditional statements, `while` and `for` loops, nested blocks, and return statements.
- Method calls, member access, array indexing, and method overloading.
- Type checking, implicit widening from `int` to `float`, scope resolution, and entry-point validation.

## Architecture

```mermaid
flowchart TD
    A[Mini Java source code] --> B[Lexical analyzer]
    B --> C[Tokens and identifier table]
    C --> D[Recursive descent parser]
    D --> E[Concrete parse tree]
    E --> F[Scope analysis and type checking]
    F --> G[Scoped symbol table and annotated tree]
    B -. diagnostics .-> H[GUI / CLI]
    D -. diagnostics .-> H
    F -. diagnostics .-> H
    G --> H
```

Semantic analysis runs only after lexical and syntax analysis complete without errors. The GUI consumes the existing analyzer outputs rather than replacing the compiler's analysis logic.

## Getting started

### Requirements

- Python 3.8 or later (Python 3.12 was used for the verified core tests).
- Tkinter, included with standard Windows Python installations, for the desktop GUI.
- A graphical desktop environment to run the interface.
- Git, if cloning the repository.

No additional Python packages are required for the compiler core or Tkinter GUI.

### Clone the project

```bash
git clone -b GUI https://github.com/DALIANASSAR13/Python-Lexical-Analyzer.git
cd Python-Lexical-Analyzer
```

If you already have the project cloned, switch to the `GUI` branch instead:

```bash
git switch GUI
```

### Launch the GUI

Run the following command **from the repository root**:

```bash
python -m GUI.app
```

1. Enter Mini Java source code or select **Open File** to load a source file.
2. Select **Run Compiler**.
3. Open the **Lexical**, **Syntax**, and **Semantic** tabs to inspect the results.
4. Use the visual tree, detailed tree, symbol table, and error tabs to explore the analysis.

To check whether Tkinter is available, run `python -m tkinter`. On Linux, it may need to be installed separately through your distribution's package manager.

### Example source program

```java
class Student {
    int age = 20;

    public static void main() {
        float grade = 85.5;
        boolean passed = grade >= 60;

        if (passed) {
            grade = grade + 1;
        }
    }
}
```

Expected result: successful lexical, syntax, and semantic analysis. The lexical phase displays the tokens, the parser constructs the derivation tree, and semantic analysis resolves the symbols and checks expression types.

## Command-line usage

The compiler can also be used without the graphical interface.

```bash
python main.py examples/semantic_valid.java
python main.py examples/semantic_valid.java --tokens --annotated
python main.py examples/syntax_errors.java --tree-on-error
```

| Option | Description |
| --- | --- |
| `--tokens` | Displays the lexical token stream and identifier table. |
| `--annotated` | Displays the semantic annotated parse tree after successful lexical and syntax analysis. |
| `--tree-on-error` | Displays the partial recovery tree when lexical or syntax errors occur. |

The default source file is `examples/valid.java`. The CLI returns exit code `0` on successful analysis, `1` when compiler diagnostics indicate errors, and `2` for unreadable input or invalid command-line arguments.

## Project structure

```text
Python-Lexical-Analyzer/
├── GUI/
│   ├── __init__.py
│   ├── app.py                  # Integrated desktop application
│   ├── compiler_service.py     # Interface to the compiler phases
│   ├── lexical_view.py         # Tokens, identifiers, lexical errors
│   ├── syntax_view.py          # Parse tree and syntax errors
│   ├── semantic_view.py        # Scoped symbols and semantic results
│   └── tree_canvas.py          # Interactive tree visualization
├── Lexer/
│   ├── LEXERR.py               # Lexical analyzer and original GUI
│   ├── Report.md
│   └── Test Cases.txt
├── Parser/
│   ├── parser.py               # Recursive descent parser
│   ├── expressions.py          # Expression parsing and precedence
│   ├── parse_tree.py           # Parse tree data structure
│   ├── test_parser.py
│   ├── test_integration.py
│   └── Phase_02_Report.pdf
├── Semantic/
│   ├── symbol_table.py         # Scope and symbol storage
│   ├── scope_analyzer.py       # Declaration and name resolution
│   ├── type_checker.py         # Semantic type rules
│   ├── semantic_analyzer.py    # Semantic analysis orchestration
│   ├── annotated_tree.py       # Semantic tree representation
│   ├── test_symbol_table.py
│   └── Phase_03_Report.pdf
├── examples/                   # Valid and invalid Mini Java programs
├── main.py                     # Integrated command-line driver
├── LICENSE
└── README.md
```

## Testing and validation

Run the automated test suite from the repository root:

```bash
python -m unittest discover -v
```

The reviewed compiler core passed **68 out of 68 automated tests**, including 28 parser and lexer-parser integration tests and 40 semantic tests.

To test individual phases, open the following files in the GUI or run them through `main.py`.

| Test file | Purpose |
| --- | --- |
| `examples/semantic_valid.java` | Valid program through all three phases |
| `examples/lexical_errors.java` | Invalid lexical input and error handling |
| `examples/syntax_errors.java` | Syntax error detection and recovery |
| `examples/semantic_invalid.java` | Type compatibility, operator, and condition errors |
| `examples/semantic_errors.java` | Redeclarations, undeclared names, and scope errors |
| `examples/semantic_arrays.java` | Array access and index validation |
| `examples/semantic_methods.java` | Method calls and argument validation |
| `examples/semantic_return_paths.java` | Return-type and return-path validation |

Additional examples cover loops, scopes, operators, fields, and method overloading.

## Language scope and implementation notes

Mini Java is an educational subset of Java. It is not a full Java compiler; features such as object construction with `new`, increment/decrement operators, and string concatenation with `+` are not supported by the current grammar or type rules.

The lexer treats `a-b` as subtraction even without spaces. Nested local-variable or parameter shadowing is currently reported as a warning rather than rejected; this differs from the stricter assignment rule. A missing entry-point diagnostic is program-level and currently has no source line or column.

## Project documentation

- [Phase 01 — Lexical analysis report](Lexer/Report.md)
- [Phase 02 — Syntax analysis report](Parser/Phase_02_Report.pdf)
- [Phase 03 — Semantic analysis report](Semantic/Phase_03_Report.pdf)

## License

This project is distributed under the [MIT License](LICENSE).

