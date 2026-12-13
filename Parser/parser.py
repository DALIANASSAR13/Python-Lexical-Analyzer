
from .parse_tree import Node
from .expressions import ExpressionParserMixin


class Parser(ExpressionParserMixin):

    # ==========================================
    # Initialization and Token Handling
    # ==========================================

    def __init__(self, tokens, lexical_errors=None):
        self.tokens = list(tokens)
        self.position = 0

        self.errors = []
        self.lexical_errors = lexical_errors or []

        # Add EOF token if it does not exist
        if not self.tokens or self.tokens[-1][1] != "EOF":
            if self.tokens:
                last_token = self.tokens[-1]
                line = last_token[2]
                column = last_token[3] + len(last_token[0])
            else:
                line = 1
                column = 1

            self.tokens.append(("$", "EOF", line, column))

    # Get the current token
    def current_token(self):
        return self.tokens[self.position]

    # Look ahead without consuming the token
    def peek_token(self, offset=1):
        index = self.position + offset

        if index < len(self.tokens):
            return self.tokens[index]

        return self.tokens[-1]

    # Check the current token type
    def check(self, token_type):
        return self.current_token()[1] == token_type

    # Move to the next token
    def advance(self):
        token = self.current_token()

        if not self.check("EOF"):
            self.position += 1

        return token

    # Match and consume a token if it has the expected type
    def match(self, token_type):
        if self.check(token_type):
            return self.advance()

        return None

    # Add a syntax error
    def add_error(self, message):
        token = self.current_token()
        lexeme, token_type, line, column = token

        self.errors.append(
            f"Syntax Error at line {line}, column {column}: "
            f"{message}. Found '{lexeme}' ({token_type})"
        )

    # Expect a specific token
    def expect(self, token_type, message=None):
        if self.check(token_type):
            return self.advance()

        self.add_error(message or f"Expected {token_type}")
        return None

    # Create a parse tree node
    def make_node(self, name, children=None):
        return Node(name, children or [])

    # Convert a token into a leaf node
    def token_node(self, token):
        lexeme, token_type, line, column = token
        return Node(f"{token_type}: {lexeme}", [], token)

    # ==========================================
    # Program and Class Declarations
    # ==========================================

    # Start parsing the complete program
    def parse(self):
        children = []

        while not self.check("EOF"):
            old_position = self.position

            if self.check("CLASS"):
                children.append(self.parse_class())
            else:
                self.add_error("Expected a class declaration")
                self.advance()

            # Prevent infinite loops during error recovery
            if self.position == old_position:
                self.advance()
        if not children and not self.errors:
            self.add_error("Program must contain at least one class declaration")

        return self.make_node("Program", children)

    # Parse a class declaration
    def parse_class(self):
        children = []

        token = self.expect("CLASS", "Expected 'class'")
        if token:
            children.append(self.token_node(token))

        token = self.expect("IDENTIFIER", "Expected class name")
        if token:
            children.append(self.token_node(token))

        token = self.expect("LCUR", "Expected '{' after class name")
        if token:
            children.append(self.token_node(token))

        children.append(self.parse_member_list())

        token = self.expect("RCUR", "Expected '}' at the end of class")
        if token:
            children.append(self.token_node(token))

        return self.make_node("ClassDecl", children)

    # ==========================================
    # Class Members
    # ==========================================

    # Parse all members inside a class
    def parse_member_list(self):
        children = []

        while not self.check("RCUR") and not self.check("EOF") and not self.check("CLASS"):
            old_position = self.position

            member = self.parse_member()

            if member is not None:
                children.append(member)

            # Prevent infinite loops
            if self.position == old_position:
                self.add_error("Invalid class member")
                self.advance()

        return self.make_node("MemberList", children)

    # Parse a member: FieldDecl or MethodDecl
    def parse_member(self):
        children = []

        modifiers = self.parse_modifiers()
        children.append(modifiers)

        # Void can only be used as a method return type
        if self.check("VOID"):
            children.append(self.make_node("ReturnType", [self.token_node(self.advance())]))

            name = self.parse_method_name()

            if name is None:
                return self.make_node("InvalidMethodDecl", children)

            children.append(self.make_node("MethodName", [name]))
            children.append(self.parse_method_tail())

            return self.make_node("MethodDecl", children)

        # Parse the data type
        data_type = self.parse_type()

        if data_type is None:
            return self.make_node("InvalidMember", children)

        children.append(data_type)

        name_token = self.current_token()

        if name_token[1] not in {"IDENTIFIER", "MAIN"}:
            self.add_error("Expected field or method name")
            return self.make_node("InvalidMember", children)

        self.advance()
        children.append(self.token_node(name_token))

        # MAIN is allowed as a method name, not a field name
        if name_token[1] == "MAIN":
            if not self.check("LPAR"):
                self.add_error("'main' must be declared as a method")
                return self.make_node("InvalidMember", children)

        # Method declaration
        if self.check("LPAR"):
            children[1] = self.make_node("ReturnType", [children[1]])
            children[2] = self.make_node("MethodName", [children[2]])
            children.append(self.parse_method_tail())
            return self.make_node("MethodDecl", children)

        # Field declaration with optional initialization
        if self.check("ASSIGN"):
            token = self.advance()
            children.append(self.token_node(token))
            children.append(self.parse_expression())

        semicolon = self.expect(
            "SEMICOLON",
            "Expected ';' after field declaration"
        )

        if semicolon:
            children.append(self.token_node(semicolon))

        return self.make_node("FieldDecl", children)

    # Parse optional modifiers: public, static
    def parse_modifiers(self):
        children = []

        while self.check("PUBLIC") or self.check("STATIC"):
            children.append(self.token_node(self.advance()))

        return self.make_node("Modifiers", children)

    # Parse data types (excluding void)
    def parse_type(self):
        valid_types = {
            "INT",
            "FLOAT",
            "BOOLEAN_TYPE",
            "CHAR",
            "STRING_TYPE",
            "IDENTIFIER"
        }

        if self.current_token()[1] in valid_types:
            children = [self.token_node(self.advance())]
            while self.check("LSQU"):
                children.append(self.token_node(self.advance()))
                end = self.expect("RSQU", "Expected ']' in array type")
                if not end:
                    break
                children.append(self.token_node(end))
            return self.make_node("Type", children)

        self.add_error("Expected a valid data type")
        return None

    # Parse method name
    def parse_method_name(self):
        if self.check("IDENTIFIER") or self.check("MAIN"):
            return self.token_node(self.advance())

        self.add_error("Expected method name")
        return None

    # ==========================================
    # Method Parameters and Body
    # ==========================================

    # Parse method parameters
    def parse_param_list(self):
        children = []

        # Empty parameter list is allowed
        if self.check("RPAR"):
            return self.make_node("ParamList", children)

        while not self.check("RPAR") and not self.check("EOF"):
            old_position = self.position

            param_children = []

            param_type = self.parse_type()

            if param_type is None:
                self.add_error("Expected parameter type")
                break

            param_children.append(param_type)

            param_name = self.expect(
                "IDENTIFIER",
                "Expected parameter name"
            )

            if param_name:
                param_children.append(self.token_node(param_name))

            children.append(
                self.make_node("Param", param_children)
            )

            comma = self.match("COMMA")

            if comma:
                children.append(self.token_node(comma))
                if self.check("RPAR"):
                    self.add_error("Expected parameter after ','")
                    break
            else:
                break

            if self.position == old_position:
                break

        return self.make_node("ParamList", children)

    # Parse the rest of a method declaration
    # Starts at LPAR
    def parse_method_tail(self):
        children = []

        left_paren = self.expect(
            "LPAR",
            "Expected '(' after method name"
        )

        if left_paren:
            children.append(self.token_node(left_paren))

        children.append(self.parse_param_list())

        right_paren = self.expect(
            "RPAR",
            "Expected ')' after parameters"
        )

        if right_paren:
            children.append(self.token_node(right_paren))

        children.append(self.parse_block())

        return self.make_node("MethodBody", children)

    # ==========================================
    # Blocks and Statements
    # ==========================================

    # Parse a block: { statements }
    def parse_block(self):
        children = []

        left_brace = self.expect(
            "LCUR",
            "Expected '{' to start block"
        )

        if left_brace:
            children.append(self.token_node(left_brace))

        children.append(self.parse_stmt_list())

        right_brace = self.expect(
            "RCUR",
            "Expected '}' to close block"
        )

        if right_brace:
            children.append(self.token_node(right_brace))

        return self.make_node("Block", children)

    # Parse a list of statements
    def parse_stmt_list(self):
        children = []

        while not self.check("RCUR") and not self.check("EOF"):
            old_position = self.position

            statement = self.parse_statement()

            if statement is not None:
                children.append(statement)

            # Prevent infinite loops
            if self.position == old_position:
                self.add_error("Unable to parse statement")

                self.synchronize({
                    "SEMICOLON",
                    "RCUR",
                    "IF",
                    "WHILE",
                    "FOR",
                    "RETURN",
                    "LCUR",
                    "INT",
                    "FLOAT",
                    "BOOLEAN_TYPE",
                    "CHAR",
                    "STRING_TYPE"
                })

                if self.position == old_position:
                    self.advance()

        return self.make_node("StmtList", children)

    # Parse one statement
    def parse_statement(self):
        if self.check("LCUR"):
            return self.parse_block()

        if self.check("IF"):
            return self.parse_if_stmt()

        if self.check("WHILE"):
            return self.parse_while_stmt()

        if self.check("FOR"):
            return self.parse_for_stmt()

        if self.check("RETURN"):
            return self.parse_return_stmt()

        if self._looks_like_variable_declaration():
            return self.parse_var_decl()

        return self._parse_assignment_or_expression()

    # ==========================================
    # If Statement
    # ==========================================

    def parse_if_stmt(self):
        children = []

        token = self.expect("IF", "Expected 'if'")
        if token:
            children.append(self.token_node(token))

        token = self.expect("LPAR", "Expected '(' after if")
        if token:
            children.append(self.token_node(token))

        if self.check("RPAR"):
            self.add_error("Expected condition inside if statement")
        else:
            children.append(self.parse_expression())

        token = self.expect("RPAR", "Expected ')' after if condition")
        if token:
            children.append(self.token_node(token))

        # Parse the if body
        children.append(self.parse_statement())

        # ELSE belongs to the nearest unmatched IF
        if self.check("ELSE"):
            token = self.advance()
            children.append(self.token_node(token))

            children.append(self.parse_statement())

        return self.make_node("IfStmt", children)

    # ==========================================
    # While Statement
    # ==========================================

    def parse_while_stmt(self):
        children = []

        token = self.expect("WHILE", "Expected 'while'")
        if token:
            children.append(self.token_node(token))

        token = self.expect("LPAR", "Expected '(' after while")
        if token:
            children.append(self.token_node(token))

        if self.check("RPAR"):
            self.add_error("Expected condition inside while statement")
        else:
            children.append(self.parse_expression())

        token = self.expect("RPAR", "Expected ')' after while condition")
        if token:
            children.append(self.token_node(token))

        children.append(self.parse_statement())

        return self.make_node("WhileStmt", children)

    # ==========================================
    # For Statement
    # ==========================================

    def parse_for_stmt(self):
        children = []

        token = self.expect("FOR", "Expected 'for'")
        if token:
            children.append(self.token_node(token))

        token = self.expect("LPAR", "Expected '(' after for")
        if token:
            children.append(self.token_node(token))

        # Initialization
        if not self.check("SEMICOLON"):
            children.append(self.parse_for_init())
        else:
            children.append(self.make_node("ForInit", []))

        token = self.expect(
            "SEMICOLON",
            "Expected ';' after for initialization"
        )

        if token:
            children.append(self.token_node(token))

        # Condition
        if not self.check("SEMICOLON"):
            children.append(self.parse_expression())
        else:
            self.add_error("Expected condition in for loop")

        token = self.expect(
            "SEMICOLON",
            "Expected ';' after for condition"
        )

        if token:
            children.append(self.token_node(token))

        # Update
        if not self.check("RPAR"):
            children.append(self.parse_for_update())
        else:
            children.append(self.make_node("ForUpdate", []))

        token = self.expect(
            "RPAR",
            "Expected ')' after for update"
        )

        if token:
            children.append(self.token_node(token))

        children.append(self.parse_statement())

        return self.make_node("ForStmt", children)

    # Parse for-loop initialization
    # Does not consume the semicolon
    def parse_for_init(self):
        children = []

        if self._looks_like_variable_declaration():
            data_type = self.parse_type()

            if data_type:
                children.append(data_type)

            name = self.expect(
                "IDENTIFIER",
                "Expected variable name in for initialization"
            )

            if name:
                children.append(self.token_node(name))

            if self.check("ASSIGN"):
                token = self.advance()
                children.append(self.token_node(token))
                children.append(self.parse_expression())

        else:
            expression = self.parse_expression()
            children.append(expression)

            if self.check("ASSIGN"):
                if not self.is_assignable(expression):
                    self.add_error("Expected assignable target before '='")
                token = self.advance()
                children.append(self.token_node(token))
                children.append(self.parse_expression())

        return self.make_node("ForInit", children)

    # Parse for-loop update
    # Does not consume the closing parenthesis
    def parse_for_update(self):
        children = []

        expression = self.parse_expression()
        children.append(expression)

        if self.check("ASSIGN"):
            if not self.is_assignable(expression):
                self.add_error("Expected assignable target before '='")
            token = self.advance()
            children.append(self.token_node(token))
            children.append(self.parse_expression())

        return self.make_node("ForUpdate", children)

    # ==========================================
    # Variable Declarations
    # ==========================================

    # Check whether the current tokens represent a variable declaration
    def _looks_like_variable_declaration(self):
        valid_types = {
            "INT",
            "FLOAT",
            "BOOLEAN_TYPE",
            "CHAR",
            "STRING_TYPE"
        }

        if self.current_token()[1] in valid_types:
            return True

        # Custom type: Student student
        if self.check("IDENTIFIER"):
            offset = 1
            while self.peek_token(offset)[1] == "LSQU" and self.peek_token(offset + 1)[1] == "RSQU":
                offset += 2
            return self.peek_token(offset)[1] == "IDENTIFIER"

        return False

    # Parse variable declaration
    def parse_var_decl(self):
        children = []

        data_type = self.parse_type()

        if data_type:
            children.append(data_type)

        name = self.expect(
            "IDENTIFIER",
            "Expected variable name"
        )

        if name:
            children.append(self.token_node(name))

        if self.check("ASSIGN"):
            token = self.advance()
            children.append(self.token_node(token))
            children.append(self.parse_expression())

        semicolon = self.expect(
            "SEMICOLON",
            "Expected ';' after variable declaration"
        )

        if semicolon:
            children.append(self.token_node(semicolon))

        return self.make_node("VarDecl", children)

    # ==========================================
    # Return Statement
    # ==========================================

    # Parse return statement
    def parse_return_stmt(self):
        children = []

        token = self.expect("RETURN", "Expected 'return'")
        if token:
            children.append(self.token_node(token))

        # Expression is optional
        if not self.check("SEMICOLON"):
            children.append(self.parse_expression())

        semicolon = self.expect(
            "SEMICOLON",
            "Expected ';' after return statement"
        )

        if semicolon:
            children.append(self.token_node(semicolon))

        return self.make_node("ReturnStmt", children)

    # ==========================================
    # Assignment and Expression Statements
    # ==========================================

    # Parse assignment or expression statement
    def _parse_assignment_or_expression(self):
        children = []

        expression = self.parse_expression()
        children.append(expression)

        if self.check("ASSIGN"):
            if not self.is_assignable(expression):
                self.add_error("Expected assignable target before '='")
            token = self.advance()
            children.append(self.token_node(token))

            children.append(self.parse_expression())

            semicolon = self.expect(
                "SEMICOLON",
                "Expected ';' after assignment"
            )

            if semicolon:
                children.append(self.token_node(semicolon))

            return self.make_node("AssignStmt", children)

        semicolon = self.expect(
            "SEMICOLON",
            "Expected ';' after expression"
        )

        if semicolon:
            children.append(self.token_node(semicolon))

        return self.make_node("ExprStmt", children)

    # ==========================================
    # Syntax Error Recovery
    # ==========================================

    # Skip tokens until a synchronization point is reached
    def synchronize(self, sync_tokens=None):
        if sync_tokens is None:
            sync_tokens = {
                "SEMICOLON",
                "RCUR",
                "IF",
                "WHILE",
                "FOR",
                "RETURN",
                "LCUR",
                "INT",
                "FLOAT",
                "BOOLEAN_TYPE",
                "CHAR",
                "STRING_TYPE"
            }

        while not self.check("EOF"):

            # Stop at the end of a block
            if self.check("RCUR"):
                return

            # Consume semicolon and continue after it
            if self.check("SEMICOLON"):
                self.advance()
                return

            # Stop before a possible new statement
            if self.current_token()[1] in sync_tokens:
                return

            self.advance()
