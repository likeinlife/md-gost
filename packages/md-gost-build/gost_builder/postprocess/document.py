"""Run the OOXML formatting passes on the generated document."""

import sys
from pathlib import Path

from docx import Document, document
from gost_core.profile import Profile, WorkType

from gost_builder.postprocess import spacing, styles
from gost_builder.postprocess.caption_checks import check_table_captions
from gost_builder.postprocess.dashes import replace_emdash
from gost_builder.postprocess.layout import apply_layout
from gost_builder.postprocess.numbering import fix_numbering
from gost_builder.postprocess.paragraphs import fix_paragraphs
from gost_builder.postprocess.tables.formatting import fix_table_borders
from gost_builder.postprocess.tables.formulas import format_formula_tables


def _apply_content_passes(doc: document.Document, *, profile: Profile | None) -> None:
    replace_emdash(doc)
    fix_paragraphs(doc)
    fix_table_borders(doc, profile=profile)
    format_formula_tables(doc)
    check_table_captions(doc)
    spacing.finish_tables(doc, profile=profile)
    spacing.blank_lines_around_formulas(doc)
    spacing.blank_line_after_code(doc)
    spacing.blank_line_after_image_captions(doc)


def postprocess(
    path: Path,
    *,
    page_break_before_h1: bool = True,
    profile: Profile | None = None,
    work_type: WorkType | None = None,
) -> None:
    """Apply the document formatting passes to the generated file in place."""
    doc = Document(str(path))
    format_document(
        doc,
        page_break_before_h1=page_break_before_h1,
        profile=profile,
        work_type=work_type,
    )
    doc.save(str(path))
    sys.stdout.write(f"postprocess done: {path}\n")


def format_document(
    doc: document.Document,
    *,
    page_break_before_h1: bool,
    profile: Profile | None,
    work_type: WorkType | None,
) -> None:
    """Format the live document before its first serialization."""
    try:
        fix_numbering(doc, profile=profile)
    except Exception as error:  # noqa: BLE001 — numbering part may be absent
        sys.stdout.write(f"WARN numbering: {error}\n")
    with styles.cached_style_names():
        _apply_content_passes(doc, profile=profile)
        apply_layout(
            doc,
            page_break=page_break_before_h1,
            profile=profile,
            work_type=work_type,
        )
