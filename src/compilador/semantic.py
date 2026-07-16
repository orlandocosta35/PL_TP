from __future__ import annotations

from dataclasses import dataclass

from . import ast_nodes as ast
from .errors import SemanticError


# Tipos base usados nas comparacoes semanticas
INTEGER = ast.ScalarType("integer")
BOOLEAN = ast.ScalarType("boolean")


# Entrada da tabela de simbolos: nome e tipo declarado
@dataclass(frozen=True)
class Symbol:
    name: str
    type_spec: ast.TypeSpec


# Percorre a AST para validar tipos e nomes
class SemanticAnalyzer:
    # Comeca com uma tabela de simbolos vazia
    def __init__(self) -> None:
        self.symbols: dict[str, Symbol] = {}

    # inicio da analise semantica
    def analyze(self, program: ast.Program) -> dict[str, Symbol]:
        self._visit_block(program.block)
        return self.symbols

    # Primeiro declara variaveis e depois valida o corpo
    def _visit_block(self, block: ast.Block) -> None:
        for declaration in block.declarations:
            self._declare_vars(declaration)
        self._visit_statement(block.compound)

    # Regista variaveis na tabela dos simbolos
    def _declare_vars(self, declaration: ast.VarDecl) -> None:
        self._validate_type(declaration.type_spec)
        for name in declaration.names:
            if name in self.symbols:
                raise SemanticError(f"Variavel {name!r} declarada mais do que uma vez")
            self.symbols[name] = Symbol(name, declaration.type_spec)

    # Valida tipos escritos na zona das variaveis
    def _validate_type(self, type_spec: ast.TypeSpec) -> None:
        if isinstance(type_spec, ast.ScalarType):
            if type_spec.name not in {"integer", "boolean"}:
                raise SemanticError(f"Tipo desconhecido: {type_spec.name}")
            return
        if isinstance(type_spec, ast.ArrayType):
            # Um array precisa de limites validos e tipo interno valido
            if type_spec.lower > type_spec.upper:
                raise SemanticError("Array com limite inferior maior que o superior")
            self._validate_type(type_spec.element_type)
            return
        raise SemanticError(f"Tipo invalido: {type_spec!r}")

    # Valida cada instrucao conforme o seu tipo de nó
    def _visit_statement(self, statement: ast.Statement) -> None:
        if isinstance(statement, ast.Compound):
            # Valida as instrucoes pela ordem em que aparecem.
            for child in statement.statements:
                self._visit_statement(child)
            return

        if isinstance(statement, ast.Assign):
            # O tipo do target tem de bater certo com o tipo do valor.
            target_type = self._infer_target(statement.target)
            value_type = self._infer_expr(statement.value)
            self._require_same_type(target_type, value_type, "atribuicao")
            return

        if isinstance(statement, ast.ProcedureCall):
            self._visit_procedure_call(statement)
            return

        if isinstance(statement, ast.If):
            # If so aceita bool
            self._require_type(self._infer_expr(statement.condition), BOOLEAN, "if")
            self._visit_statement(statement.then_branch)
            if statement.else_branch is not None:
                self._visit_statement(statement.else_branch)
            return

        if isinstance(statement, ast.While):
            # While tambem precisa de bool
            self._require_type(self._infer_expr(statement.condition), BOOLEAN, "while")
            self._visit_statement(statement.body)
            return

        if isinstance(statement, ast.For):
            # No for, variavel de controlo e limites sao ints
            variable_type = self._require_declared(statement.variable).type_spec
            self._require_type(variable_type, INTEGER, "variavel de controlo do for")
            self._require_type(self._infer_expr(statement.start), INTEGER, "inicio do for")
            self._require_type(self._infer_expr(statement.stop), INTEGER, "limite do for")
            self._visit_statement(statement.body)
            return

        if isinstance(statement, ast.NoOp):
            return

        raise SemanticError(f"Instrucao nao suportada: {statement!r}")

    # Valida as regras de readln e writeln.
    def _visit_procedure_call(self, call: ast.ProcedureCall) -> None:
        if call.name == "writeln":
            for arg in call.args:
                self._require_scalar(self._infer_expr(arg), "writeln")
            return

        if call.name == "readln":
            for arg in call.args:
                if not isinstance(arg, (ast.Variable, ast.ArrayAccess)):
                    raise SemanticError("readln so aceita variaveis como argumentos")
                self._require_scalar(self._infer_target(arg), "readln")
            return

        raise SemanticError(f"Procedimento desconhecido: {call.name}")

    # Descobre o tipo do lado esquerdo de uma atribuicao
    def _infer_target(self, target: ast.Variable | ast.ArrayAccess) -> ast.TypeSpec:
        if isinstance(target, ast.Variable):
            symbol = self._require_declared(target.name)
            if isinstance(symbol.type_spec, ast.ArrayType):
                raise SemanticError(f"Array {target.name!r} precisa de indice")
            return symbol.type_spec

        if isinstance(target, ast.ArrayAccess):
            return self._infer_array_access(target)

        raise SemanticError(f"Alvo de atribuicao invalido: {target!r}")

    # Descobre o tipo produzido por uma expressao
    def _infer_expr(self, expression: ast.Expression) -> ast.TypeSpec:
        if isinstance(expression, ast.Literal):
            return ast.ScalarType(expression.type_name)

        if isinstance(expression, ast.Variable):
            symbol = self._require_declared(expression.name)
            if isinstance(symbol.type_spec, ast.ArrayType):
                raise SemanticError(f"Array {expression.name!r} precisa de indice")
            return symbol.type_spec

        if isinstance(expression, ast.ArrayAccess):
            return self._infer_array_access(expression)

        if isinstance(expression, ast.UnaryOp):
            # - exige inteiro e not exige bool
            operand_type = self._infer_expr(expression.operand)
            if expression.op == "minus":
                self._require_type(operand_type, INTEGER, "operador unario")
                return INTEGER
            if expression.op == "not":
                self._require_type(operand_type, BOOLEAN, "operador not")
                return BOOLEAN
            raise SemanticError(f"Operador unario desconhecido: {expression.op}")

        if isinstance(expression, ast.BinaryOp):
            return self._infer_binary(expression)

        raise SemanticError(f"Expressao nao suportada: {expression!r}")

    # Valida acesso a um array e devolve o tipo do elemento
    def _infer_array_access(self, access: ast.ArrayAccess) -> ast.TypeSpec:
        symbol = self._require_declared(access.name)
        if not isinstance(symbol.type_spec, ast.ArrayType):
            raise SemanticError(f"Variavel {access.name!r} nao e um array")
        self._require_type(self._infer_expr(access.index), INTEGER, "indice de array")
        return symbol.type_spec.element_type

    # Valida operadores binarios e calcula o tipo resultante
    def _infer_binary(self, expression: ast.BinaryOp) -> ast.TypeSpec:
        left_type = self._infer_expr(expression.left)
        right_type = self._infer_expr(expression.right)
        op = expression.op

        if op in {"plus", "minus", "times", "div", "mod"}:
            # int com int obrigatoriamente int como resultado
            self._require_type(left_type, INTEGER, f"operador {op}")
            self._require_type(right_type, INTEGER, f"operador {op}")
            return INTEGER

        if op in {"and", "or"}:
            # mesmo de cima mas para booleanos
            self._require_type(left_type, BOOLEAN, f"operador {op}")
            self._require_type(right_type, BOOLEAN, f"operador {op}")
            return BOOLEAN

        if op in {"eq", "ne"}:
            # Igualdade compara valores escalares DO MESMO TIPO
            self._require_same_type(left_type, right_type, f"operador {op}")
            self._require_scalar(left_type, f"operador {op}")
            return BOOLEAN

        if op in {"lt", "le", "gt", "ge"}:
            # Comparacoes de ordem so estao definidas para ints
            self._require_type(left_type, INTEGER, f"operador {op}")
            self._require_type(right_type, INTEGER, f"operador {op}")
            return BOOLEAN

        raise SemanticError(f"Operador binario desconhecido: {op}")

    # Garante que uma variavel existe na tabela de simbolos
    def _require_declared(self, name: str) -> Symbol:
        try:
            return self.symbols[name]
        except KeyError as exc:
            raise SemanticError(f"Variavel {name!r} nao declarada") from exc

    # Exige um tipo especifico e se falhar lanca erro semantico
    def _require_type(
        self, actual: ast.TypeSpec, expected: ast.TypeSpec, context: str
    ) -> None:
        if actual != expected:
            raise SemanticError(
                f"Tipo invalido em {context}: esperado {format_type(expected)}, "
                f"obtido {format_type(actual)}"
            )

    # Exige que dois tipos sejam iguais 
    def _require_same_type(
        self, left: ast.TypeSpec, right: ast.TypeSpec, context: str
    ) -> None:
        if left != right:
            raise SemanticError(
                f"Tipos incompativeis em {context}: "
                f"{format_type(left)} vs {format_type(right)}"
            )

    # Impede usar um array inteiro onde era esperado um valor simples
    def _require_scalar(self, type_spec: ast.TypeSpec, context: str) -> None:
        if not isinstance(type_spec, ast.ScalarType):
            raise SemanticError(f"{context} espera valor escalar, recebeu array")


def format_type(type_spec: ast.TypeSpec) -> str:
    if isinstance(type_spec, ast.ScalarType):
        return type_spec.name
    if isinstance(type_spec, ast.ArrayType):
        return (
            f"array[{type_spec.lower}..{type_spec.upper}] of "
            f"{format_type(type_spec.element_type)}"
        )
    return repr(type_spec)
