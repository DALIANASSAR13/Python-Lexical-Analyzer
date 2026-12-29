"""End-to-end tests using actual source text, lexer, parser, and tree."""
import unittest
from pathlib import Path
from main import analyze

ROOT = Path(__file__).resolve().parents[1]

class IntegrationTests(unittest.TestCase):
    def parse(self, body):
        _, lexical, _, syntax, tree = analyze('class Demo { void run() { ' + body + ' } }')
        self.assertFalse(lexical, lexical)
        return syntax, tree

    def test_full_valid_file(self):
        _, lex, _, syn, tree = analyze((ROOT/'examples/valid.java').read_text())
        self.assertEqual((lex, syn), ([], []))
        self.assertEqual(len(tree.children), 2)
        names = {n.name for n in tree.walk()}
        self.assertTrue({'ForStmt','IfStmt','WhileStmt','Index','Call','ParamList','MemberAccess'} <= names)

    def test_precedence_and_positions(self):
        errors, tree = self.parse('int x = 2+3*4;')
        self.assertFalse(errors)
        add = next(n for n in tree.walk() if n.name == 'AdditiveExpr' and len(n.children)==3)
        self.assertEqual(add.children[1].token[0], '+')
        self.assertEqual(add.children[2].children[1].token[0], '*')
        self.assertEqual(add.children[1].token[2], 1)

    def test_left_associativity(self):
        errors, tree = self.parse('int x = 10-3-2;')
        self.assertFalse(errors)
        add = next(n for n in tree.walk() if n.name == 'AdditiveExpr' and len(n.children)==5)
        self.assertEqual([add.children[i].token[0] for i in [1,3]], ['-','-'])

    def test_dangling_else(self):
        errors, tree = self.parse('if(true) if(false) return; else return;')
        self.assertFalse(errors)
        outer, inner = [n for n in tree.walk() if n.name == 'IfStmt']
        self.assertFalse(any(n.token and n.token[1]=='ELSE' for n in outer.children))
        self.assertTrue(any(n.token and n.token[1]=='ELSE' for n in inner.children))

    def test_arrays_and_calls(self):
        errors, tree = self.parse('Student[] a; int[] b; b[0]=a[1].get(2,3);')
        self.assertFalse(errors)
        self.assertEqual(sum(n.name=='Index' for n in tree.walk()), 2)

    def test_no_space_subtraction(self):
        errors, _ = self.parse('int a=1; int b=2; a=a-b;')
        self.assertFalse(errors)

    def test_multiple_syntax_errors_and_recovery(self):
        _, lex, _, syn, tree = analyze((ROOT/'examples/syntax_errors.java').read_text())
        self.assertFalse(lex)
        self.assertEqual(len(syn), 4)
        self.assertTrue(all('line ' in e and 'column ' in e and 'Found' in e for e in syn))
        self.assertTrue(any(n.token and n.token[0]=='later' for n in tree.walk()))

    def test_lexical_errors_do_not_crash(self):
        _, lex, _, syn, tree = analyze((ROOT/'examples/lexical_errors.java').read_text())
        self.assertEqual(len(lex), 4)
        self.assertTrue(syn)
        self.assertEqual(tree.name, 'Program')

    def test_trailing_comma(self):
        _, _, _, syntax, _ = analyze('class Demo { void run(int x,) {} }')
        self.assertTrue(syntax)
        errors, _ = self.parse('f(1,);')
        self.assertTrue(errors)

    def test_invalid_assignments(self):
        for stmt in ['1=3;', 'a+b=3;', 'f()=3;', 'for(1=2; true; 3=4) return;']:
            with self.subTest(stmt=stmt):
                errors, _ = self.parse(stmt)
                self.assertTrue(any('assignable' in e for e in errors), errors)

    def test_invalid_expression_and_recovery(self):
        errors, tree = self.parse('int x = 1 + ; int y = 2;')
        self.assertTrue(errors)
        self.assertTrue(any(n.token and n.token[0]=='y' for n in tree.walk()))

    def test_missing_brace(self):
        _, _, _, syntax, _ = analyze('class Demo { void run() { return; }')
        self.assertTrue(syntax)

    def test_panic_mode(self):
        errors, tree = self.parse('else , , ; int recovered = 1;')
        self.assertTrue(errors)
        self.assertTrue(any(n.token and n.token[0]=='recovered' for n in tree.walk()))

if __name__ == '__main__':
    unittest.main()
