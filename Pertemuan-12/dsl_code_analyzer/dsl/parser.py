"""Parser DSL berbasis Lark LALR dengan penanganan syntax error (Jalur B)."""

from dataclasses import dataclass
from pathlib import Path

from lark import Lark, Tree
from lark.exceptions import LarkError, UnexpectedInput


GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")


@dataclass
class DslSyntaxError:
    """Detail kesalahan sintaks saat mem-parsing file DSL."""

    line: int
    column: int
    message: str
    context: str = ""


@dataclass
class DslParseResult:
    """Hasil parsing file DSL oleh Lark."""

    source_name: str
    tree: Tree | None
    pretty_tree: str
    syntax_error: DslSyntaxError | None = None


def build_dsl_parser(grammar_path: Path = GRAMMAR_PATH) -> Lark:
    """Memuat grammar Lark dari file terpisah dan membangun parser LALR."""
    grammar_text = Path(grammar_path).read_text(encoding="utf-8")
    return Lark(grammar_text, parser="lalr", propagate_positions=True)


def parse_dsl_text(dsl_text: str, source_name: str = "<dsl>") -> DslParseResult:
    """Mem-parsing teks DSL menjadi parse tree Lark dan menangani syntax error."""
    parser = build_dsl_parser()

    try:
        tree = parser.parse(dsl_text)
        return DslParseResult(
            source_name=source_name,
            tree=tree,
            pretty_tree=tree.pretty(),
            syntax_error=None,
        )
    except UnexpectedInput as exc:
        context = ""
        try:
            context = exc.get_context(dsl_text)
        except Exception:
            context = ""
        return DslParseResult(
            source_name=source_name,
            tree=None,
            pretty_tree="",
            syntax_error=DslSyntaxError(
                line=getattr(exc, "line", 0) or 0,
                column=getattr(exc, "column", 0) or 0,
                message=str(exc).splitlines()[0] if str(exc) else "Syntax error DSL",
                context=context.strip(),
            ),
        )
    except LarkError as exc:
        return DslParseResult(
            source_name=source_name,
            tree=None,
            pretty_tree="",
            syntax_error=DslSyntaxError(
                line=0,
                column=0,
                message=str(exc),
                context="",
            ),
        )


def parse_dsl_file(dsl_path: Path) -> DslParseResult:
    """Membaca file .dsl dan mem-parsing isinya menggunakan Lark."""
    resolved_path = Path(dsl_path)
    dsl_text = resolved_path.read_text(encoding="utf-8")
    return parse_dsl_text(dsl_text, source_name=str(resolved_path))
