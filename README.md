# Mini Java Compiler — Phases 01 and 02

The original Python lexical analyzer and hand-written recursive-descent parser are integrated. No third-party packages or parser generators are required. Python 3.8+ is sufficient. Phase 03 is not implemented because its detailed specification was not included in the supplied guidelines.

## Run from the project root

```powershell
python main.py examples/valid.java
python main.py examples/syntax_errors.java
python main.py examples/lexical_errors.java
python main.py examples/valid.java --tokens
python main.py examples/syntax_errors.java --tree-on-error
python -m unittest discover -v
```

On Windows, `py` can replace `python` if needed. The default input is `examples/valid.java`. The valid program prints an indented parse tree. Errors include line and column, and the compiler continues recovering where possible. Exit codes: 0 = successful lexical and syntax analysis; 1 = analysis errors; 2 = unreadable input or invalid command line. `--tree-on-error` displays a partial tree for debugging only; do not pass it to semantic analysis.

The original Phase 01 GUI remains available via `python Lexer/LEXERR.py "Lexer/Test Cases.txt"` (requires Tkinter and a desktop).

## Project files
- `Lexer/LEXERR.py`: existing tokenizer, identifier table, lexical diagnostics and GUI.
- `Parser/parser.py`: existing class/member/statement parser, extended for array types, assignment targets and tree metadata.
- `Parser/expressions.py`: precedence-based expressions, calls, array access and member access.
- `Parser/parse_tree.py`: printable Node tree; leaf tokens retain source coordinates.
- `main.py`: integrated command-line driver and reusable `analyze(source)` function.
- `Parser/test_parser.py`: original 15 tests, now using real modules rather than mocks.
- `Parser/test_integration.py`: additional end-to-end tests.
- `examples/`: valid, syntax-invalid and lexical-invalid plain-text Mini Java programs.
- `Parser/Phase_02_Report.pdf`: two-page report with EBNF, parsing technique, tree and recovery.

## Integration decisions
- `a-b` must tokenize as identifier, minus operator, identifier, just like `a - b`. A hyphen cannot be rejected lexically merely because there are no spaces. `student@id` is still invalid. This intentionally changes the old `total-marks` lexer example: it is now tokenized as subtraction (and may be invalid in its surrounding declaration grammar).
- Array types support repeated `[]`. Assignment targets are names, indexed expressions or member accesses. Expressions use the existing operator set; no `++`, `--`, `new`, or other unsupported operators/keywords were added. For-loop conditions are required, consistent with the provided CFG; initialization and update may be empty.
- The parser produces a concrete, factored parse tree, not an AST. The lexical identifier table is not a scoped semantic symbol table. Type checking, declaration resolution, and other semantic checks are intentionally deferred to Phase 03.
- The tests check syntax, not semantic validity. For example, the parser accepts a call such as `System.out.println(...)` without resolving the receiver.
