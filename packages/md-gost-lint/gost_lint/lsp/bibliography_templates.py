"""Share bibliography placeholders between marker templates, quick fixes and completions."""

from collections.abc import Collection

from gost_core.bibliography import REQUIRED

from gost_lint.lsp.completion_templates import Template

DESCRIPTION = "Описание источника"
BIB = "bib"


def field_snippet(name: str, index: int = 1) -> str:
    """Leave the value empty for the author to fill in."""
    return f'{name}="${{{index}:}}"'


def entry_snippet(
    kind: str,
    present: Collection[str] = (),
    *,
    first: int = 1,
) -> str:
    """Insert missing required fields with consecutive tab stops after the key."""
    missing = (name for name in REQUIRED[kind] if name not in present)
    fields = [field_snippet(name, index) for index, name in enumerate(missing, first)]
    return " ".join([kind, *fields])


def _template(kind: str, alias: str) -> Template:
    return Template(
        f"Источник {kind}",
        (f"bib-{kind}", f"источник {kind}", alias),
        f"<!-- #bib:${{1:KEY}} {entry_snippet(kind, first=2)} -->",
        (BIB, kind),
    )


TEMPLATES = (
    Template(
        "Источник",
        (BIB, "источник"),
        f"<!-- #bib:${{1:KEY}} ${{2:{DESCRIPTION}}} -->",
        (BIB, "source"),
    ),
    _template("book", "книга"),
    _template("article", "статья"),
    _template("web", "сайт"),
)
