"""
Phase 3 - Symbol Table & Scope Management

This module is independent of the parse tree. It exposes the interface that
the type checker uses:

    table = SymbolTable()
    table.enter_scope("Student", "class")
    table.declare("age", "field", "int", line, column)
    table.lookup("age")              -> Symbol or None (walks outwards)
    table.lookup_local("age")        -> Symbol or None (current scope only)
    table.lookup_method("run")       -> list[Symbol] (all overloads)
    table.exit_scope()

Errors never raise exceptions; they are collected in table.errors so the
analyzer can keep going and report everything in one run.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


# Scope kinds
GLOBAL = "global"
CLASS = "class"
METHOD = "method"
BLOCK = "block"

# Symbol kinds
K_CLASS = "class"
K_FIELD = "field"
K_METHOD = "method"
K_PARAM = "parameter"
K_VAR = "variable"


@dataclass
class SemanticError:
    message: str
    line: Optional[int] = None
    column: Optional[int] = None

    def __str__(self):
        if self.line is None:
            return f"Semantic Error: {self.message}"
        return (
            f"Semantic Error at line {self.line}, column {self.column}: "
            f"{self.message}"
        )


@dataclass
class SemanticWarning:
    message: str
    line: Optional[int] = None
    column: Optional[int] = None

    def __str__(self):
        if self.line is None:
            return f"Warning: {self.message}"
        return (
            f"Warning at line {self.line}, column {self.column}: "
            f"{self.message}"
        )


@dataclass
class Symbol:
    name: str
    kind: str                      # class / field / method / parameter / variable
    data_type: str                 # int, float, ..., class name, or return type
    scope_name: str                # qualified name of the declaring scope
    line: Optional[int] = None
    column: Optional[int] = None
    modifiers: Tuple[str, ...] = ()
    param_types: List[str] = field(default_factory=list)   # methods only
    param_names: List[str] = field(default_factory=list)   # methods only

    @property
    def is_method(self):
        return self.kind == K_METHOD

    def signature(self):
        return f"{self.name}({', '.join(self.param_types)})"


class Scope:
    def __init__(self, name, kind, parent=None):
        self.name = name              # qualified, e.g. "Student.main.block1"
        self.kind = kind
        self.parent = parent
        self.level = parent.level + 1 if parent else 0
        self.symbols = {}             # name -> Symbol (classes, fields, vars, params)
        self.methods = {}             # name -> [Symbol] (overloads)
        self.children = []
        self._block_counter = 0

    def next_block_name(self):
        self._block_counter += 1
        return f"{self.name}.block{self._block_counter}"

    def all_symbols(self):
        """Symbols in declaration order, methods included."""
        items = list(self.symbols.values())
        for overloads in self.methods.values():
            items.extend(overloads)
        items.sort(key=lambda s: (s.line or 0, s.column or 0))
        return items

    def __repr__(self):
        return f"Scope({self.name!r}, {self.kind}, level={self.level})"


class SymbolTable:
    def __init__(self):
        self.global_scope = Scope("global", GLOBAL)
        self.current_scope = self.global_scope
        self.errors: List[SemanticError] = []
        self.warnings: List[SemanticWarning] = []

    # ------------------------------------------------------------------
    # Error helpers
    # ------------------------------------------------------------------
    def error(self, message, line=None, column=None):
        self.errors.append(SemanticError(message, line, column))

    def warn(self, message, line=None, column=None):
        self.warnings.append(SemanticWarning(message, line, column))

    # ------------------------------------------------------------------
    # Scope management
    # ------------------------------------------------------------------
    def enter_scope(self, name, kind):
        """Create a child scope of the current scope and make it current."""
        parent = self.current_scope
        if kind == BLOCK:
            qualified = parent.next_block_name() if name is None else name
        elif parent is self.global_scope:
            qualified = name
        else:
            qualified = f"{parent.name}.{name}"

        scope = Scope(qualified, kind, parent)
        parent.children.append(scope)
        self.current_scope = scope
        return scope

    def reenter_scope(self, scope):
        """Make an already-created scope current again (second pass)."""
        self.current_scope = scope
        return scope

    def exit_scope(self):
        if self.current_scope.parent is None:
            raise RuntimeError("Cannot exit the global scope")
        self.current_scope = self.current_scope.parent
        return self.current_scope

    # ------------------------------------------------------------------
    # Declaration
    # ------------------------------------------------------------------
    def declare(self, name, kind, data_type, line=None, column=None,
                modifiers=()):
        """
        Declare a class, field, parameter or local variable in the current
        scope. Returns the Symbol, or None if it is a redeclaration (the
        error is recorded).
        """
        scope = self.current_scope
        existing = scope.symbols.get(name)

        if existing is not None:
            self.error(
                f"{kind.capitalize()} '{name}' is already declared in this "
                f"scope ({existing.kind} at line {existing.line}, "
                f"column {existing.column})",
                line, column,
            )
            return None

        if kind != K_CLASS:
            self._warn_if_shadowing(name, kind, line, column)

        symbol = Symbol(name, kind, data_type, scope.name, line, column,
                        tuple(modifiers))
        scope.symbols[name] = symbol
        return symbol

    def declare_method(self, name, return_type, param_types, param_names=(),
                       line=None, column=None, modifiers=()):
        """
        Declare a method in the current (class) scope. Overloading is allowed
        when the parameter types differ; the same name and parameter types
        is a redeclaration.
        """
        scope = self.current_scope
        param_types = list(param_types)

        for existing in scope.methods.get(name, []):
            if existing.param_types == param_types:
                self.error(
                    f"Method '{name}({', '.join(param_types)})' is already "
                    f"declared in class '{scope.name}' (line "
                    f"{existing.line}, column {existing.column})",
                    line, column,
                )
                return None

        symbol = Symbol(name, K_METHOD, return_type, scope.name, line, column,
                        tuple(modifiers), param_types, list(param_names))
        scope.methods.setdefault(name, []).append(symbol)
        return symbol

    def _warn_if_shadowing(self, name, kind, line, column):
        scope = self.current_scope.parent
        while scope is not None:
            outer = scope.symbols.get(name)
            if outer is not None and outer.kind != K_CLASS:
                self.warn(
                    f"{kind.capitalize()} '{name}' shadows {outer.kind} "
                    f"'{name}' declared at line {outer.line}, column "
                    f"{outer.column}",
                    line, column,
                )
                return
            scope = scope.parent

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------
    def lookup_local(self, name):
        return self.current_scope.symbols.get(name)

    def lookup(self, name):
        """Innermost declaration of `name`, searching outwards."""
        scope = self.current_scope
        while scope is not None:
            symbol = scope.symbols.get(name)
            if symbol is not None:
                return symbol
            scope = scope.parent
        return None

    def lookup_method(self, name):
        """All overloads of method `name` visible from the current scope."""
        scope = self.current_scope
        while scope is not None:
            overloads = scope.methods.get(name)
            if overloads:
                return list(overloads)
            scope = scope.parent
        return []

    def lookup_class(self, name):
        symbol = self.global_scope.symbols.get(name)
        return symbol if symbol and symbol.kind == K_CLASS else None

    def enclosing_class_scope(self):
        scope = self.current_scope
        while scope is not None and scope.kind != CLASS:
            scope = scope.parent
        return scope

    def enclosing_method_scope(self):
        scope = self.current_scope
        while scope is not None and scope.kind != METHOD:
            scope = scope.parent
        return scope

    # ------------------------------------------------------------------
    # Traversal and output
    # ------------------------------------------------------------------
    def all_scopes(self):
        """Every scope, parents before children, in creation order."""
        result = []

        def walk(scope):
            result.append(scope)
            for child in scope.children:
                walk(child)

        walk(self.global_scope)
        return result

    def all_symbols(self):
        symbols = []
        for scope in self.all_scopes():
            symbols.extend(scope.all_symbols())
        return symbols

    def format_table(self):
        """Readable dump of every scope and its declarations."""
        headers = ["Name", "Kind", "Type", "Scope", "Line", "Column",
                   "Details"]
        lines = ["SYMBOL TABLE", "=" * 12]

        for scope in self.all_scopes():
            lines.append("")
            lines.append(
                f"Scope: {scope.name}  [{scope.kind}, level {scope.level}]"
            )

            symbols = scope.all_symbols()
            if not symbols:
                lines.append("  (empty)")
                continue

            rows = []
            for s in symbols:
                if s.kind == K_METHOD:
                    details = " ".join(s.modifiers + (s.signature(),))
                else:
                    details = " ".join(s.modifiers)
                rows.append([
                    s.name, s.kind, s.data_type, s.scope_name,
                    str(s.line if s.line is not None else "-"),
                    str(s.column if s.column is not None else "-"),
                    details,
                ])

            widths = [
                max(len(headers[i]), *(len(r[i]) for r in rows))
                for i in range(len(headers))
            ]

            def fmt(cells):
                return "  " + "  ".join(
                    c.ljust(widths[i]) for i, c in enumerate(cells)
                ).rstrip()

            lines.append(fmt(headers))
            lines.append("  " + "  ".join("-" * w for w in widths))
            lines.extend(fmt(r) for r in rows)

        return "\n".join(lines)
