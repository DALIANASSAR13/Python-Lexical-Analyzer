"""
Tests for Phase 3 Person 1: Symbol Table & Scope Management.

Run from the repository root:
    python -m unittest Semantic.test_symbol_table -v

Source code goes through the real Phase 1 lexer and Phase 2 parser.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Lexer.LEXERR import tokenize                    # noqa: E402
from Parser.parser import Parser                     # noqa: E402
from Semantic.scope_analyzer import ScopeAnalyzer    # noqa: E402
from Semantic.symbol_table import SymbolTable        # noqa: E402


def analyze(source):
    tokens, lex_errors, _ = tokenize(source)
    parser = Parser(tokens)
    tree = parser.parse()
    assert parser.errors == [], parser.errors
    analyzer = ScopeAnalyzer(tree)
    table = analyzer.analyze()
    return table, analyzer


def messages(table):
    return [str(e) for e in table.errors]


def has_error(table, text, line=None):
    for e in table.errors:
        if text in e.message and (line is None or e.line == line):
            return True
    return False


VALID = """class Student {
    int total = 0;
    public static void main() {
        int age = 20;
        float grade = 85.5;
        String name = "Ali";
        if (grade >= 50) {
            grade = grade + 5;
        }
    }
}
"""


class SymbolTableApiTests(unittest.TestCase):
    def test_declare_and_lookup_walks_outwards(self):
        t = SymbolTable()
        t.enter_scope("A", "class")
        t.declare("x", "field", "int", 1, 1)
        t.enter_scope("run()", "method")
        t.enter_scope(None, "block")
        self.assertEqual(t.lookup("x").kind, "field")
        self.assertIsNone(t.lookup_local("x"))
        self.assertIsNone(t.lookup("y"))

    def test_exit_global_scope_raises(self):
        with self.assertRaises(RuntimeError):
            SymbolTable().exit_scope()

    def test_redeclaration_same_scope(self):
        t = SymbolTable()
        self.assertIsNotNone(t.declare("x", "variable", "int", 1, 1))
        self.assertIsNone(t.declare("x", "variable", "float", 2, 5))
        self.assertEqual(len(t.errors), 1)
        self.assertEqual((t.errors[0].line, t.errors[0].column), (2, 5))

    def test_overloads_allowed_same_signature_rejected(self):
        t = SymbolTable()
        t.enter_scope("A", "class")
        self.assertIsNotNone(t.declare_method("f", "void", ["int"]))
        self.assertIsNotNone(t.declare_method("f", "void", ["float"]))
        self.assertIsNone(t.declare_method("f", "int", ["int"]))
        self.assertEqual(len(t.lookup_method("f")), 2)


class ValidProgramTests(unittest.TestCase):
    def test_valid_program_has_no_errors(self):
        table, _ = analyze(VALID)
        self.assertEqual(messages(table), [])

    def test_scopes_and_symbols(self):
        table, _ = analyze(VALID)
        names = [s.name for s in table.all_scopes()]
        self.assertEqual(names, ["global", "Student", "Student.main()",
                                 "Student.main().block1"])
        main_scope = table.all_scopes()[2]
        self.assertEqual(
            {s.name: (s.kind, s.data_type) for s in main_scope.all_symbols()},
            {"age": ("variable", "int"), "grade": ("variable", "float"),
             "name": ("variable", "String")},
        )
        age = main_scope.symbols["age"]
        self.assertEqual((age.line, age.column), (4, 13))

    def test_output_lists_every_scope(self):
        table, _ = analyze(VALID)
        out = table.format_table()
        for text in ("Scope: global", "Scope: Student", "Student.main()",
                     "age", "grade", "name", "total"):
            self.assertIn(text, out)

    def test_forward_reference_to_method_and_field(self):
        table, _ = analyze("""class A {
            void run() { helper(); count = 1; }
            void helper() { }
            int count;
            public static void main() { }
        }""")
        self.assertEqual(messages(table), [])

    def test_member_access_not_flagged(self):
        table, _ = analyze("""class A {
            public static void main() {
                System.out.println("hi");
            }
        }""")
        self.assertEqual(messages(table), [])

    def test_parameters_visible_in_body(self):
        table, _ = analyze("""class A {
            int add(int a, int b) { int s = a + b; return s; }
            public static void main() { }
        }""")
        self.assertEqual(messages(table), [])

    def test_custom_class_type(self):
        table, _ = analyze("""class B { }
        class A {
            public static void main() { B b; }
        }""")
        self.assertEqual(messages(table), [])

    def test_for_loop_variable_scoped_to_loop(self):
        table, _ = analyze("""class A {
            public static void main() {
                for (int i = 0; i < 3; i = i + 1) { int k = i; }
            }
        }""")
        self.assertEqual(messages(table), [])


class ErrorTests(unittest.TestCase):
    def test_undeclared_variable(self):
        table, _ = analyze("""class A {
            public static void main() {
                x = 5;
            }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'x'", 3))

    def test_use_before_declaration(self):
        table, _ = analyze("""class A {
            public static void main() {
                y = 1;
                int y = 2;
            }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'y'", 3))
        self.assertEqual(len(table.errors), 1)

    def test_undeclared_in_initializer_and_condition(self):
        table, _ = analyze("""class A {
            public static void main() {
                int a = b;
                while (flag) { }
            }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'b'", 3))
        self.assertTrue(has_error(table, "Undeclared variable 'flag'", 4))

    def test_redeclaration_same_scope(self):
        table, _ = analyze("""class A {
            public static void main() {
                int x = 1;
                int x = 2;
            }
        }""")
        self.assertTrue(has_error(table, "already declared", 4))

    def test_local_redeclares_parameter(self):
        table, _ = analyze("""class A {
            void f(int p) { int p = 1; }
            public static void main() { }
        }""")
        self.assertTrue(has_error(table, "already declared", 2))

    def test_duplicate_field_and_class(self):
        table, _ = analyze("""class A { int f; int f; public static void main() { } }
        class A { }""")
        self.assertEqual(sum("already declared" in m for m in messages(table)), 2)

    def test_variable_out_of_scope_after_block(self):
        table, _ = analyze("""class A {
            public static void main() {
                if (true) { int inner = 1; }
                inner = 2;
            }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'inner'", 4))

    def test_for_variable_not_visible_after_loop(self):
        table, _ = analyze("""class A {
            public static void main() {
                for (int i = 0; i < 3; i = i + 1) { }
                i = 5;
            }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'i'", 4))

    def test_undeclared_method(self):
        table, _ = analyze("""class A {
            public static void main() { missing(); }
        }""")
        self.assertTrue(has_error(table, "Undeclared method 'missing'", 2))

    def test_undeclared_type(self):
        table, _ = analyze("""class A {
            public static void main() { Ghost g; }
        }""")
        self.assertTrue(has_error(table, "Undeclared type 'Ghost'", 2))


class ShadowingTests(unittest.TestCase):
    def test_local_shadows_field_is_allowed_with_warning(self):
        table, _ = analyze("""class A {
            int x;
            public static void main() { int x = 1; }
        }""")
        self.assertEqual(messages(table), [])
        self.assertEqual(len(table.warnings), 1)
        self.assertIn("shadows field 'x'", table.warnings[0].message)

    def test_inner_block_shadows_outer_variable(self):
        table, _ = analyze("""class A {
            public static void main() {
                int x = 1;
                { int x = 2; x = 3; }
                x = 4;
            }
        }""")
        self.assertEqual(messages(table), [])
        self.assertEqual(len(table.warnings), 1)

    def test_inner_declaration_does_not_leak(self):
        table, _ = analyze("""class A {
            public static void main() {
                { int x = 2; }
                { int x = 3; }
            }
        }""")
        self.assertEqual(messages(table), [])
        self.assertEqual(table.warnings, [])


class MainMethodTests(unittest.TestCase):
    def test_missing_main(self):
        table, _ = analyze("class A { void run() { } }")
        self.assertTrue(has_error(table, "Missing entry point"))

    def test_main_missing_static(self):
        table, _ = analyze("class A { public void main() { } }")
        self.assertTrue(has_error(table, "missing static"))

    def test_main_wrong_return_type(self):
        table, _ = analyze("class A { public static int main() { return 1; } }")
        self.assertTrue(has_error(table, "void return type"))

    def test_main_in_second_class_is_fine(self):
        table, _ = analyze("""class A { }
        class B { public static void main() { } }""")
        self.assertEqual(messages(table), [])


class TreeIntegrationTests(unittest.TestCase):
    def test_leaves_carry_position(self):
        tokens, _, _ = tokenize(VALID)
        tree = Parser(tokens).parse()
        leaf = tree.children[0].children[1]
        self.assertEqual((leaf.name, leaf.token[2], leaf.token[3]),
                         ("IDENTIFIER: Student", 1, 7))

    def test_node_scopes_available_for_annotation(self):
        table, analyzer = analyze(VALID)
        cls = analyzer.tree.children[0]
        self.assertEqual(analyzer.scope_of(cls).name, "Student")


class RealTreeFeatureTests(unittest.TestCase):
    def test_array_types_and_member_calls(self):
        table, _ = analyze("""class A {
            int[] marks;
            public static void main() {
                int i = 0;
                marks[i] = 1;
                System.out.println("x", marks[0]);
            }
        }""")
        self.assertEqual(messages(table), [])
        self.assertEqual(table.global_scope.children[0].symbols["marks"]
                         .data_type, "int[]")

    def test_undeclared_inside_call_args_and_index(self):
        table, _ = analyze("""class A {
            int[] m;
            public static void main() {
                System.out.println(nope);
                m[idx] = 1;
            }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'nope'", 4))
        self.assertTrue(has_error(table, "Undeclared variable 'idx'", 5))

    def test_lowercase_undeclared_qualifier_is_error(self):
        table, _ = analyze("""class A {
            public static void main() { obj.run(); }
        }""")
        self.assertTrue(has_error(table, "Undeclared variable 'obj'", 2))

    def test_custom_class_array_type(self):
        table, _ = analyze("""class S { }
        class A { S[] list; public static void main() { } }""")
        self.assertEqual(messages(table), [])

    def test_undeclared_array_element_type(self):
        table, _ = analyze("""class A { Ghost[] g; public static void main() { } }""")
        self.assertTrue(has_error(table, "Undeclared type 'Ghost'", 1))


class SharedIntegrationTests(unittest.TestCase):
    def run_pipeline(self, source):
        from Semantic.semantic_analyzer import SemanticAnalyzer
        tokens, _, _ = tokenize(source)
        tree = Parser(tokens).parse()
        return SemanticAnalyzer(tree).run()

    def test_valid_program_result(self):
        result = self.run_pipeline(VALID)
        self.assertEqual(result.errors, [])
        self.assertIn("Scope: Student", result.symbol_table_text())

    def test_annotated_tree_shows_scopes_and_symbols(self):
        result = self.run_pipeline(VALID)
        text = result.annotated_tree_text()
        self.assertIn("[scope: Student]", text)
        self.assertIn("[scope: Student.main()]", text)
        self.assertIn("<variable : float, Student.main(), 5:15>", text)
        # use of 'grade' inside the if-block resolves to the declaration
        self.assertIn("IDENTIFIER: grade  <variable : float", text)

    def test_errors_are_merged_and_sorted(self):
        result = self.run_pipeline("""class A {
            public static void main() { b = 1; a = 2; }
        }""")
        self.assertEqual([e.column for e in result.errors], sorted(
            e.column for e in result.errors))
        self.assertEqual(len(result.errors), 2)

    def test_symbol_of_declaration_and_use(self):
        table, analyzer = analyze("""class A {
            public static void main() { int v = 1; v = 2; }
        }""")
        # class name, method name, declaration of v, and the use of v
        self.assertEqual(len(analyzer.node_symbols), 4)


if __name__ == "__main__":
    unittest.main()
