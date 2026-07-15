from __future__ import annotations

from dataclasses import dataclass

from . import ast_nodes as ast
from .semantic import Symbol, format_type


@dataclass(frozen=True)
class Slot:
    name: str
    type_spec: ast.TypeSpec
    address: int


class CodeGenerator:

    def __init__(self, symbols: dict[str, Symbol]) -> None:
        self.slots = self._assign_slots(symbols)
        self.instructions: list[str] = []
        self.label_count = 0

    def generate(self, program: ast.Program) -> str:
        self.emit(f"// programa {program.name}")
        self.emit("// alocacao de variaveis globais")
        for slot in self.slots.values():
            self.emit(
                f"pushi 0 // gp[{slot.address}] - {slot.name}: "
                f"{format_type(slot.type_spec)}"
            )
        self.emit("")
        self.emit("start")
        self._allocate_arrays()
        self._statement(program.block.compound)
        self.emit("stop")
        return "\n".join(self.instructions) + "\n"

    def _assign_slots(self, symbols: dict[str, Symbol]) -> dict[str, Slot]:
        slots: dict[str, Slot] = {}
        next_address = 0
        for name, symbol in symbols.items():
            slots[name] = Slot(name, symbol.type_spec, next_address)
            next_address += 1
        return slots

    def emit(self, instruction: str) -> None:
        self.instructions.append(instruction)

    def emit_label(self, label: str) -> None:
        self.instructions.append(f"{label}:")

    def label(self, prefix: str) -> str:
        self.label_count += 1
        return f"{prefix}{self.label_count}"

    def _allocate_arrays(self) -> None:
        for slot in self.slots.values():
            if isinstance(slot.type_spec, ast.ArrayType):
                self.emit(f"pushi {slot.type_spec.size}")
                self.emit("allocn")
                self.emit(f"storeg {slot.address}")

    def _statement(self, statement: ast.Statement) -> None:
        if isinstance(statement, ast.Compound):
            for child in statement.statements:
                self._statement(child)
            return

        if isinstance(statement, ast.Assign):
            self._store_target(statement.target, statement.value)
            return

        if isinstance(statement, ast.ProcedureCall):
            self._procedure_call(statement)
            return

        if isinstance(statement, ast.If):
            else_label = self.label("else")
            end_label = self.label("endif")
            self._expr(statement.condition)
            self.emit(f"jz {else_label}")
            self._statement(statement.then_branch)
            self.emit(f"jump {end_label}")
            self.emit_label(else_label)
            if statement.else_branch is not None:
                self._statement(statement.else_branch)
            self.emit_label(end_label)
            return

        if isinstance(statement, ast.While):
            start_label = self.label("while")
            end_label = self.label("endwhile")
            self.emit_label(start_label)
            self._expr(statement.condition)
            self.emit(f"jz {end_label}")
            self._statement(statement.body)
            self.emit(f"jump {start_label}")
            self.emit_label(end_label)
            return

        if isinstance(statement, ast.For):
            start_label = self.label("for")
            end_label = self.label("endfor")
            slot = self.slots[statement.variable]
            self._expr(statement.start)
            self.emit(f"storeg {slot.address}")
            self.emit_label(start_label)
            self.emit(f"pushg {slot.address}")
            self._expr(statement.stop)
            self.emit("infeq")
            self.emit(f"jz {end_label}")
            self._statement(statement.body)
            self.emit(f"pushg {slot.address}")
            self.emit("pushi 1")
            self.emit("add")
            self.emit(f"storeg {slot.address}")
            self.emit(f"jump {start_label}")
            self.emit_label(end_label)
            return

        if isinstance(statement, ast.NoOp):
            return

        raise TypeError(f"Unsupported statement: {statement!r}")

    def _procedure_call(self, call: ast.ProcedureCall) -> None:
        if call.name == "writeln":
            for arg in call.args:
                self._expr(arg)
                self.emit(self._write_opcode(arg))
            self.emit("writeln")
            return

        if call.name == "readln":
            for arg in call.args:
                self._read_into(arg)
            return

        raise TypeError(f"Unsupported procedure: {call.name}")

    def _read_into(self, target: ast.Expression) -> None:
        if isinstance(target, ast.Variable):
            slot = self.slots[target.name]
            self.emit("read")
            self.emit("atoi")
            self.emit(f"storeg {slot.address}")
            return

        if isinstance(target, ast.ArrayAccess):
            slot = self.slots[target.name]
            array_type = self._array_type(slot)
            self.emit(f"pushg {slot.address}")
            self._array_index(target.index, array_type)
            self.emit("read")
            self.emit("atoi")
            self.emit("storen")
            return

        raise TypeError(f"Invalid read target: {target!r}")

    def _store_target(
        self, target: ast.Variable | ast.ArrayAccess, value: ast.Expression
    ) -> None:
        if isinstance(target, ast.Variable):
            slot = self.slots[target.name]
            self._expr(value)
            self.emit(f"storeg {slot.address}")
            return

        if isinstance(target, ast.ArrayAccess):
            slot = self.slots[target.name]
            array_type = self._array_type(slot)
            self.emit(f"pushg {slot.address}")
            self._array_index(target.index, array_type)
            self._expr(value)
            self.emit("storen")
            return

        raise TypeError(f"Invalid assignment target: {target!r}")

    def _expr(self, expression: ast.Expression) -> None:
        if isinstance(expression, ast.Literal):
            if expression.type_name == "integer":
                self.emit(f"pushi {expression.value}")
            elif expression.type_name == "boolean":
                self.emit(f"pushi {1 if expression.value else 0}")
            elif expression.type_name == "string":
                self.emit(f"pushs {quote_vm_string(expression.value)}")
            else:
                raise TypeError(f"Unsupported literal type: {expression.type_name}")
            return

        if isinstance(expression, ast.Variable):
            slot = self.slots[expression.name]
            self.emit(f"pushg {slot.address}")
            return

        if isinstance(expression, ast.ArrayAccess):
            slot = self.slots[expression.name]
            array_type = self._array_type(slot)
            self.emit(f"pushg {slot.address}")
            self._array_index(expression.index, array_type)
            self.emit("loadn")
            return

        if isinstance(expression, ast.UnaryOp):
            self._expr(expression.operand)
            if expression.op == "minus":
                self.emit("pushi -1")
                self.emit("mul")
            elif expression.op == "not":
                self.emit("not")
            else:
                raise TypeError(f"Unsupported unary operator: {expression.op}")
            return

        if isinstance(expression, ast.BinaryOp):
            self._expr(expression.left)
            self._expr(expression.right)
            for opcode in self._binary_opcodes(expression.op):
                self.emit(opcode)
            return

        raise TypeError(f"Unsupported expression: {expression!r}")

    def _binary_opcodes(self, op: str) -> list[str]:
        opcodes = {
            "plus": "add",
            "minus": "sub",
            "times": "mul",
            "div": "div",
            "mod": "mod",
            "and": "and",
            "or": "or",
            "eq": "equal",
            "lt": "inf",
            "le": "infeq",
            "gt": "sup",
            "ge": "supeq",
        }
        if op == "ne":
            return ["equal", "not"]
        return [opcodes[op]]

    def _array_type(self, slot: Slot) -> ast.ArrayType:
        if not isinstance(slot.type_spec, ast.ArrayType):
            raise TypeError(f"{slot.name} is not an array")
        return slot.type_spec

    def _array_index(self, index: ast.Expression, array_type: ast.ArrayType) -> None:
        self._expr(index)
        if array_type.lower != 0:
            self.emit(f"pushi {array_type.lower}")
            self.emit("sub")

    def _write_opcode(self, expression: ast.Expression) -> str:
        expr_type = self._expr_type(expression)
        if isinstance(expr_type, ast.ScalarType) and expr_type.name == "string":
            return "writes"
        return "writei"

    def _expr_type(self, expression: ast.Expression) -> ast.TypeSpec:
        if isinstance(expression, ast.Literal):
            return ast.ScalarType(expression.type_name)
        if isinstance(expression, ast.Variable):
            return self.slots[expression.name].type_spec
        if isinstance(expression, ast.ArrayAccess):
            return self._array_type(self.slots[expression.name]).element_type
        if isinstance(expression, ast.UnaryOp):
            return ast.ScalarType("boolean" if expression.op == "not" else "integer")
        if isinstance(expression, ast.BinaryOp):
            if expression.op in {"plus", "minus", "times", "div", "mod"}:
                return ast.ScalarType("integer")
            return ast.ScalarType("boolean")
        raise TypeError(f"Unsupported expression: {expression!r}")


def quote_vm_string(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'
