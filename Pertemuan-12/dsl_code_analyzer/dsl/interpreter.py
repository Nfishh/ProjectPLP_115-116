"""Interpreter parse tree Lark menjadi representasi instruksi & ekspresi (Jalur B)."""

from dataclasses import dataclass
from typing import Union

from lark import Token, Transformer, Tree, v_args


@dataclass
class IntLiteral:
    """Node AST literal integer pada DSL."""

    value: int
    line: int

    def format_expr(self) -> str:
        return str(self.value)


@dataclass
class FloatLiteral:
    """Node AST literal float pada DSL."""

    value: float
    line: int

    def format_expr(self) -> str:
        return str(self.value)


@dataclass
class VarRef:
    """Node AST referensi identifier variabel pada ekspresi DSL."""

    name: str
    line: int

    def format_expr(self) -> str:
        return self.name


@dataclass
class UnaryOp:
    """Node AST operasi unary (+ atau -) pada ekspresi DSL."""

    op: str
    operand: "ExprNode"
    line: int

    def format_expr(self) -> str:
        return f"({self.op}{self.operand.format_expr()})"


@dataclass
class BinaryOp:
    """Node AST operasi aritmetika biner (+, -, *, /) pada DSL."""

    op: str
    left: "ExprNode"
    right: "ExprNode"
    line: int

    def format_expr(self) -> str:
        return f"({self.left.format_expr()} {self.op} {self.right.format_expr()})"


ExprNode = Union[IntLiteral, FloatLiteral, VarRef, UnaryOp, BinaryOp]


@dataclass
class DeclareVarInstr:
    """Instruksi deklarasi variabel bertipe int/float."""

    line: int
    var_type: str
    var_name: str
    expr: ExprNode


@dataclass
class AssignVarInstr:
    """Instruksi assignment ke variabel yang sudah dideklarasikan."""

    line: int
    var_name: str
    expr: ExprNode


@dataclass
class ExpectVarInstr:
    """Instruksi pemeriksaan tipe eksplisit pada variabel DSL."""

    line: int
    var_name: str
    expected_type: str


@dataclass
class CheckPythonInstr:
    """Instruksi pemeriksaan tipe numerik terhadap program_info hasil Tree-sitter."""

    line: int
    target: str


Instruction = Union[DeclareVarInstr, AssignVarInstr, ExpectVarInstr, CheckPythonInstr]


def _token_line(token: Token, fallback: int = 0) -> int:
    return getattr(token, "line", None) or fallback


def _expr_line(node: ExprNode) -> int:
    return node.line


@v_args(inline=True)
class DslInterpreter(Transformer):
    """Menerjemahkan parse tree Lark menjadi daftar objek Instruction tanpa mengevaluasi tipe."""

    def start(self, *statements: Instruction) -> list[Instruction]:
        return list(statements)

    def int_lit(self, tok: Token) -> IntLiteral:
        return IntLiteral(value=int(str(tok)), line=_token_line(tok))

    def float_lit(self, tok: Token) -> FloatLiteral:
        return FloatLiteral(value=float(str(tok)), line=_token_line(tok))

    def var(self, tok: Token) -> VarRef:
        return VarRef(name=str(tok), line=_token_line(tok))

    def neg(self, operand: ExprNode) -> UnaryOp:
        return UnaryOp(op="-", operand=operand, line=_expr_line(operand))

    def pos(self, operand: ExprNode) -> UnaryOp:
        return UnaryOp(op="+", operand=operand, line=_expr_line(operand))

    def add(self, left: ExprNode, right: ExprNode) -> BinaryOp:
        return BinaryOp(op="+", left=left, right=right, line=_expr_line(left))

    def sub(self, left: ExprNode, right: ExprNode) -> BinaryOp:
        return BinaryOp(op="-", left=left, right=right, line=_expr_line(left))

    def mul(self, left: ExprNode, right: ExprNode) -> BinaryOp:
        return BinaryOp(op="*", left=left, right=right, line=_expr_line(left))

    def div(self, left: ExprNode, right: ExprNode) -> BinaryOp:
        return BinaryOp(op="/", left=left, right=right, line=_expr_line(left))

    def declaration(self, var_type: Token, var_name: Token, expr: ExprNode) -> DeclareVarInstr:
        return DeclareVarInstr(
            line=_token_line(var_name, _token_line(var_type)),
            var_type=str(var_type),
            var_name=str(var_name),
            expr=expr,
        )

    def assignment(self, var_name: Token, expr: ExprNode) -> AssignVarInstr:
        return AssignVarInstr(
            line=_token_line(var_name),
            var_name=str(var_name),
            expr=expr,
        )

    def expect_stmt(self, var_name: Token, expected_type: Token) -> ExpectVarInstr:
        return ExpectVarInstr(
            line=_token_line(var_name),
            var_name=str(var_name),
            expected_type=str(expected_type),
        )

    def py_target(self, target_tok: Token) -> tuple[str, int]:
        return (str(target_tok), _token_line(target_tok))

    def check_python_stmt(self, target_info: tuple[str, int]) -> CheckPythonInstr:
        target, line = target_info
        return CheckPythonInstr(line=line, target=target)


def interpret_parse_tree(tree: Tree) -> list[Instruction]:
    """Menjalankan DslInterpreter pada parse tree Lark dan mengembalikan daftar instruksi."""
    interpreter = DslInterpreter()
    result = interpreter.transform(tree)
    return list(result)
