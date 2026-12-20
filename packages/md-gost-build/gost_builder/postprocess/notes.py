"""DSTU note letter-spacing, table notes, and per-page footnote numbering."""

from docx.document import Document as DocxDocument

from gost_builder.postprocess.figure_legends import place_figure_legends
from gost_builder.postprocess.footnote_pages import restart_footnotes
from gost_builder.postprocess.note_labels import space_note_intros
from gost_builder.postprocess.table_notes import embed_table_notes
from gost_builder.profile import Profile


def format_dstu_notes(doc: DocxDocument, *, profile: Profile | None) -> None:
    """Apply DSTU note typography and place marked table notes inside tables."""
    restart_footnotes(doc, per_page=profile is Profile.DSTU)
    if profile is not Profile.DSTU:
        return
    embed_table_notes(doc)
    place_figure_legends(doc, profile=profile)
    space_note_intros(doc)
