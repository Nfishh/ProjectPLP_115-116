"""Report Generator untuk menyusun laporan hasil evaluasi PASS, FAIL, dan ERROR."""

from dataclasses import dataclass, field


@dataclass
class Finding:
    """Satu butir hasil pemeriksaan oleh evaluator atau parser."""

    line: int
    check_type: str
    status: str  # "PASS", "FAIL", atau "ERROR"
    message: str
    expected_type: str | None = None
    actual_type: str | None = None
    source: str = "DSL"


@dataclass
class EvaluationReport:
    """Kumpulan temuan dan ringkasan hasil analisis pipeline."""

    dsl_file: str
    source_file: str | None = None
    findings: list[Finding] = field(default_factory=list)
    symbol_table: dict[str, str] = field(default_factory=dict)

    @property
    def pass_count(self) -> int:
        return sum(1 for f in self.findings if f.status == "PASS")

    @property
    def fail_count(self) -> int:
        return sum(1 for f in self.findings if f.status == "FAIL")

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.status == "ERROR")

    @property
    def overall_status(self) -> str:
        if self.error_count > 0:
            return "ERROR"
        if self.fail_count > 0:
            return "FAIL"
        return "PASS"


def format_report(report: EvaluationReport, show_pass: bool = True) -> str:
    """Mengubah EvaluationReport menjadi laporan teks yang mudah dibaca."""
    lines: list[str] = []
    lines.append("=" * 72)
    lines.append("LAPORAN ANALISIS TIPE NUMERIK (DSL LARK + TREE-SITTER)")
    lines.append("=" * 72)
    lines.append(f"File DSL        : {report.dsl_file}")
    if report.source_file:
        lines.append(f"File Python     : {report.source_file}")
    lines.append(f"Status Akhir    : {report.overall_status}")
    lines.append("-" * 72)

    displayed = [
        item for item in report.findings
        if show_pass or item.status in ("FAIL", "ERROR")
    ]

    if not displayed:
        lines.append("Tidak ada temuan untuk ditampilkan.")
    else:
        for idx, item in enumerate(displayed, start=1):
            line_label = f"baris {item.line}" if item.line > 0 else "baris -"
            lines.append(
                f"{idx:>2}. [{item.status:<5}] ({item.source} | {line_label} | {item.check_type}) "
                f"{item.message}"
            )
            if item.expected_type or item.actual_type:
                exp = item.expected_type if item.expected_type is not None else "-"
                act = item.actual_type if item.actual_type is not None else "-"
                lines.append(f"    -> Expected: {exp} | Found: {act}")

    lines.append("-" * 72)
    lines.append(
        f"Ringkasan: PASS={report.pass_count}, "
        f"FAIL={report.fail_count}, "
        f"ERROR={report.error_count}, "
        f"Total={len(report.findings)}"
    )

    if report.symbol_table:
        lines.append("Symbol Table DSL:")
        for var_name, var_type in report.symbol_table.items():
            lines.append(f"  - {var_name} : {var_type}")

    lines.append("=" * 72)
    return "\n".join(lines)
