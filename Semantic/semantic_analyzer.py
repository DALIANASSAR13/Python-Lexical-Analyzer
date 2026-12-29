"""
Phase 3 - Semantic Analyzer (shared integration point).

    result = SemanticAnalyzer(tree).run()

Runs scope analysis and then type checking over the
same Symbol Table, and merges everything into one result.

Interface agreed with Person 2 (Semantic/type_checker.py):

    class TypeChecker:
        def __init__(self, tree, table, scope_analyzer): ...
        def check(self): ...          # reports through table.error(msg, line, col)
        def type_of(self, node): ...  # optional; used to annotate the tree
"""

from .scope_analyzer import ScopeAnalyzer
from .annotated_tree import annotate


class SemanticResult:
    def __init__(self, tree, table, scope_analyzer, type_checker):
        self.tree = tree
        self.table = table
        self.scope_analyzer = scope_analyzer
        self.type_checker = type_checker

    @property
    def errors(self):
        return self.table.errors

    @property
    def warnings(self):
        return self.table.warnings

    def symbol_table_text(self):
        return self.table.format_table()

    def annotated_tree_text(self):
        extra = getattr(self.type_checker, "type_of", None)

        def note(node):
            if extra is None:
                return None
            t = extra(node)
            return str(t) if t else None

        return annotate(self.tree, self.scope_analyzer, note if extra else None)


class SemanticAnalyzer:
    def __init__(self, tree, run_type_checker=True):
        self.tree = tree
        self.run_type_checker = run_type_checker

    def run(self):
        scope_analyzer = ScopeAnalyzer(self.tree)
        table = scope_analyzer.analyze()

        checker = None
        if self.run_type_checker:
            try:
                from .type_checker import TypeChecker   # Person 2's module
            except ImportError:
                TypeChecker = None                       # not written yet

            if TypeChecker is not None:
                checker = TypeChecker(self.tree, table, scope_analyzer)
                checker.check()

        key = lambda d: (d.line is None, d.line or 0, d.column or 0)
        table.errors.sort(key=key)
        return SemanticResult(self.tree, table, scope_analyzer, checker)
