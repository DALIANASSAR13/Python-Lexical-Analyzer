from Lexer.LEXERR import tokenize
from main import analyze
from Semantic.semantic_analyzer import SemanticAnalyzer


def run_compiler(source, phase=3):

    result = {
        "tokens": [],
        "lexical_errors": [],
        "identifiers": {},
        "syntax_errors": [],
        "parse_tree": None,
        "semantic_result": None
    }

    # Phase 1 only
    if phase == 1:
        tokens, errors, identifiers = tokenize(source)

        result["tokens"] = tokens
        result["lexical_errors"] = errors
        result["identifiers"] = identifiers

        return result

    # Phase 1 and Phase 2
    tokens, lex_errors, identifiers, syntax_errors, tree = analyze(source)

    result["tokens"] = tokens
    result["lexical_errors"] = lex_errors
    result["identifiers"] = identifiers
    result["syntax_errors"] = syntax_errors
    result["parse_tree"] = tree

    # Phase 3
    if phase == 3 and not lex_errors and not syntax_errors:
        result["semantic_result"] = SemanticAnalyzer(tree).run()

    return result