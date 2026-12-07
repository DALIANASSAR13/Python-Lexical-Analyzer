
import sys
import types
import unittest


# Temporary mock for Member 2 files
parse_tree_mock = types.ModuleType("Parser.parse_tree")


class Node:
    def __init__(self, name, children=None):
        self.name = name
        self.children = children or []

    def __repr__(self):
        return f"Node({self.name!r}, {self.children!r})"


parse_tree_mock.Node = Node
sys.modules["Parser.parse_tree"] = parse_tree_mock


expressions_mock = types.ModuleType("Parser.expressions")


class ExpressionParserMixin:
    def parse_expression(self):
        token = self.current_token()

        if token and token[1] in {
            "IDENTIFIER", "NUMBER", "STRING", "BOOLEAN"
        }:
            return self.token_node(self.advance())

        self.add_error("Expected expression")
        return self.make_node("Expression", [])


expressions_mock.ExpressionParserMixin = ExpressionParserMixin
sys.modules["Parser.expressions"] = expressions_mock


from Parser.parser import Parser


def make_tokens(items):
    """Convert (lexeme, token_type) pairs into lexer token tuples."""
    return [
        (lexeme, token_type, 1, column)
        for column, (lexeme, token_type) in enumerate(items, start=1)
    ]


class ParserTests(unittest.TestCase):

    def parse_source(self, items):
        parser = Parser(make_tokens(items))
        tree = parser.parse()
        return parser, tree

    def test_empty_class(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_field_declaration(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("int", "INT"),
            ("x", "IDENTIFIER"),
            (";", "SEMICOLON"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_method_declaration(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("public", "PUBLIC"),
            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),
            ("}", "RCUR"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_variable_declaration(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),
            ("int", "INT"),
            ("x", "IDENTIFIER"),
            (";", "SEMICOLON"),
            ("}", "RCUR"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_if_statement(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),
            ("if", "IF"),
            ("(", "LPAR"),
            ("true", "BOOLEAN"),
            (")", "RPAR"),
            ("return", "RETURN"),
            (";", "SEMICOLON"),
            ("}", "RCUR"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_while_statement(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),
            ("while", "WHILE"),
            ("(", "LPAR"),
            ("true", "BOOLEAN"),
            (")", "RPAR"),
            ("return", "RETURN"),
            (";", "SEMICOLON"),
            ("}", "RCUR"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_for_statement(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),
            ("for", "FOR"),
            ("(", "LPAR"),
            ("int", "INT"),
            ("i", "IDENTIFIER"),
            ("=", "ASSIGN"),
            ("0", "NUMBER"),
            (";", "SEMICOLON"),
            ("true", "BOOLEAN"),
            (";", "SEMICOLON"),
            ("i", "IDENTIFIER"),
            ("=", "ASSIGN"),
            ("1", "NUMBER"),
            (")", "RPAR"),
            ("return", "RETURN"),
            (";", "SEMICOLON"),
            ("}", "RCUR"),
            ("}", "RCUR"),
        ])
        self.assertEqual(parser.errors, [])

    def test_missing_semicolon(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("A", "IDENTIFIER"),
            ("{", "LCUR"),
            ("int", "INT"),
            ("x", "IDENTIFIER"),
            ("}", "RCUR"),
        ])
        self.assertNotEqual(parser.errors, [])

    def test_empty_program(self):
        parser, tree = self.parse_source([])
        self.assertNotEqual(parser.errors, [])
    
    def test_method_with_parameters(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("Calculator", "IDENTIFIER"),
            ("{", "LCUR"),

            ("public", "PUBLIC"),
            ("float", "FLOAT"),
            ("calculate", "IDENTIFIER"),
            ("(", "LPAR"),

            ("int", "INT"),
            ("x", "IDENTIFIER"),
            (",", "COMMA"),

            ("float", "FLOAT"),
            ("y", "IDENTIFIER"),

            (")", "RPAR"),
            ("{", "LCUR"),

            ("return", "RETURN"),
            ("x", "IDENTIFIER"),
            (";", "SEMICOLON"),

            ("}", "RCUR"),
            ("}", "RCUR"),
        ])

        self.assertEqual(parser.errors, [])

    def test_field_initialization(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("Student", "IDENTIFIER"),
            ("{", "LCUR"),

            ("int", "INT"),
            ("age", "IDENTIFIER"),
            ("=", "ASSIGN"),
            ("20", "NUMBER"),
            (";", "SEMICOLON"),

            ("}", "RCUR"),
        ])

        self.assertEqual(parser.errors, [])
    
    def test_assignment_statement(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("Student", "IDENTIFIER"),
            ("{", "LCUR"),

            ("void", "VOID"),
            ("update", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),

            ("age", "IDENTIFIER"),
            ("=", "ASSIGN"),
            ("20", "NUMBER"),
            (";", "SEMICOLON"),

            ("}", "RCUR"),
            ("}", "RCUR"),
        ])

        self.assertEqual(parser.errors, [])
    
    def test_return_with_expression(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("Calculator", "IDENTIFIER"),
            ("{", "LCUR"),

            ("int", "INT"),
            ("getAge", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),

            ("return", "RETURN"),
            ("20", "NUMBER"),
            (";", "SEMICOLON"),

            ("}", "RCUR"),
            ("}", "RCUR"),
        ])

        self.assertEqual(parser.errors, [])
    
    def test_nested_blocks(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("Demo", "IDENTIFIER"),
            ("{", "LCUR"),

            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),

            ("{", "LCUR"),
            ("int", "INT"),
            ("x", "IDENTIFIER"),
            (";", "SEMICOLON"),
            ("}", "RCUR"),

            ("}", "RCUR"),
            ("}", "RCUR"),
        ])

        self.assertEqual(parser.errors, [])
    
    def test_nested_if_else(self):
        parser, tree = self.parse_source([
            ("class", "CLASS"),
            ("Demo", "IDENTIFIER"),
            ("{", "LCUR"),

            ("void", "VOID"),
            ("run", "IDENTIFIER"),
            ("(", "LPAR"),
            (")", "RPAR"),
            ("{", "LCUR"),

            ("if", "IF"),
            ("(", "LPAR"),
            ("true", "BOOLEAN"),
            (")", "RPAR"),

            ("if", "IF"),
            ("(", "LPAR"),
            ("false", "BOOLEAN"),
            (")", "RPAR"),

            ("return", "RETURN"),
            (";", "SEMICOLON"),

            ("else", "ELSE"),
            ("return", "RETURN"),
            (";", "SEMICOLON"),

            ("}", "RCUR"),
            ("}", "RCUR"),
        ])

        self.assertEqual(parser.errors, [])



    




if __name__ == "__main__":
    unittest.main(verbosity=2)
