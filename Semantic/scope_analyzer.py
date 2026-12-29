"""
Phase 3 - Scope analysis over the Phase 2 parse tree

Three passes, so forward references to classes, fields and methods work the
way they do in Java, while local variables still obey declaration-before-use:

    Pass A: declare every class in the global scope.
    Pass B: for each class, declare fields, methods and method parameters.
    Pass C: walk method bodies and field initializers; open block scopes,
            declare locals, and check every identifier use.

Parse-tree shapes relied on (Parser/parser.py, Parser/expressions.py):
    FieldDecl   : Modifiers, Type, IDENTIFIER, [ASSIGN, Expression], ;
    MethodDecl  : Modifiers, ReturnType, MethodName, MethodBody
    MethodBody  : (, ParamList[Param[Type, IDENTIFIER]...], ), Block
    VarDecl     : Type, IDENTIFIER, [ASSIGN, Expression], ;
    ForStmt     : for ( ForInit ; Expression ; ForUpdate ) statement
    PostfixExpr : Primary, then any of Index / MemberAccess / Call
Leaves are Node("TYPE: lexeme") with node.token = (lexeme, type, line, col).
"""

from .symbol_table import (
    SymbolTable, BLOCK, CLASS, METHOD,
    K_CLASS, K_FIELD, K_PARAM, K_VAR,
)

PRIMITIVE_TYPES = {"int", "float", "boolean", "char", "String"}
TYPE_TOKENS = {"INT", "FLOAT", "BOOLEAN_TYPE", "CHAR", "STRING_TYPE",
               "IDENTIFIER"}


# ----------------------------------------------------------------------
# Helpers for reading parse-tree nodes
# ----------------------------------------------------------------------
def split_leaf(node):
    """(token_type, lexeme) if `node` is a token leaf, else None."""
    token = getattr(node, "token", None)
    if token is not None:
        return token[1], token[0]
    return None


def leaf_type(node):
    parts = split_leaf(node)
    return parts[0] if parts else None


def leaf_lexeme(node):
    parts = split_leaf(node)
    return parts[1] if parts else None


def position(node):
    token = getattr(node, "token", None)
    if token is None:
        return None, None
    return token[2], token[3]


def child_named(node, name):
    return next((c for c in node.children if c.name == name), None)


def first_leaf(node, *types):
    return next((c for c in node.children
                 if split_leaf(c) and (not types or leaf_type(c) in types)),
                None)


