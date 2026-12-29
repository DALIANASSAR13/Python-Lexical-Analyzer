"""Hand-written recursive descent; one production per precedence level."""

class ExpressionParserMixin:
    def parse_expression(self):
        return self.make_node('Expression', [self.parse_or()])

    def _binary(self, name, operand, operators):
        children = [operand()]
        while self.current_token()[0] in operators and self.current_token()[1] in {'LOGOP', 'MATHOP'}:
            children.extend([self.token_node(self.advance()), operand()])
        return self.make_node(name, children)

    def parse_or(self):
        return self._binary('OrExpr', self.parse_and, {'||'})

    def parse_and(self):
        return self._binary('AndExpr', self.parse_equality, {'&&'})

    def parse_equality(self):
        return self._binary('EqualityExpr', self.parse_relational, {'==', '!='})

    def parse_relational(self):
        return self._binary('RelationalExpr', self.parse_additive, {'<', '>', '<=', '>='})

    def parse_additive(self):
        return self._binary('AdditiveExpr', self.parse_multiplicative, {'+', '-'})

    def parse_multiplicative(self):
        return self._binary('MultiplicativeExpr', self.parse_unary, {'*', '/', '%'})

    def parse_unary(self):
        if self.current_token()[0] in {'!', '+', '-'} and self.current_token()[1] in {'LOGOP', 'MATHOP'}:
            return self.make_node('UnaryExpr', [self.token_node(self.advance()), self.parse_unary()])
        return self.make_node('UnaryExpr', [self.parse_postfix()])

    def parse_postfix(self):
        children = [self.parse_primary()]
        while True:
            if self.check('LSQU'):
                suffix = [self.token_node(self.advance()), self.parse_expression()]
                closing = self.expect('RSQU', "Expected ']' after array index")
                if closing: suffix.append(self.token_node(closing))
                children.append(self.make_node('Index', suffix))
            elif self.check('DOT'):
                suffix = [self.token_node(self.advance())]
                name = self.parse_method_name()
                if name: suffix.append(name)
                children.append(self.make_node('MemberAccess', suffix))
            elif self.check('LPAR'):
                suffix = [self.token_node(self.advance()), self.parse_arg_list()]
                closing = self.expect('RPAR', "Expected ')' after arguments")
                if closing: suffix.append(self.token_node(closing))
                children.append(self.make_node('Call', suffix))
            else:
                break
        return self.make_node('PostfixExpr', children)

    def parse_arg_list(self):
        children = []
        if not self.check('RPAR'):
            children.append(self.parse_expression())
            while self.check('COMMA'):
                children.extend([self.token_node(self.advance()), self.parse_expression()])
        return self.make_node('ArgList', children)

    def parse_primary(self):
        if self.current_token()[1] in {'NUMBER', 'STRING', 'BOOLEAN', 'IDENTIFIER', 'MAIN'}:
            return self.make_node('Primary', [self.token_node(self.advance())])
        if self.check('LPAR'):
            children = [self.token_node(self.advance()), self.parse_expression()]
            closing = self.expect('RPAR', "Expected ')' after expression")
            if closing: children.append(self.token_node(closing))
            return self.make_node('Primary', children)
        self.add_error('Expected expression (literal, identifier or parenthesized expression)')
        # Leave delimiters and statement starts for the caller/recovery.
        return self.make_node('InvalidExpression')

    def is_assignable(self, expression):
        """Unwrap single-child precedence rules; permit names, members and indexes."""
        node = expression
        while node.name != 'PostfixExpr' and len(node.children) == 1:
            node = node.children[0]
        if node.name != 'PostfixExpr' or not node.children:
            return False
        if len(node.children) > 1:
            return node.children[-1].name in {'Index', 'MemberAccess'}
        primary = node.children[0]
        return len(primary.children) == 1 and primary.children[0].token is not None and primary.children[0].token[1] == 'IDENTIFIER'
