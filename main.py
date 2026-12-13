"""Run the original lexer and completed parser on one Mini Java source file."""
import argparse
from pathlib import Path
from Lexer.LEXERR import tokenize, print_output
from Parser.parser import Parser


def analyze(source):
    tokens, lexical_errors, identifiers = tokenize(source)
    parser = Parser(tokens, lexical_errors)
    tree = parser.parse()
    return tokens, lexical_errors, identifiers, parser.errors, tree


def main():
    ap = argparse.ArgumentParser(description='Mini Java compiler: lexical and syntax analysis')
    ap.add_argument('source', nargs='?', type=Path, default=Path(__file__).parent / 'examples/valid.java')
    ap.add_argument('--tokens', action='store_true', help='Print lexical tokens and identifier table')
    ap.add_argument('--tree-on-error', action='store_true', help='Print the partial recovery tree')
    args = ap.parse_args()
    try:
        tokens, lex_errors, identifiers, syntax_errors, tree = analyze(args.source.read_text(encoding='utf-8-sig'))
    except (OSError, UnicodeError) as exc:
        ap.exit(2, f'Cannot read source: {exc}\n')
    if args.tokens:
        print_output(tokens, lex_errors, identifiers)
    else:
        for error in lex_errors:
            print(error)
        if not lex_errors:
            print('Lexical Analysis Successful.')
    for error in syntax_errors:
        print(error)
    if lex_errors or syntax_errors:
        print(f'Analysis failed: {len(lex_errors)} lexical error(s), {len(syntax_errors)} syntax error(s).')
        if args.tree_on_error:
            print(tree)
        return 1
    print('Syntax Analysis Successful.')
    print(tree)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
