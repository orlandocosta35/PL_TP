from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class Node:
    pass


class TypeSpec(Node):
    pass


@dataclass(frozen=True)
class ScalarType(TypeSpec):
    name: str


@dataclass(frozen=True)
class ArrayType(TypeSpec):
    lower: int
    upper: int
    element_type: TypeSpec

    @property
    def size(self) -> int:
        return self.upper - self.lower + 1


@dataclass
class Program(Node):
    name: str
    block: Block


@dataclass
class Block(Node):
    declarations: list[VarDecl]
    compound: Compound


@dataclass
class VarDecl(Node):
    names: list[str]
    type_spec: TypeSpec


class Statement(Node):
    pass


@dataclass
class Compound(Statement):
    statements: list[Statement]


@dataclass
class Assign(Statement):
    target: Variable | ArrayAccess
    value: Expression


@dataclass
class ProcedureCall(Statement):
    name: str
    args: list[Expression]


@dataclass
class If(Statement):
    condition: Expression
    then_branch: Statement
    else_branch: Statement | None


@dataclass
class While(Statement):
    condition: Expression
    body: Statement


@dataclass
class For(Statement):
    variable: str
    start: Expression
    stop: Expression
    body: Statement


@dataclass
class NoOp(Statement):
    pass


class Expression(Node):
    pass


@dataclass
class Literal(Expression):
    value: Any
    type_name: str


@dataclass
class Variable(Expression):
    name: str


@dataclass
class ArrayAccess(Expression):
    name: str
    index: Expression


@dataclass
class UnaryOp(Expression):
    op: str
    operand: Expression


@dataclass
class BinaryOp(Expression):
    left: Expression
    op: str
    right: Expression