class ScopeAnalyzer:
    def __init__(self, tree, table=None):
        self.tree = tree
        self.table = table or SymbolTable()
        self.node_scopes = {}        # id(node) -> Scope, for tree annotation
        self.node_symbols = {}       # id(leaf) -> Symbol (declarations, uses)
        self._class_scopes = []      # (ClassDecl node, Scope)
        self._method_scopes = {}     # id(MethodDecl node) -> Scope

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def analyze(self):
        classes = [c for c in self.tree.children if c.name == "ClassDecl"]

        for node in classes:                      # Pass A
            self._declare_class(node)
        for node, scope in self._class_scopes:    # Pass B
            self._declare_members(node, scope)
        for node, scope in self._class_scopes:    # Pass C
            self._check_bodies(node, scope)

        self._check_main()
        self._sort_diagnostics()
        return self.table

    def scope_of(self, node):
        """Scope created for a node (class, method, block, for), if any."""
        return self.node_scopes.get(id(node))

    def symbol_of(self, leaf):
        """Symbol an identifier leaf declares or resolves to, if any."""
        return self.node_symbols.get(id(leaf))

    @property
    def errors(self):
        return self.table.errors

    @property
    def warnings(self):
        return self.table.warnings

    # ------------------------------------------------------------------
    # Types
    # ------------------------------------------------------------------
    def _type_text(self, type_node):
        """'int', 'Student', 'int[]' ... from a Type node (or a bare leaf)."""
        if split_leaf(type_node):
            return leaf_lexeme(type_node)
        base = first_leaf(type_node, *TYPE_TOKENS)
        dims = sum(1 for c in type_node.children if leaf_type(c) == "LSQU")
        return (leaf_lexeme(base) if base else "?") + "[]" * dims

    def _check_type(self, type_node):
        """Text of the type; reports it if the base is an unknown class."""
        text = self._type_text(type_node)
        base = first_leaf(type_node, "IDENTIFIER") \
            if not split_leaf(type_node) else type_node
        if base is not None and leaf_type(base) == "IDENTIFIER" \
                and self.table.lookup_class(leaf_lexeme(base)) is None:
            line, column = position(base)
            self.table.error(f"Undeclared type '{leaf_lexeme(base)}'",
                             line, column)
        return text

    # ------------------------------------------------------------------
    # Pass A: classes
    # ------------------------------------------------------------------
    def _declare_class(self, node):
        name_leaf = first_leaf(node, "IDENTIFIER")
        if name_leaf is None:
            return

        name = leaf_lexeme(name_leaf)
        line, column = position(name_leaf)
        symbol = self.table.declare(name, K_CLASS, name, line, column)
        if symbol:
            self.node_symbols[id(name_leaf)] = symbol

        # A duplicate class still gets a scope so its body is checked.
        scope = self.table.enter_scope(name, CLASS)
        self.table.exit_scope()
        self.node_scopes[id(node)] = scope
        self._class_scopes.append((node, scope))

    # ------------------------------------------------------------------
    # Pass B: members
    # ------------------------------------------------------------------
    def _declare_members(self, class_node, class_scope):
        member_list = child_named(class_node, "MemberList")
        if member_list is None:
            return

        self.table.reenter_scope(class_scope)
        for member in member_list.children:
            if member.name == "FieldDecl":
                self._declare_field(member)
            elif member.name == "MethodDecl":
                self._declare_method(member)
        self.table.reenter_scope(class_scope.parent)

    def _modifiers(self, member):
        mods = child_named(member, "Modifiers")
        if mods is None:
            return ()
        return tuple(leaf_lexeme(c) for c in mods.children if split_leaf(c))

    def _declare_field(self, node):
        type_node = child_named(node, "Type")
        name_leaf = first_leaf(node, "IDENTIFIER")
        if type_node is None or name_leaf is None:
            return

        data_type = self._check_type(type_node)
        line, column = position(name_leaf)
        symbol = self.table.declare(leaf_lexeme(name_leaf), K_FIELD, data_type,
                                    line, column, self._modifiers(node))
        if symbol:
            self.node_symbols[id(name_leaf)] = symbol

    def _declare_method(self, node):
        ret = child_named(node, "ReturnType")
        name_node = child_named(node, "MethodName")
        body = child_named(node, "MethodBody")
        if ret is None or name_node is None or body is None:
            return

        ret_leaf = first_leaf(ret)
        if ret_leaf is not None:                       # void
            return_type = leaf_lexeme(ret_leaf)
        else:                                          # a Type node
            return_type = self._check_type(child_named(ret, "Type"))

        params = []   # (type, name, line, column)
        param_list = child_named(body, "ParamList")
        for param in (param_list.children if param_list else []):
            if param.name != "Param":
                continue
            p_type = child_named(param, "Type")
            p_name = first_leaf(param, "IDENTIFIER")
            if p_type is None or p_name is None:
                continue
            p_line, p_col = position(p_name)
            params.append((self._check_type(p_type), leaf_lexeme(p_name),
                           p_line, p_col))

        name_leaf = first_leaf(name_node)
        name = leaf_lexeme(name_leaf)
        line, column = position(name_leaf)
        param_types = [p[0] for p in params]

        method = self.table.declare_method(
            name, return_type, param_types, [p[1] for p in params],
            line, column, self._modifiers(node),
        )
        if method:
            self.node_symbols[id(name_leaf)] = method

        # The method scope holds parameters and the body's locals (as in
        # Java, so a local cannot redeclare a parameter).
        scope = self.table.enter_scope(f"{name}({', '.join(param_types)})",
                                       METHOD)
        for p_type, p_name, p_line, p_col in params:
            self.table.declare(p_name, K_PARAM, p_type, p_line, p_col)
        self.table.exit_scope()

        self.node_scopes[id(node)] = scope
        self._method_scopes[id(node)] = scope

    # ------------------------------------------------------------------
    # Pass C: bodies
    # ------------------------------------------------------------------
    def _check_bodies(self, class_node, class_scope):
        member_list = child_named(class_node, "MemberList")
        if member_list is None:
            return

        self.table.reenter_scope(class_scope)
        for member in member_list.children:
            if member.name == "FieldDecl":
                self._visit_initializer(member.children)
            elif member.name == "MethodDecl":
                scope = self._method_scopes.get(id(member))
                body = child_named(member, "MethodBody")
                block = child_named(body, "Block") if body else None
                if scope is None or block is None:
                    continue
                self.table.reenter_scope(scope)
                self._visit_block(block, new_scope=False)
                self.table.reenter_scope(class_scope)
        self.table.reenter_scope(class_scope.parent)

    def _visit_initializer(self, children):
        """Expressions that follow '=' in a declaration."""
        after_assign = False
        for child in children:
            if after_assign and not split_leaf(child):
                self._visit_expression(child)
            elif leaf_type(child) == "ASSIGN":
                after_assign = True

    def _visit_block(self, node, new_scope=True):
        if new_scope:
            self.node_scopes[id(node)] = self.table.enter_scope(None, BLOCK)
        else:
            self.node_scopes[id(node)] = self.table.current_scope

        for child in node.children:
            self._visit_statement(child)

        if new_scope:
            self.table.exit_scope()

    def _visit_statement(self, node):
        if split_leaf(node) is not None:
            return
        name = node.name

        if name == "StmtList":
            for child in node.children:
                self._visit_statement(child)
        elif name == "Block":
            self._visit_block(node)
        elif name == "VarDecl":
            self._visit_var_decl(node)
        elif name == "ForStmt":
            self._visit_for(node)
        elif name in {"IfStmt", "WhileStmt"}:
            for child in node.children:
                self._visit_statement(child)
        else:
            # Expression, ReturnStmt, AssignStmt, ExprStmt ...
            self._visit_expression(node)

    def _visit_var_decl(self, node):
        type_node = child_named(node, "Type")
        name_leaf = first_leaf(node, "IDENTIFIER")
        if type_node is None or name_leaf is None:
            return

        data_type = self._check_type(type_node)
        line, column = position(name_leaf)
        # Declare first (as Java does), then check the initializer.
        symbol = self.table.declare(leaf_lexeme(name_leaf), K_VAR, data_type,
                                    line, column)
        if symbol:
            self.node_symbols[id(name_leaf)] = symbol

        self._visit_initializer(node.children)

    def _visit_for(self, node):
        self.node_scopes[id(node)] = self.table.enter_scope(None, BLOCK)

        for child in node.children:
            if child.name == "ForInit":
                if child_named(child, "Type") is not None:
                    self._visit_var_decl(child)
                else:
                    self._visit_expression(child)
            else:
                self._visit_statement(child)

        self.table.exit_scope()

    # ------------------------------------------------------------------
    # Expressions: identifier uses
    # ------------------------------------------------------------------
    def _visit_expression(self, node):
        if split_leaf(node) is not None:
            return
        if node.name == "PostfixExpr":
            self._visit_postfix(node)
            return
        for child in node.children:
            self._visit_expression(child)

    def _visit_postfix(self, node):
        children = node.children
        for i, child in enumerate(children):
            if child.name == "Primary":
                leaf = self._primary_name(child)
                if leaf is None:
                    self._visit_expression(child)       # literal or ( expr )
                    continue
                following = children[i + 1].name if i + 1 < len(children) \
                    else None
                if following == "Call":
                    self._use_method(leaf)
                elif following == "MemberAccess":
                    self._use_qualifier(leaf)
                else:
                    self._use_variable(leaf)
            elif child.name in {"Call", "Index"}:
                self._visit_expression(child)           # arguments / index
            # MemberAccess: the member name is not resolved by scope rules

    @staticmethod
    def _primary_name(primary):
        """The identifier leaf of a Primary that is just a name, else None."""
        if len(primary.children) == 1 and \
                leaf_type(primary.children[0]) in {"IDENTIFIER", "MAIN"}:
            return primary.children[0]
        return None

    def _use_variable(self, leaf):
        name = leaf_lexeme(leaf)
        symbol = self.table.lookup(name)
        if symbol is None:
            line, column = position(leaf)
            self.table.error(f"Undeclared variable '{name}'", line, column)
        else:
            self.node_symbols[id(leaf)] = symbol

    def _use_qualifier(self, leaf):
        """Name before '.', e.g. `obj` in obj.f or `System` in System.out.

        Resolved if declared; an undeclared Capitalized name is taken to be
        a library class (System, Math) rather than a missing variable.
        """
        name = leaf_lexeme(leaf)
        symbol = self.table.lookup(name)
        if symbol is not None:
            self.node_symbols[id(leaf)] = symbol
        elif not name[:1].isupper():
            line, column = position(leaf)
            self.table.error(f"Undeclared variable '{name}'", line, column)

    def _use_method(self, leaf):
        name = leaf_lexeme(leaf)
        overloads = self.table.lookup_method(name)
        if not overloads:
            line, column = position(leaf)
            self.table.error(f"Undeclared method '{name}'", line, column)
        else:
            self.node_symbols[id(leaf)] = overloads[0]

    # ------------------------------------------------------------------
    # Entry point check
    # ------------------------------------------------------------------
    def _check_main(self):
        mains = []
        for _, class_scope in self._class_scopes:
            mains.extend(class_scope.methods.get("main", []))

        if not mains:
            self.table.error(
                "Missing entry point: no 'public static void main' method "
                "found"
            )
            return

        if any({"public", "static"} <= set(m.modifiers)
               and m.data_type == "void" for m in mains):
            return

        for m in mains:
            missing = [w for w in ("public", "static") if w not in m.modifiers]
            if m.data_type != "void":
                missing.append("void return type")
            self.table.error(
                "Invalid entry point 'main': must be declared 'public static "
                f"void' (missing {', '.join(missing)})",
                m.line, m.column,
            )

    def _sort_diagnostics(self):
        key = lambda d: (d.line is None, d.line or 0, d.column or 0)
        self.table.errors.sort(key=key)
        self.table.warnings.sort(key=key)


def analyze(tree):
    """Convenience wrapper: returns (SymbolTable, ScopeAnalyzer)."""
    analyzer = ScopeAnalyzer(tree)
    table = analyzer.analyze()
    return table, analyzer
