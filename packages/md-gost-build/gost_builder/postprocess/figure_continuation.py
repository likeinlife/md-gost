"""Optional «Рисунок N, лист k» labels after known figure pagination.

Ordinary ``build`` never invents continuation labels: OOXML from Pandoc has no
page geometry for a figure, and Word writes ``w:lastRenderedPageBreak`` only
after a real layout pass. The baseline keeps the image with its caption
(``keepWithNext`` / ``fit_images``). Call ``apply_figure_sheet_labels`` only
when sheet breaks are already known — the same class of decision as table
continuation after pagination.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from gost_builder.postprocess.figure_legends import IMAGE_CAPTION
from gost_builder.postprocess.styles import style_name

MIN_CONTINUATION_SHEET = 2


@dataclass(frozen=True, slots=True)
class FigureSheetBreak:
    """One continuation sheet known from a layout engine.

    ``number`` is the figure number already on the first-page caption
    (``1``, ``А.1``, …). ``sheet`` is the 1-based sheet index and must be
    at least 2. ``after`` is the body paragraph after which the short label
    is inserted — typically the last fragment that landed on the previous
    sheet of this figure.
    """

    number: str
    sheet: int
    after: Paragraph

    def place(self, known: set[str]) -> bool:
        """Insert the short label when this break is a real continuation."""
        if self.sheet < MIN_CONTINUATION_SHEET:
            return False
        if known and self.number not in known:
            message = f"no figure caption with number {self.number!r}"
            raise ValueError(message)
        _insert_continuation(self.after, sheet_label(self.number, self.sheet))
        return True


def figure_number(caption: str) -> str | None:
    """Return the figure number from a first-page caption, if any."""
    match = re.match(r"^Рисунок\s+((?:[А-ЯЁ]\.)?\d+)\b", caption.strip())
    if match is None:
        return None
    return match.group(1)


def sheet_label(number: str, sheet: int) -> str:
    """Format the short continuation caption for sheet ``k`` (k ≥ 2)."""
    if sheet < MIN_CONTINUATION_SHEET:
        message = f"continuation sheet must be >= {MIN_CONTINUATION_SHEET}, got {sheet}"
        raise ValueError(message)
    return f"Рисунок {number}, лист {sheet}"


def has_layout_page_breaks(doc: DocxDocument) -> bool:
    """Return whether the package already carries Word layout page breaks.

    Fresh builds do not: without those markers (or an equivalent layout
    report) the builder cannot know where a figure was cut across pages.
    """
    marker = qn("w:lastRenderedPageBreak")
    return next(doc.element.iter(marker), None) is not None


def apply_figure_sheet_labels(
    doc: DocxDocument,
    breaks: Sequence[FigureSheetBreak],
) -> int:
    """Insert «Рисунок N, лист k» only for supplied multi-page tails.

    Sheet indexes below 2 are ignored so a single-page figure never receives
    a continuation label. The first-page full caption is left untouched.
    When the document already has styled figure captions, ``number`` must
    match one of them (including appendix forms such as ``А.1``).
    """
    known: set[str] = set()
    for paragraph in doc.paragraphs:
        if style_name(paragraph) != IMAGE_CAPTION or not paragraph.text.strip():
            continue
        number = figure_number(paragraph.text)
        if number is not None:
            known.add(number)
    return sum(int(sheet_break.place(known)) for sheet_break in breaks)


def _insert_continuation(anchor: Paragraph, text: str) -> None:
    sibling = anchor._p
    paragraph = sibling.makeelement(qn("w:p"), {})
    props = sibling.makeelement(qn("w:pPr"), {})
    node = sibling.makeelement(qn("w:pStyle"), {})
    node.set(qn("w:val"), IMAGE_CAPTION)
    props.append(node)
    paragraph.append(props)
    run = sibling.makeelement(qn("w:r"), {})
    node = sibling.makeelement(qn("w:t"), {})
    node.text = text
    run.append(node)
    paragraph.append(run)
    sibling.addnext(paragraph)
