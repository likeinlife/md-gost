"""Symbol completions for the explanation under a display formula."""

from pathlib import Path

from gost_core.markdown import Document

from gost_lint.lsp.completion_formulas import formula_symbol_suggestions

PERT = r"""<!-- #eq:pert -->

$$T_{ож} = \frac{t_{мин} + 4t_{нв} + t_{макс}}{6}$$

где $"""
MATURITY = r"""<!-- #eq:maturity -->

$$K_{з} = \frac{\sum_{i=1}^{n} w_i x_i}{\sum_{i=1}^{n} w_i}$$

где $"""
UNION = r"""$$A = \bigcup_{i=1}^{n} A_i$$

где $"""
CASES = r"""$$f=\begin{cases} \alpha_i & x \ge 0 \\ \vec{v} & \text{иначе} \end{cases}$$

где $"""
EXPLAINED = r"""<!-- #eq:pert -->

$$T_{ож} = \frac{t_{мин} + 4t_{нв} + t_{макс}}{6}$$

где $T_{ож}$ — ожидаемая продолжительность работы, рабочих дней;
$"""


def _labels(source: str) -> list[str]:
    document = Document.from_text(Path("chapter.md"), Path(), source)
    line = len(document.lines) - 1
    choices = formula_symbol_suggestions(document, line, len(document.lines[line]))
    assert choices is not None
    return [choice.label for choice in choices]


def test_pert_symbols_follow_formula_order() -> None:
    labels = _labels(PERT)
    assert labels == ["T_{ож}", "t_{мин}", "t_{нв}", "t_{макс}"]


def test_completion_inserts_the_symbol_and_a_dash() -> None:
    document = Document.from_text(Path("chapter.md"), Path(), PERT)
    line = len(document.lines) - 1
    choice = formula_symbol_suggestions(document, line, len(document.lines[line]))
    assert choice is not None
    assert choice[0].text == "$T_{ож}$ — "


def test_typed_prefix_narrows_the_symbols() -> None:
    assert _labels(f"{PERT}t_") == ["t_{мин}", "t_{нв}", "t_{макс}"]


def test_explained_symbol_is_not_offered_again() -> None:
    assert _labels(EXPLAINED) == ["t_{мин}", "t_{нв}", "t_{макс}"]


def test_structural_commands_are_not_symbols() -> None:
    labels = _labels(MATURITY)
    assert "frac" not in labels
    assert not any(label.startswith("\\") for label in labels)
    assert _labels(CASES) == ["f", r"\alpha_i", "x", "v"]
    assert _labels(CASES.replace(r"\end{cases}", "")) == []


def test_operators_keep_indexed_symbols() -> None:
    assert _labels(MATURITY) == ["K_{з}", "i", "n", "w_i", "x_i"]
    assert _labels(UNION) == ["A", "i", "n", "A_i"]
