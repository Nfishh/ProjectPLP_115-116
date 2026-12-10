"""Skrip pengujian end-to-end seluruh skenario DSL dan integrasi Tree-sitter."""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dsl.interpreter import interpret_parse_tree
from dsl.parser import parse_dsl_file
from evaluator.engine import RuleEvaluationEngine
from main import run_pipeline
from treesitter.extractor import extract_program_info
from treesitter.parser import parse_python_file


def _evaluate_only(dsl_path: Path, source_path: Path | None = None):
    program_info = None
    if source_path is not None:
        program_info = extract_program_info(parse_python_file(source_path))
    dsl_res = parse_dsl_file(dsl_path)
    if dsl_res.syntax_error or dsl_res.tree is None:
        return dsl_res, None
    instrs = interpret_parse_tree(dsl_res.tree)
    report = RuleEvaluationEngine(program_info=program_info).evaluate(instrs, str(dsl_path))
    return dsl_res, report


def run_all_tests() -> None:
    rules_dir = BASE_DIR / "rules"
    order_py = BASE_DIR.parent / "simple_order_management.py"
    student_py = BASE_DIR / "source" / "student_code.py"
    friend_dsl = BASE_DIR.parent / "uji.dsl"

    print("\n" + "#" * 72)
    print("PENGUJIAN 1: SKENARIO VALID (1, 2, 3, 4, 5, 7)")
    print("#" * 72)
    report1 = run_pipeline(None, rules_dir / "test_01_valid_numeric.dsl", show_tree=True)
    assert report1.overall_status == "PASS", f"Harus PASS, dapat {report1.overall_status}"
    assert report1.fail_count == 0 and report1.error_count == 0

    print("\n" + "#" * 72)
    print("PENGUJIAN 2: ASSIGNMENT FLOAT KE VARIABEL INT (SKENARIO 6)")
    print("#" * 72)
    report2 = run_pipeline(None, rules_dir / "test_02_float_to_int.dsl", show_tree=True)
    assert report2.overall_status == "FAIL"
    assert report2.fail_count == 4, f"Harus 4 FAIL, dapat {report2.fail_count}"

    print("\n" + "#" * 72)
    print("PENGUJIAN 3: VARIABEL BELUM DIDEKLARASIKAN (SKENARIO 8)")
    print("#" * 72)
    report3 = run_pipeline(None, rules_dir / "test_03_undeclared_var.dsl", show_tree=True)
    assert report3.overall_status == "FAIL"
    assert report3.fail_count >= 3

    print("\n" + "#" * 72)
    print("PENGUJIAN 4: OPERASI DENGAN TIPE TIDAK SESUAI + PYTHON CST (SKENARIO 9)")
    print("#" * 72)
    report4 = run_pipeline(order_py, rules_dir / "test_04_type_mismatch_ops.dsl", show_tree=False)
    assert report4.overall_status == "FAIL"
    assert any(f.check_type == "PYTHON_OPERATION" and f.status == "FAIL" for f in report4.findings)

    print("\n" + "#" * 72)
    print("PENGUJIAN 5: DSL DENGAN KESALAHAN SINTAKS (SKENARIO 10)")
    print("#" * 72)
    report5 = run_pipeline(None, rules_dir / "test_05_syntax_error.dsl", show_tree=True)
    assert report5.overall_status == "ERROR"
    assert report5.error_count == 1

    print("\n" + "#" * 72)
    print("PENGUJIAN 6: KOMPATIBILITAS FILE DSL AWAL TEMAN (../uji.dsl)")
    print("#" * 72)
    report6 = run_pipeline(None, friend_dsl, show_tree=True)
    assert report6.overall_status == "FAIL"
    assert report6.fail_count == 2  # baris 3 (c = a + b) & baris 5 (e undeclared)

    print("\n" + "#" * 72)
    print("PENGUJIAN 7: INTEGRASI END-TO-END (simple_order_management.py + assignment.dsl)")
    print("#" * 72)
    report7 = run_pipeline(order_py, rules_dir / "assignment.dsl", show_tree=True)
    assert report7.overall_status == "FAIL"
    py_fails = [f for f in report7.findings if f.status == "FAIL" and f.source == "simple_order_management.py"]
    assert len(py_fails) == 3, f"Harusnya 3 FAIL numerik di simple_order_management.py, dapat {len(py_fails)}"

    print("\n" + "#" * 72)
    print("PENGUJIAN 8: INTEGRASI END-TO-END (student_code.py + python_numeric_check.dsl)")
    print("#" * 72)
    report8 = run_pipeline(student_py, rules_dir / "python_numeric_check.dsl", show_tree=False)
    assert report8.overall_status == "FAIL"
    assert any(f.line == 13 and f.status == "FAIL" for f in report8.findings)
    assert any(f.line == 19 and f.status == "FAIL" for f in report8.findings)

    # Uji tambahan terstruktur: pipeline tanpa program_info saat memanggil check python
    _, report_no_py = _evaluate_only(rules_dir / "python_numeric_check.dsl", source_path=None)
    assert report_no_py is not None and report_no_py.overall_status == "ERROR"

    print("\nSEMUA 9 KASUS PENGUJIAN BERHASIL DIJALANKAN DAN TERVERIFIKASI.")


if __name__ == "__main__":
    run_all_tests()
