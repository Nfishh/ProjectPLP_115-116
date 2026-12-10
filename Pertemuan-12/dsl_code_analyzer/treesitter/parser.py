"""Parser Python berbasis Tree-sitter untuk membentuk CST (Jalur A)."""

from dataclasses import dataclass
from pathlib import Path

import tree_sitter_python as tspython
from tree_sitter import Language, Node, Parser, Tree


PY_LANGUAGE = Language(tspython.language())


@dataclass
class PythonSyntaxIssue:
    """Representasi kesalahan sintaks yang ditemukan pada CST Python."""

    kind: str
    line: int
    column: int
    node_type: str


@dataclass
class PythonParseResult:
    """Hasil parsing source code Python menggunakan Tree-sitter."""

    source_path: Path
    source_bytes: bytes
    tree: Tree
    root_node: Node
    syntax_issues: list[PythonSyntaxIssue]


def _collect_syntax_issues(node: Node) -> list[PythonSyntaxIssue]:
    """Menelusuri CST secara rekursif untuk menemukan node ERROR atau MISSING."""
    issues: list[PythonSyntaxIssue] = []

    if node.type == "ERROR" or node.is_missing:
        kind = "MISSING" if node.is_missing else "ERROR"
        issues.append(
            PythonSyntaxIssue(
                kind=kind,
                line=node.start_point.row + 1,
                column=node.start_point.column + 1,
                node_type=node.type,
            )
        )

    for child in node.children:
        issues.extend(_collect_syntax_issues(child))

    return issues


def parse_python_file(source_path: Path) -> PythonParseResult:
    """Membaca file Python dan mem-parsingnya menjadi CST dengan Tree-sitter."""
    resolved_path = Path(source_path)
    source_bytes = resolved_path.read_bytes()

    parser = Parser(PY_LANGUAGE)
    tree = parser.parse(source_bytes)
    root_node = tree.root_node
    syntax_issues = _collect_syntax_issues(root_node)

    return PythonParseResult(
        source_path=resolved_path,
        source_bytes=source_bytes,
        tree=tree,
        root_node=root_node,
        syntax_issues=syntax_issues,
    )
