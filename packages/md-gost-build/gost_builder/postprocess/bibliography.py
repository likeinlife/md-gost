"""Bibliography list indent, marker, and alignment."""

from typing import Any

from docx.document import Document as DocxDocument
from docx.text.paragraph import Paragraph

from gost_builder.ooxml import WORD_TAG_PREFIX
from gost_builder.postprocess.numbering import set_marker_indent
from gost_builder.postprocess.styles import style_name

BIB_STYLE = "GOSTBibliography"
PERIOD_MARKER = "%1."


def fix_bibliography(doc: DocxDocument) -> None:
    """Hanging indent under the entry text; period marker; no justify stretch.

    DSTU § 5.10 asks for an arabic number with a period at the paragraph indent
    and does not forbid a hanging wrap. Justify plus a section break on the last
    entry stretches the final line, so alignment is left.
    """
    num_ids: set[str] = set()
    for paragraph in doc.paragraphs:
        if style_name(paragraph) != BIB_STYLE:
            continue
        _format_entry(paragraph)
        num_ids.update(_paragraph_num_ids(paragraph))
    _use_period_markers(doc, num_ids)


def _format_entry(paragraph: Paragraph) -> None:
    properties = paragraph._p.get_or_add_pPr()
    set_marker_indent(properties)
    alignment = properties.find(f"{WORD_TAG_PREFIX}jc")
    if alignment is None:
        alignment = properties.makeelement(f"{WORD_TAG_PREFIX}jc", {})
        properties.append(alignment)
    alignment.set(f"{WORD_TAG_PREFIX}val", "left")


def _paragraph_num_ids(paragraph: Paragraph) -> set[str]:
    properties = paragraph._p.find(f"{WORD_TAG_PREFIX}pPr")
    if properties is None:
        return set()
    num_id = properties.find(f"{WORD_TAG_PREFIX}numPr/{WORD_TAG_PREFIX}numId")
    if num_id is None:
        return set()
    marker_id = num_id.get(f"{WORD_TAG_PREFIX}val")
    return set() if marker_id is None else {marker_id}


def _use_period_markers(doc: DocxDocument, num_ids: set[str]) -> None:
    if not num_ids:
        return
    try:
        numbering = doc.part.numbering_part.element
    except Exception:  # noqa: BLE001 — numbering part may be absent
        return
    abstracts = _abstracts_for(numbering, num_ids)
    for abstract in abstracts:
        for level in abstract.findall(f"{WORD_TAG_PREFIX}lvl"):
            _set_period_marker(level)


def _abstracts_for(numbering: Any, num_ids: set[str]) -> list[Any]:
    wanted: set[str] = set()
    for num in numbering.findall(f"{WORD_TAG_PREFIX}num"):
        if num.get(f"{WORD_TAG_PREFIX}numId") not in num_ids:
            continue
        abstract = num.find(f"{WORD_TAG_PREFIX}abstractNumId")
        if abstract is not None:
            abstract_id = abstract.get(f"{WORD_TAG_PREFIX}val")
            if abstract_id is not None:
                wanted.add(abstract_id)
    return [
        abstract
        for abstract in numbering.findall(f"{WORD_TAG_PREFIX}abstractNum")
        if abstract.get(f"{WORD_TAG_PREFIX}abstractNumId") in wanted
    ]


def _set_period_marker(level: Any) -> None:
    numfmt = level.find(f"{WORD_TAG_PREFIX}numFmt")
    kind = None if numfmt is None else numfmt.get(f"{WORD_TAG_PREFIX}val")
    if kind != "decimal":
        return
    marker = level.find(f"{WORD_TAG_PREFIX}lvlText")
    if marker is None:
        marker = level.makeelement(f"{WORD_TAG_PREFIX}lvlText", {})
        level.append(marker)
    marker.set(f"{WORD_TAG_PREFIX}val", PERIOD_MARKER)
