"""Entry point pipeline terintegrasi: Tree-sitter CST + Lark DSL + Evaluator + Report."""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dsl.interpreter import interpret_parse_tree
from dsl.parser import parse_dsl_file
from evaluator.engine import RuleEvaluationEngine
from reports.result import EvaluationReport, Finding, format_report
from treesitter.extractor import ProgramInfo, extract_program_info
from treesitter.parser import parse_python_file


DEFAULT_SOURCE = BASE_DIR.parent / "simple_order_management.py"
DEFAULT_DSL = BASE_DIR / "rules" / "assignment.dsl"


def _resolve_input_path(raw_path: str) -> Path:
    candidate = Path(raw_path)
    if candidate.exists():
        return candidate.resolve()
    relative_to_base = (BASE_DIR / raw_path)
    if relative_to_base.exists():
        return relative_to_base.resolve()
    return candidate


def run_pipeline(
    source_path: Path | None,
    dsl_path: Path,
    show_tree: bool = True,
    show_program_info: bool = True,
    show_pass: bool = True,
) -> EvaluationReport:
    """Menjalankan seluruh tahapan pipeline dari Jalur A, Jalur B, Evaluator, hingga Report."""
    program_info: ProgramInfo | None = None

    # JALUR A: Source Code Python -> Tree-sitter -> CST -> program_info
    if source_path is not None:
        if not source_path.exists():
            report = EvaluationReport(
                dsl_file=str(dsl_path),
                source_file=str(source_path),
                findings=[
                    Finding(
                        line=0,
                        check_type="IO_ERROR",
                        status="ERROR",
                        message=f"File Python tidak ditemukan: {source_path}",
                        source="SYSTEM",
                    )
                ],
            )
            print(format_report(report, show_pass=show_pass))
            return report

        py_parse = parse_python_file(source_path)
        program_info = extract_program_info(py_parse)

        if show_program_info:
            print("=== [JALUR A] EKSTRAKSI TREE-SITTER CST (program_info) ===")
            print(f"Source file      : {program_info.source_file}")
            print(f"CST Root         : {program_info.cst_root_type}")
            print(f"Syntax errors    : {len(program_info.syntax_issues)}")
            print(f"Classes          : {list(program_info.classes.keys())}")
            print(f"Top functions    : {list(program_info.functions.keys())}")
            print(f"Numeric assigns  : {len(program_info.numeric_assignments)}")
            print(f"Numeric ops      : {len(program_info.numeric_operations)}")
            print(f"Numeric calls    : {len(program_info.numeric_calls)}")
            print(f"Numeric returns  : {len(program_info.numeric_returns)}")
            print()

    # JALUR B: File DSL -> Lark Parser -> Parse Tree -> Interpreter
    if not dsl_path.exists():
        report = EvaluationReport(
            dsl_file=str(dsl_path),
            source_file=str(source_path) if source_path else None,
            findings=[
                Finding(
                    line=0,
                    check_type="IO_ERROR",
                    status="ERROR",
                    message=f"File DSL tidak ditemukan: {dsl_path}",
                    source="SYSTEM",
                )
            ],
        )
        print(format_report(report, show_pass=show_pass))
        return report

    dsl_parse = parse_dsl_file(dsl_path)

    if dsl_parse.syntax_error is not None or dsl_parse.tree is None:
        err = dsl_parse.syntax_error
        assert err is not None
        detail = f"{err.message}"
        if err.context:
            detail = f"{detail} | Konteks: {err.context}"
        report = EvaluationReport(
            dsl_file=str(dsl_path),
            source_file=str(source_path) if source_path else None,
            findings=[
                Finding(
                    line=err.line,
                    check_type="DSL_SYNTAX",
                    status="ERROR",
                    message=f"Kesalahan sintaks DSL pada kolom {err.column}: {detail}",
                    source=dsl_path.name,
                )
            ],
        )
        if show_tree:
            print("=== [JALUR B] PARSE TREE DSL (LARK LALR) ===")
            print(f"Gagal mem-parsing '{dsl_path.name}' karena syntax error.\n")
        print(format_report(report, show_pass=show_pass))
        return report

    if show_tree:
        print("=== [JALUR B] PARSE TREE DSL (LARK LALR pretty()) ===")
        print(dsl_parse.pretty_tree.rstrip())
        print()

    instructions = interpret_parse_tree(dsl_parse.tree)

    # TAHAP EVALUASI & REPORT GENERATOR
    engine = RuleEvaluationEngine(program_info=program_info)
    report = engine.evaluate(instructions, dsl_file=str(dsl_path))
    print(format_report(report, show_pass=show_pass))
    return report


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pipeline DSL-Based Automated Python Code Analyzer (Tipe Numerik int & float)."
    )
    parser.add_argument(
        "--source",
        default=str(DEFAULT_SOURCE),
        help="Path file Python yang dianalisis oleh Tree-sitter (default: ../simple_order_management.py).",
    )
    parser.add_argument(
        "--dsl",
        default=str(DEFAULT_DSL),
        help="Path file aturan .dsl yang diparsing oleh Lark (default: rules/assignment.dsl).",
    )
    parser.add_argument(
        "--no-python",
        action="store_true",
        help="Jalankan evaluasi DSL saja tanpa mem-parsing file Python.",
    )
    parser.add_argument(
        "--hide-tree",
        action="store_true",
        help="Sembunyikan tampilan parse tree DSL.",
    )
    parser.add_argument(
        "--hide-program-info",
        action="store_true",
        help="Sembunyikan ringkasan ekstraksi CST Python.",
    )
    parser.add_argument(
        "--errors-only",
        action="store_true",
        help="Hanya tampilkan temuan berstatus FAIL dan ERROR pada laporan.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Keluar dengan kode non-zero jika terdapat FAIL atau ERROR.",
    )
    return parser


def main() -> int:
    args = build_arg_parser().parse_args()
    source_path = None if args.no_python else _resolve_input_path(args.source)
    dsl_path = _resolve_input_path(args.dsl)

    report = run_pipeline(
        source_path=source_path,
        dsl_path=dsl_path,
        show_tree=not args.hide_tree,
        show_program_info=not args.hide_program_info,
        show_pass=not args.errors_only,
    )

    if args.strict and report.overall_status != "PASS":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
