from pathlib import Path
import unittest

from compilador import ast_nodes as ast
from compilador.compiler import compile_source
from compilador.errors import SemanticError
from compilador.lexer import tokenize
from compilador.parser import parse


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CompilerTests(unittest.TestCase):
    def assert_semantic_error(self, source):
        with self.assertRaises(SemanticError):
            compile_source(source)

    def test_lexer_recognizes_assignment_and_integer(self):
        tokens = tokenize("x := 42;")
        self.assertEqual([token.type for token in tokens], ["ID", "ASSIGN", "NUMBER", "SEMI"])
        self.assertEqual(tokens[2].value, 42)

    def test_lexer_recognizes_reserved_words_and_array_range(self):
        tokens = tokenize("array[1..5] of integer")
        self.assertEqual(
            [token.type for token in tokens],
            [
                "ARRAY",
                "LBRACKET",
                "NUMBER",
                "RANGE",
                "NUMBER",
                "RBRACKET",
                "OF",
                "INTEGER_TYPE",
            ],
        )

    def test_compiles_hello_world(self):
        generated = compile_source(
            """
            program HelloWorld;
            begin
              writeln('Ola, Mundo!');
            end.
            """
        )
        self.assertIn('pushs "Ola, Mundo!"', generated)
        self.assertIn("writes", generated)
        self.assertIn("writeln", generated)

    def test_example_programs_compile(self):
        examples_dir = PROJECT_ROOT / "examples"
        for path in sorted(examples_dir.glob("*.pas")):
            with self.subTest(example=path.name):
                generated = compile_source(path.read_text(encoding="utf-8"))
                self.assertIn("start", generated)
                self.assertIn("stop", generated)

    def test_parser_keeps_multiplication_precedence_over_addition(self):
        program = parse(
            """
            program Precedence;
            var
              x: integer;
            begin
              x := 2 + 3 * 4;
            end.
            """
        )

        assignment = program.block.compound.statements[0]
        self.assertIsInstance(assignment, ast.Assign)
        expression = assignment.value
        self.assertIsInstance(expression, ast.BinaryOp)
        self.assertEqual(expression.op, "plus")
        self.assertIsInstance(expression.right, ast.BinaryOp)
        self.assertEqual(expression.right.op, "times")

    def test_compiles_for_loop(self):
        generated = compile_source(
            """
            program Fatorial;
            var
              n, i, fat: integer;
            begin
              n := 5;
              fat := 1;
              for i := 1 to n do
                fat := fat * i;
              writeln(fat);
            end.
            """
        )
        self.assertIn("for", generated)
        self.assertIn("mul", generated)

    def test_compiles_if_else_with_conditional_jumps(self):
        generated = compile_source(
            """
            program Branch;
            var
              x: integer;
              ok: boolean;
            begin
              x := 1;
              ok := x > 0;
              if ok then
                writeln(x)
              else
                writeln(0);
            end.
            """
        )
        self.assertIn("sup", generated)
        self.assertIn("jz else", generated)
        self.assertIn("jump endif", generated)

    def test_compiles_while_loop(self):
        generated = compile_source(
            """
            program Loop;
            var
              i: integer;
            begin
              i := 0;
              while i < 3 do
                i := i + 1;
              writeln(i);
            end.
            """
        )
        self.assertIn("while", generated)
        self.assertIn("inf", generated)
        self.assertIn("jump while", generated)

    def test_compiles_array_store_and_load_with_offset(self):
        generated = compile_source(
            """
            program ArrayDemo;
            var
              nums: array[1..3] of integer;
              i: integer;
            begin
              i := 1;
              nums[i] := 7;
              writeln(nums[i]);
            end.
            """
        )
        self.assertIn("allocn", generated)
        self.assertIn("storen", generated)
        self.assertIn("loadn", generated)
        self.assertIn("pushi 1\nsub", generated)

    def test_semantic_error_for_undeclared_variable(self):
        self.assert_semantic_error(
            """
            program Bad;
            begin
              x := 1;
            end.
            """
        )

    def test_semantic_error_for_type_mismatch_assignment(self):
        self.assert_semantic_error(
            """
            program Bad;
            var
              x: integer;
            begin
              x := true;
            end.
            """
        )

    def test_semantic_error_for_integer_if_condition(self):
        self.assert_semantic_error(
            """
            program Bad;
            var
              x: integer;
            begin
              if x then
                writeln(x);
            end.
            """
        )

    def test_semantic_error_for_non_integer_array_index(self):
        self.assert_semantic_error(
            """
            program Bad;
            var
              nums: array[1..3] of integer;
            begin
              nums[true] := 1;
            end.
            """
        )

    def test_semantic_error_for_array_without_index(self):
        self.assert_semantic_error(
            """
            program Bad;
            var
              nums: array[1..3] of integer;
            begin
              nums := 1;
            end.
            """
        )

    def test_semantic_error_for_readln_literal(self):
        self.assert_semantic_error(
            """
            program Bad;
            begin
              readln(5);
            end.
            """
        )

    def test_error_examples_raise_semantic_errors(self):
        errors_dir = PROJECT_ROOT / "examples" / "errors"
        for path in sorted(errors_dir.glob("*.pas")):
            with self.subTest(example=path.name):
                self.assert_semantic_error(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
