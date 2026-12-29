
from .scope_analyzer import (
    leaf_type,
    leaf_lexeme,
    position,
    child_named,
    first_leaf
)


NUMERIC_TYPES = {"int", "float"}
ERROR_TYPE = "error"

BINARY_NODES = {
    "OrExpr",
    "AndExpr",
    "EqualityExpr",
    "RelationalExpr",
    "AdditiveExpr",
    "MultiplicativeExpr"
}


class TypeChecker:

    # ==========================================
    # Initialization
    # ==========================================

    def __init__(self, tree, table, scope_analyzer):
        self.tree = tree
        self.table = table
        self.scope_analyzer = scope_analyzer

        self.node_types = {}
        self.current_return_type = None

    def check(self):
        self.visit(self.tree)

        # Annotate remaining resolved identifiers
        for node in self.tree.walk():
            symbol = self.scope_analyzer.symbol_of(node)

            if symbol is not None:
                if self.type_of(node) is None:
                    self.set_type(node, symbol.data_type)

    def type_of(self, node):
        return self.node_types.get(id(node))

    def set_type(self, node, data_type):
        self.node_types[id(node)] = data_type
        return data_type

    # ==========================================
    # Error Handling
    # ==========================================

    def error(self, node, message):
        for leaf in node.walk():
            if leaf.token is not None:
                line, column = position(leaf)
                self.table.error(message, line, column)
                return

        self.table.error(message)

    # ==========================================
    # Type Compatibility
    # ==========================================

    def is_compatible(self, expected, actual):

        if ERROR_TYPE in {expected, actual}:
            return True

        if expected == actual:
            return True

        # Implicit widening conversion
        if expected == "float" and actual == "int":
            return True

        return False

    # ==========================================
    # Literal and Identifier Type Inference
    # ==========================================

    def infer_leaf(self, node):
        token_type = leaf_type(node)
        lexeme = leaf_lexeme(node)

        if token_type == "NUMBER":
            data_type = "float" if "." in lexeme else "int"

        elif token_type == "BOOLEAN":
            data_type = "boolean"

        elif token_type == "STRING":

            if (
                lexeme.startswith("'")
                and lexeme.endswith("'")
                and len(lexeme) == 3
            ):
                data_type = "char"
            else:
                data_type = "String"

        elif token_type in {"IDENTIFIER", "MAIN"}:

            symbol = self.scope_analyzer.symbol_of(node)

            if symbol is None:
                data_type = ERROR_TYPE
            else:
                data_type = symbol.data_type

        else:
            return None

        return self.set_type(node, data_type)

    # ==========================================
    # Binary Operators
    # ==========================================

    def binary_type(self, left, operator, right, node):

        if ERROR_TYPE in {left, right}:
            return ERROR_TYPE

        # Arithmetic operators
        if operator in {"+", "-", "*", "/", "%"}:

            if left in NUMERIC_TYPES and right in NUMERIC_TYPES:

                if "float" in {left, right}:
                    return "float"

                return "int"

        # Relational operators
        elif operator in {"<", ">", "<=", ">="}:

            if left in NUMERIC_TYPES and right in NUMERIC_TYPES:
                return "boolean"

        # Equality operators
        elif operator in {"==", "!="}:

            if left == right and left != "void":
                return "boolean"

            if left in NUMERIC_TYPES and right in NUMERIC_TYPES:
                return "boolean"

        # Logical operators
        elif operator in {"&&", "||"}:

            if left == "boolean" and right == "boolean":
                return "boolean"

        self.error(
            node,
            f"Invalid operands for '{operator}': "
            f"{left} and {right}"
        )

        return ERROR_TYPE

    # ==========================================
    # Unary Operators
    # ==========================================

    def unary_type(self, operator, operand, node):

        if operand == ERROR_TYPE:
            return ERROR_TYPE

        if operator == "!" and operand == "boolean":
            return "boolean"

        if operator in {"+", "-"} and operand in NUMERIC_TYPES:
            return operand

        self.error(
            node,
            f"Invalid operand for '{operator}': {operand}"
        )

        return ERROR_TYPE

    # ==========================================
    # Expression Type Inference
    # ==========================================

    def infer_expression(self, node):

        cached = self.type_of(node)

        if cached is not None:
            return cached

        if node.token is not None:
            return self.infer_leaf(node) or ERROR_TYPE

        if node.name == "InvalidExpression":
            return self.set_type(node, ERROR_TYPE)

        children = node.children

        if not children:
            return self.set_type(node, ERROR_TYPE)

        # Primary expressions
        if node.name == "Primary":

            if len(children) == 1:
                result = self.infer_expression(children[0])

            else:
                expression = child_named(node, "Expression")

                result = (
                    self.infer_expression(expression)
                    if expression is not None
                    else ERROR_TYPE
                )

            return self.set_type(node, result)

        # Unary expressions
        if node.name == "UnaryExpr" and len(children) == 2:

            operator = leaf_lexeme(children[0])
            operand = self.infer_expression(children[1])

            result = self.unary_type(
                operator,
                operand,
                children[0]
            )

            return self.set_type(node, result)

        # Postfix expressions
        if node.name == "PostfixExpr":

            result = self.infer_postfix(node)

            return self.set_type(node, result)

        # Binary expressions
        if node.name in BINARY_NODES:

            result = self.infer_expression(children[0])

            for i in range(1, len(children) - 1, 2):

                operator = leaf_lexeme(children[i])

                right = self.infer_expression(
                    children[i + 1]
                )

                result = self.binary_type(
                    result,
                    operator,
                    right,
                    children[i]
                )

            return self.set_type(node, result)

        # Single-child expression wrappers
        if len(children) == 1:

            result = self.infer_expression(children[0])

            return self.set_type(node, result)

        return self.set_type(node, ERROR_TYPE)

    # ==========================================
    # Variable and Field Declarations
    # ==========================================

    def check_declaration(self, node):

        name_leaf = first_leaf(node, "IDENTIFIER")

        if name_leaf is None:
            return

        symbol = self.scope_analyzer.symbol_of(name_leaf)
        expression = child_named(node, "Expression")

        if symbol is None:

            if expression is not None:
                self.infer_expression(expression)

            return

        expected = symbol.data_type

        self.set_type(name_leaf, expected)

        if expression is None:
            return

        actual = self.infer_expression(expression)

        if not self.is_compatible(expected, actual):

            self.error(
                name_leaf,
                f"Cannot initialize '{symbol.name}' "
                f"of type {expected} with {actual}"
            )

    # ==========================================
    # Assignment Statements
    # ==========================================

    def check_assignment(self, node):

        expressions = [
            child for child in node.children
            if child.name == "Expression"
        ]

        if len(expressions) != 2:
            return

        left, right = expressions

        expected = self.infer_expression(left)
        actual = self.infer_expression(right)

        if not self.is_compatible(expected, actual):

            self.error(
                left,
                f"Cannot assign {actual} to {expected}"
            )

    # ==========================================
    # Condition Checking
    # ==========================================

    def check_condition(self, node):

        condition = child_named(node, "Expression")

        if condition is None:
            return

        data_type = self.infer_expression(condition)

        if data_type not in {"boolean", ERROR_TYPE}:

            self.error(
                condition,
                f"Condition must be boolean, "
                f"found {data_type}"
            )

    # ==========================================
    # Return Statement Checking
    # ==========================================

    def check_return(self, node):

        expected = self.current_return_type

        if expected is None:
            return

        expression = child_named(node, "Expression")

        # Return without a value
        if expression is None:

            if expected != "void":

                self.error(
                    node,
                    f"Expected return value of type {expected}"
                )

            return

        actual = self.infer_expression(expression)

        # Void methods cannot return values
        if expected == "void":

            self.error(
                node,
                "Void method cannot return a value"
            )

        elif not self.is_compatible(expected, actual):

            self.error(
                node,
                f"Expected return type {expected}, "
                f"found {actual}"
            )

    # ==========================================
    # Return Path Analysis
    # ==========================================

    def guarantees_return(self, node):

        if node.name == "ReturnStmt":
            return True

        if node.name in {"Block", "StmtList"}:

            return any(
                self.guarantees_return(child)
                for child in node.children
            )

        if node.name == "IfStmt":

            branches = [
                child for child in node.children
                if child.token is None
                and child.name != "Expression"
            ]

            return (
                len(branches) == 2
                and all(
                    self.guarantees_return(branch)
                    for branch in branches
                )
            )

        return False

    # ==========================================
    # Method Declaration Checking
    # ==========================================

    def check_method(self, node):

        name_node = child_named(node, "MethodName")
        body = child_named(node, "MethodBody")

        if name_node is None or body is None:
            return

        name_leaf = first_leaf(name_node)

        if name_leaf is None:
            return

        symbol = self.scope_analyzer.symbol_of(name_leaf)

        previous_type = self.current_return_type

        if symbol is not None:

            self.current_return_type = symbol.data_type
            self.set_type(name_leaf, symbol.data_type)

        else:

            return_node = child_named(node, "ReturnType")

            if return_node is not None:

                self.current_return_type = "".join(
                    leaf_lexeme(leaf)
                    for leaf in return_node.walk()
                    if leaf.token is not None
                )

            else:
                self.current_return_type = ERROR_TYPE

        block = child_named(body, "Block")

        if block is not None:

            self.visit(block)

            if (
                self.current_return_type not in {
                    "void", ERROR_TYPE, None
                }
                and not self.guarantees_return(block)
            ):

                self.error(
                    name_leaf,
                    f"Method '{leaf_lexeme(name_leaf)}' "
                    f"may not return a value on all paths"
                )

        self.current_return_type = previous_type

    # ==========================================
    # Class Scope Lookup
    # ==========================================

    def find_class_scope(self, class_name):

        for scope in self.table.global_scope.children:

            if (
                scope.kind == "class"
                and scope.name == class_name
            ):
                return scope

        return None

    # ==========================================
    # Method Call Checking
    # ==========================================

    def check_call(self, call_node, candidates, name_leaf):

        arg_list = child_named(call_node, "ArgList")

        arguments = [
            child for child in arg_list.children
            if child.name == "Expression"
        ] if arg_list else []

        actual_types = [
            self.infer_expression(arg)
            for arg in arguments
        ]

        if ERROR_TYPE in actual_types:
            return self.set_type(call_node, ERROR_TYPE)

        if not candidates:
            return self.set_type(call_node, ERROR_TYPE)

        matches = []

        for method in candidates:

            expected_types = method.param_types

            # Argument count
            if len(expected_types) != len(actual_types):
                continue

            # Argument type compatibility
            if all(
                self.is_compatible(expected, actual)
                for expected, actual
                in zip(expected_types, actual_types)
            ):

                cost = sum(
                    expected != actual
                    for expected, actual
                    in zip(expected_types, actual_types)
                )

                matches.append((cost, method))

        if not matches:

            self.error(
                name_leaf,
                f"No matching method for "
                f"'{leaf_lexeme(name_leaf)}"
                f"({', '.join(actual_types)})'"
            )

            return self.set_type(call_node, ERROR_TYPE)

        # Prefer exact matches over implicit conversions
        matches.sort(key=lambda item: item[0])

        if (
            len(matches) > 1
            and matches[0][0] == matches[1][0]
        ):

            self.error(
                name_leaf,
                "Ambiguous method call"
            )

            return self.set_type(call_node, ERROR_TYPE)

        method = matches[0][1]

        # Link the identifier to the selected overload
        self.scope_analyzer.node_symbols[
            id(name_leaf)
        ] = method

        self.set_type(name_leaf, method.data_type)

        return self.set_type(call_node, method.data_type)

    # ==========================================
    # Array Index Checking
    # ==========================================

    def check_index(self, node, array_type):

        expression = child_named(node, "Expression")

        if expression is None:
            return self.set_type(node, ERROR_TYPE)

        index_type = self.infer_expression(expression)

        if ERROR_TYPE in {array_type, index_type}:
            return self.set_type(node, ERROR_TYPE)

        valid = True

        if index_type != "int":

            self.error(
                expression,
                f"Array index must be int, "
                f"found {index_type}"
            )

            valid = False

        if not array_type.endswith("[]"):

            self.error(
                node,
                f"Cannot index non-array type {array_type}"
            )

            valid = False

        if not valid:
            return self.set_type(node, ERROR_TYPE)

        return self.set_type(node, array_type[:-2])

    # ==========================================
    # Postfix Expressions
    # ==========================================

    def check_builtin_println(self, node):
        children = node.children
        if [child.name for child in children] != [
            "Primary", "MemberAccess", "MemberAccess", "Call"
        ]:
            return None

        system, out, println = [
            first_leaf(child, "IDENTIFIER") for child in children[:3]
        ]
        if any(leaf is None for leaf in (system, out, println)):
            return None
        if [leaf_lexeme(leaf) for leaf in (system, out, println)] != [
            "System", "out", "println"
        ]:
            return None
        if self.scope_analyzer.symbol_of(system) is not None:
            return None

        call = children[3]
        arg_list = child_named(call, "ArgList")
        args = [child for child in arg_list.children
                if child.name == "Expression"] if arg_list is not None else []
        valid = True
        for arg in args:
            actual = self.infer_expression(arg)
            if actual == ERROR_TYPE:
                valid = False
            elif actual not in {"int", "float", "boolean", "char", "String"}:
                self.error(arg, f"Invalid println argument type: {actual}")
                valid = False

        self.set_type(system, "System")
        self.set_type(children[0], "System")
        self.set_type(out, "PrintStream")
        self.set_type(children[1], "PrintStream")
        result = "void" if valid else ERROR_TYPE
        for item in (println, children[2], call):
            self.set_type(item, result)
        return result

    def infer_postfix(self, node):

        builtin_type = self.check_builtin_println(node)
        if builtin_type is not None:
            return builtin_type

        children = node.children

        if not children:
            return ERROR_TYPE

        primary = children[0]

        name_leaf = first_leaf(
            primary, "IDENTIFIER", "MAIN"
        )

        result = self.infer_expression(primary)

        candidates = []
        pending_member = None
        pending_primary = None
        pending_call = False

        # Direct method call
        if (
            name_leaf is not None
            and len(children) > 1
            and children[1].name == "Call"
        ):

            pending_call = True
            pending_primary = primary

            symbol = self.scope_analyzer.symbol_of(name_leaf)

            if symbol is not None and symbol.kind == "method":

                scope = self.find_class_scope(
                    symbol.scope_name
                )

                if scope is not None:

                    candidates = scope.methods.get(
                        symbol.name, []
                    )

        for i in range(1, len(children)):

            suffix = children[i]

            # Array indexing
            if suffix.name == "Index":

                result = self.check_index(suffix, result)

                candidates = []
                pending_call = False
                name_leaf = None

            # Field or method access
            elif suffix.name == "MemberAccess":

                previous_type = result

                name_leaf = first_leaf(
                    suffix, "IDENTIFIER", "MAIN"
                )

                candidates = []
                pending_call = False
                pending_primary = None
                pending_member = None

                if name_leaf is None:

                    result = self.set_type(
                        suffix, ERROR_TYPE
                    )

                    continue

                member_name = leaf_lexeme(name_leaf)

                following_call = (
                    i + 1 < len(children)
                    and children[i + 1].name == "Call"
                )

                scope = self.find_class_scope(previous_type)

                if scope is None:

                    if previous_type != ERROR_TYPE:

                        self.error(
                            name_leaf,
                            f"Type {previous_type} "
                            f"has no accessible members"
                        )

                    elif i == 1:

                        qualifier = first_leaf(
                            primary, "IDENTIFIER", "MAIN"
                        )

                        if (
                            qualifier is not None
                            and self.scope_analyzer.symbol_of(
                                qualifier
                            ) is None
                            and leaf_lexeme(qualifier)[:1].isupper()
                        ):

                            self.error(
                                qualifier,
                                f"Unknown class or qualifier "
                                f"'{leaf_lexeme(qualifier)}'"
                            )

                    result = self.set_type(
                        suffix, ERROR_TYPE
                    )

                    pending_call = following_call

                    continue

                if following_call:

                    pending_call = True
                    pending_member = suffix

                    candidates = scope.methods.get(
                        member_name, []
                    )

                    if not candidates:

                        self.error(
                            name_leaf,
                            f"Unknown method '{member_name}' "
                            f"in class '{scope.name}'"
                        )

                    result = ERROR_TYPE

                else:

                    symbol = scope.symbols.get(member_name)

                    if symbol is None:

                        self.error(
                            name_leaf,
                            f"Unknown member '{member_name}' "
                            f"in class '{scope.name}'"
                        )

                        result = ERROR_TYPE

                    else:

                        result = symbol.data_type

                        self.scope_analyzer.node_symbols[
                            id(name_leaf)
                        ] = symbol

                        self.set_type(name_leaf, result)

                    self.set_type(suffix, result)

            # Method calls
            elif suffix.name == "Call":

                if pending_call and name_leaf is not None:

                    result = self.check_call(
                        suffix,
                        candidates,
                        name_leaf
                    )

                else:

                    arg_list = child_named(suffix, "ArgList")

                    if arg_list is not None:

                        for arg in arg_list.children:

                            if arg.name == "Expression":
                                self.infer_expression(arg)

                    if result != ERROR_TYPE:

                        self.error(
                            suffix,
                            "Invalid method call"
                        )

                    result = self.set_type(
                        suffix, ERROR_TYPE
                    )

                if pending_member is not None:
                    self.set_type(pending_member, result)

                if pending_primary is not None:
                    self.set_type(pending_primary, result)

                candidates = []
                pending_call = False
                pending_member = None
                pending_primary = None
                name_leaf = None

        return result

    # ==========================================
    # For Loop Initialization
    # ==========================================

    def check_for_init(self, node):

        if child_named(node, "Type") is not None:

            self.check_declaration(node)

        elif first_leaf(node, "ASSIGN") is not None:

            self.check_assignment(node)

        else:

            for child in node.children:
                self.visit(child)

    # ==========================================
    # For Loop Update
    # ==========================================

    def check_for_update(self, node):

        if first_leaf(node, "ASSIGN") is not None:

            self.check_assignment(node)

        else:

            for child in node.children:
                self.visit(child)

    # ==========================================
    # Parse Tree Traversal
    # ==========================================

    def visit(self, node):

        name = node.name

        if name == "MethodDecl":

            self.check_method(node)
            return

        if name in {"VarDecl", "FieldDecl"}:

            self.check_declaration(node)
            return

        if name == "AssignStmt":

            self.check_assignment(node)
            return

        if name == "ReturnStmt":

            self.check_return(node)
            return

        if name == "ForInit":

            self.check_for_init(node)
            return

        if name == "ForUpdate":

            self.check_for_update(node)
            return

        if name in {"IfStmt", "WhileStmt", "ForStmt"}:

            self.check_condition(node)

            for child in node.children:

                if child.name != "Expression":
                    self.visit(child)

            return

        if name == "Expression":

            self.infer_expression(node)
            return

        # Visit remaining children recursively
        for child in node.children:
            self.visit(child)
