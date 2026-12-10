"""Rule Evaluation Engine untuk pemeriksaan tipe numerik int dan float."""

from pathlib import Path

from dsl.interpreter import (
    AssignVarInstr,
    BinaryOp,
    CheckPythonInstr,
    DeclareVarInstr,
    ExpectVarInstr,
    ExprNode,
    FloatLiteral,
    Instruction,
    IntLiteral,
    UnaryOp,
    VarRef,
)
from reports.result import EvaluationReport, Finding
from treesitter.extractor import ProgramInfo


def check_numeric_compatibility(expected_type: str, actual_type: str) -> tuple[bool, str]:
    """Memeriksa kesesuaian tipe numerik antara target dan nilai hasil ekspresi."""
    if actual_type == expected_type:
        return True, f"tipe '{actual_type}' sesuai dengan '{expected_type}'"

    if expected_type == "float" and actual_type == "int":
        return True, "konversi numerik implisit 'int' ke 'float' diperbolehkan"

    if expected_type == "int" and actual_type == "float":
        return False, "nilai 'float' tidak boleh dimasukkan ke variabel 'int' tanpa konversi eksplisit"

    return False, f"ketidaksesuaian tipe: mengharapkan '{expected_type}', menerima '{actual_type}'"


class RuleEvaluationEngine:
    """Evaluator terpisah yang menggabungkan instruksi DSL dan program_info Python."""

    def __init__(self, program_info: ProgramInfo | None = None) -> None:
        self.program_info = program_info
        self.symbol_table: dict[str, str] = {}
        self.findings: list[Finding] = []

    def evaluate(self, instructions: list[Instruction], dsl_file: str) -> EvaluationReport:
        """Mengevaluasi seluruh instruksi hasil Interpreter dan mengembalikan EvaluationReport."""
        self.symbol_table = {}
        self.findings = []

        for instr in instructions:
            if isinstance(instr, DeclareVarInstr):
                self._eval_declaration(instr)
            elif isinstance(instr, AssignVarInstr):
                self._eval_assignment(instr)
            elif isinstance(instr, ExpectVarInstr):
                self._eval_expect(instr)
            elif isinstance(instr, CheckPythonInstr):
                self._eval_check_python(instr)

        source_file = self.program_info.source_file if self.program_info else None
        return EvaluationReport(
            dsl_file=dsl_file,
            source_file=source_file,
            findings=list(self.findings),
            symbol_table=dict(self.symbol_table),
        )

    def _eval_expr(self, expr: ExprNode) -> str:
        """Menentukan tipe ekspresi DSL serta mencatat temuan jika ada variabel tak terdefinisi."""
        if isinstance(expr, IntLiteral):
            return "int"

        if isinstance(expr, FloatLiteral):
            return "float"

        if isinstance(expr, VarRef):
            if expr.name not in self.symbol_table:
                self.findings.append(
                    Finding(
                        line=expr.line,
                        check_type="SCOPE",
                        status="FAIL",
                        message=f"Variabel '{expr.name}' digunakan sebelum dideklarasikan.",
                        expected_type="declared variable",
                        actual_type="undeclared",
                        source="DSL",
                    )
                )
                return "error"
            return self.symbol_table[expr.name]

        if isinstance(expr, UnaryOp):
            return self._eval_expr(expr.operand)

        if isinstance(expr, BinaryOp):
            left_t = self._eval_expr(expr.left)
            right_t = self._eval_expr(expr.right)
            if "error" in (left_t, right_t):
                return "error"
            if expr.op == "/":
                return "float"
            return "float" if "float" in (left_t, right_t) else "int"

        return "error"

    def _eval_declaration(self, instr: DeclareVarInstr) -> None:
        if instr.var_name in self.symbol_table:
            self.findings.append(
                Finding(
                    line=instr.line,
                    check_type="REDECLARATION",
                    status="FAIL",
                    message=(
                        f"Variabel '{instr.var_name}' sudah dideklarasikan sebelumnya "
                        f"dengan tipe '{self.symbol_table[instr.var_name]}'."
                    ),
                    expected_type="unique variable name",
                    actual_type=instr.var_type,
                    source="DSL",
                )
            )
            self._eval_expr(instr.expr)
            return

        actual_type = self._eval_expr(instr.expr)
        expr_str = instr.expr.format_expr()

        if actual_type == "error":
            self.findings.append(
                Finding(
                    line=instr.line,
                    check_type="DECLARATION",
                    status="FAIL",
                    message=(
                        f"Deklarasi '{instr.var_type} {instr.var_name} = {expr_str};' "
                        f"gagal karena ekspresi mengandung variabel yang tidak valid."
                    ),
                    expected_type=instr.var_type,
                    actual_type="error",
                    source="DSL",
                )
            )
            self.symbol_table[instr.var_name] = instr.var_type
            return

        ok, reason = check_numeric_compatibility(instr.var_type, actual_type)
        self.findings.append(
            Finding(
                line=instr.line,
                check_type="DECLARATION",
                status="PASS" if ok else "FAIL",
                message=f"Deklarasi '{instr.var_type} {instr.var_name} = {expr_str};': {reason}.",
                expected_type=instr.var_type,
                actual_type=actual_type,
                source="DSL",
            )
        )
        self.symbol_table[instr.var_name] = instr.var_type

    def _eval_assignment(self, instr: AssignVarInstr) -> None:
        actual_type = self._eval_expr(instr.expr)
        expr_str = instr.expr.format_expr()

        if instr.var_name not in self.symbol_table:
            self.findings.append(
                Finding(
                    line=instr.line,
                    check_type="SCOPE",
                    status="FAIL",
                    message=(
                        f"Assignment '{instr.var_name} = {expr_str};' gagal: "
                        f"variabel '{instr.var_name}' belum dideklarasikan."
                    ),
                    expected_type="declared variable",
                    actual_type="undeclared",
                    source="DSL",
                )
            )
            return

        expected_type = self.symbol_table[instr.var_name]
        if actual_type == "error":
            self.findings.append(
                Finding(
                    line=instr.line,
                    check_type="ASSIGNMENT",
                    status="FAIL",
                    message=(
                        f"Assignment '{instr.var_name} = {expr_str};' gagal karena "
                        f"ekspresi di sisi kanan tidak valid."
                    ),
                    expected_type=expected_type,
                    actual_type="error",
                    source="DSL",
                )
            )
            return

        ok, reason = check_numeric_compatibility(expected_type, actual_type)
        self.findings.append(
            Finding(
                line=instr.line,
                check_type="ASSIGNMENT",
                status="PASS" if ok else "FAIL",
                message=f"Assignment '{instr.var_name} = {expr_str};': {reason}.",
                expected_type=expected_type,
                actual_type=actual_type,
                source="DSL",
            )
        )

    def _eval_expect(self, instr: ExpectVarInstr) -> None:
        if instr.var_name not in self.symbol_table:
            self.findings.append(
                Finding(
                    line=instr.line,
                    check_type="EXPECT",
                    status="FAIL",
                    message=f"Pemeriksaan 'expect {instr.var_name} : {instr.expected_type};' gagal: variabel belum dideklarasikan.",
                    expected_type=instr.expected_type,
                    actual_type="undeclared",
                    source="DSL",
                )
            )
            return

        actual_type = self.symbol_table[instr.var_name]
        matched = actual_type == instr.expected_type
        self.findings.append(
            Finding(
                line=instr.line,
                check_type="EXPECT",
                status="PASS" if matched else "FAIL",
                message=(
                    f"Pemeriksaan tipe '{instr.var_name}' mengharapkan '{instr.expected_type}', "
                    f"ditemukan '{actual_type}'."
                ),
                expected_type=instr.expected_type,
                actual_type=actual_type,
                source="DSL",
            )
        )

    def _eval_check_python(self, instr: CheckPythonInstr) -> None:
        if self.program_info is None:
            self.findings.append(
                Finding(
                    line=instr.line,
                    check_type="PIPELINE",
                    status="ERROR",
                    message=(
                        f"Aturan 'check python {instr.target};' gagal dijalankan: "
                        f"program_info dari Tree-sitter tidak tersedia."
                    ),
                    source="DSL",
                )
            )
            return

        py_label = Path(self.program_info.source_file).name
        if self.program_info.syntax_issues:
            for issue in self.program_info.syntax_issues:
                self.findings.append(
                    Finding(
                        line=issue.line,
                        check_type="PYTHON_SYNTAX",
                        status="ERROR",
                        message=f"Syntax error Python ({issue.kind}) pada kolom {issue.column}.",
                        source=py_label,
                    )
                )
            return

        targets = (
            ("calls", "assignments", "operations", "returns")
            if instr.target == "all"
            else (instr.target,)
        )

        if "calls" in targets:
            self._check_python_calls(py_label)
        if "assignments" in targets:
            self._check_python_assignments(py_label)
        if "operations" in targets:
            self._check_python_operations(py_label)
        if "returns" in targets:
            self._check_python_returns(py_label)

    def _check_python_calls(self, py_label: str) -> None:
        assert self.program_info is not None
        for call in self.program_info.numeric_calls:
            if call.actual_type is None:
                continue
            ok, reason = check_numeric_compatibility(call.expected_type, call.actual_type)
            self.findings.append(
                Finding(
                    line=call.line,
                    check_type="PYTHON_CALL",
                    status="PASS" if ok else "FAIL",
                    message=(
                        f"[{call.caller_scope}] Argumen '{call.arg_text}' untuk parameter "
                        f"'{call.callee_name}({call.param_name})': {reason}."
                    ),
                    expected_type=call.expected_type,
                    actual_type=call.actual_type,
                    source=py_label,
                )
            )

    def _check_python_assignments(self, py_label: str) -> None:
        assert self.program_info is not None
        for item in self.program_info.numeric_assignments:
            if item.annotated_type:
                if item.inferred_type is None or item.inferred_type == "error":
                    self.findings.append(
                        Finding(
                            line=item.line,
                            check_type="PYTHON_ASSIGNMENT",
                            status="FAIL",
                            message=(
                                f"[{item.scope_name}] Assignment beranotasi '{item.expression_text}' "
                                f"memiliki ekspresi yang tidak kompatibel."
                            ),
                            expected_type=item.annotated_type,
                            actual_type=item.inferred_type or "unknown",
                            source=py_label,
                        )
                    )
                else:
                    ok, reason = check_numeric_compatibility(item.annotated_type, item.inferred_type)
                    self.findings.append(
                        Finding(
                            line=item.line,
                            check_type="PYTHON_ASSIGNMENT",
                            status="PASS" if ok else "FAIL",
                            message=f"[{item.scope_name}] '{item.expression_text}': {reason}.",
                            expected_type=item.annotated_type,
                            actual_type=item.inferred_type,
                            source=py_label,
                        )
                    )
            else:
                if item.inferred_type == "error":
                    self.findings.append(
                        Finding(
                            line=item.line,
                            check_type="PYTHON_ASSIGNMENT",
                            status="FAIL",
                            message=f"[{item.scope_name}] Assignment '{item.expression_text}' menghasilkan tipe error.",
                            expected_type="int | float",
                            actual_type="error",
                            source=py_label,
                        )
                    )
                elif item.inferred_type is not None:
                    note = ""
                    if (
                        item.previous_type in ("int", "float")
                        and item.previous_type != item.inferred_type
                    ):
                        note = f" (inferensi berubah dari '{item.previous_type}' menjadi '{item.inferred_type}')"
                    self.findings.append(
                        Finding(
                            line=item.line,
                            check_type="PYTHON_ASSIGNMENT",
                            status="PASS",
                            message=(
                                f"[{item.scope_name}] Assignment numerik '{item.expression_text}' "
                                f"terinferensi '{item.inferred_type}'{note}."
                            ),
                            expected_type=item.inferred_type,
                            actual_type=item.inferred_type,
                            source=py_label,
                        )
                    )

    def _check_python_operations(self, py_label: str) -> None:
        assert self.program_info is not None
        for op in self.program_info.numeric_operations:
            if op.left_type is None or op.right_type is None:
                continue
            if op.result_type == "error":
                self.findings.append(
                    Finding(
                        line=op.line,
                        check_type="PYTHON_OPERATION",
                        status="FAIL",
                        message=(
                            f"[{op.scope_name}] Operasi '{op.expression_text}' tidak kompatibel: "
                            f"'{op.left_type}' {op.operator} '{op.right_type}'."
                        ),
                        expected_type="numeric (int/float)",
                        actual_type=f"{op.left_type} {op.operator} {op.right_type}",
                        source=py_label,
                    )
                )
            else:
                self.findings.append(
                    Finding(
                        line=op.line,
                        check_type="PYTHON_OPERATION",
                        status="PASS",
                        message=(
                            f"[{op.scope_name}] Operasi '{op.expression_text}' "
                            f"('{op.left_type}' {op.operator} '{op.right_type}') menghasilkan '{op.result_type}'."
                        ),
                        expected_type="numeric (int/float)",
                        actual_type=op.result_type,
                        source=py_label,
                    )
                )

    def _check_python_returns(self, py_label: str) -> None:
        assert self.program_info is not None
        for ret in self.program_info.numeric_returns:
            if ret.actual_return is None:
                continue
            ok, reason = check_numeric_compatibility(ret.expected_return, ret.actual_return)
            self.findings.append(
                Finding(
                    line=ret.line,
                    check_type="PYTHON_RETURN",
                    status="PASS" if ok else "FAIL",
                    message=f"[{ret.function_name}] '{ret.return_text}': {reason}.",
                    expected_type=ret.expected_return,
                    actual_type=ret.actual_return,
                    source=py_label,
                )
            )
