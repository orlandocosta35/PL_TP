from __future__ import annotations

from dataclasses import dataclass
from typing import Any


# Classe base para qualquer no da AST.
class Node:
    pass


# Classe base para tipos Pascal.
class TypeSpec(Node):
    pass


@dataclass(frozen=True)
class ScalarType(TypeSpec):
    # Guarda tipos simples, como integer e boolean.
    name: str


@dataclass(frozen=True)
class ArrayType(TypeSpec):
    # Guarda os limites do array e o tipo dos seus elementos.
    lower: int
    upper: int
    element_type: TypeSpec

    @property
    def size(self) -> int:
        # Tamanho real do array, incluindo os dois limites.
        return self.upper - self.lower + 1


@dataclass
class Program(Node):
    # Raiz da AST: nome do programa e bloco principal.
    name: str
    block: Block


@dataclass
class Block(Node):
    # Junta declaracoes e instrucoes begin/end.
    declarations: list[VarDecl]
    compound: Compound


@dataclass
class VarDecl(Node):
    # Uma declaracao pode ter varios nomes com o mesmo tipo.
    names: list[str]
    type_spec: TypeSpec


# Classe base para instrucoes executaveis.
class Statement(Node):
    pass


@dataclass
class Compound(Statement):
    # Representa begin ... end com uma lista de instrucoes.
    statements: list[Statement]


@dataclass
class Assign(Statement):
    # Representa atribuicoes: alvo := valor.
    target: Variable | ArrayAccess
    value: Expression


@dataclass
class ProcedureCall(Statement):
    # Representa readln(...) e writeln(...).
    name: str
    args: list[Expression]


@dataclass
class If(Statement):
    # Guarda condicao, ramo then e ramo else opcional.
    condition: Expression
    then_branch: Statement
    else_branch: Statement | None


@dataclass
class While(Statement):
    # Guarda a condicao e o corpo do ciclo while.
    condition: Expression
    body: Statement


@dataclass
class For(Statement):
    # Guarda variavel de controlo, limites e corpo do for.
    variable: str
    start: Expression
    stop: Expression
    body: Statement


@dataclass
class NoOp(Statement):
    # Instrucao vazia, usada em blocos vazios ou producoes empty.
    pass


# Classe base para expressoes que produzem valores.
class Expression(Node):
    pass


@dataclass
class Literal(Expression):
    # Valores escritos diretamente no programa: 5, true, 'texto'.
    value: Any
    type_name: str


@dataclass
class Variable(Expression):
    # Uso simples de uma variavel.
    name: str


@dataclass
class ArrayAccess(Expression):
    # Acesso indexado, por exemplo nums[i].
    name: str
    index: Expression


@dataclass
class UnaryOp(Expression):
    # Operadores com um operando: -x ou not x.
    op: str
    operand: Expression


@dataclass
class BinaryOp(Expression):
    # Operadores com dois lados: x + y, x < y, a and b.
    left: Expression
    op: str
    right: Expression


