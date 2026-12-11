"""Keep headings and captions with the document objects they introduce."""

from docx.document import Document as DocxDocument
from docx.text.paragraph import Paragraph

from gost_builder.postprocess.image_paths import drop_machine_paths
from gost_builder.postprocess.images import center_images, fit_images, has_picture
from gost_builder.postprocess.sections import format_sections
from gost_builder.postprocess.structural_headings import format_dstu_headings
from gost_builder.postprocess.styles import style_name
from gost_builder.profile import Profile, WorkType
from gost_builder.reference.captions import FIGURE_LEGEND


def keep_captions_with_their_object(doc: DocxDocument) -> None:
    """Never let a page break fall between an object and its caption.

    Word breaks a page between any two paragraphs, so «Рисунок N – …» easily
    ends up alone at the top of the next page while the picture stays on the
    previous one. Two paragraph properties fix that:

      * `w:keepNext` on the picture — it is held together with the paragraph
        that follows, which is its caption or a figure legend;
      * `w:keepLines` on the caption itself — a caption that wraps to two lines
        is not split between pages.

    A table caption sits *above* its table, so it is the caption that carries
    `keepNext`. The figure caption does not: nothing needs to be glued to the
    text that comes after it.

    The pair always fits: `fit_images` scales a picture down to the text area
    minus `CAPTION_ALLOWANCE`, so Word never has to break the two apart.
    That is the DSTU figure baseline: one full caption, no invented
    «Рисунок N, лист k» until pagination is known (see
    `figure_continuation`).
    """
    paragraphs = doc.paragraphs
    for index, para in enumerate(paragraphs):
        style = style_name(para)
        if style == "GOSTImageCaption":
            para.paragraph_format.keep_together = True
            _keep_figure_block(paragraphs, index)
        elif style == FIGURE_LEGEND:
            para.paragraph_format.keep_together = True
            para.paragraph_format.keep_with_next = True
        elif style in ("GOSTTableCaption", "GOSTListingCaption"):
            # Подпись стоит над объектом, поэтому держать за следующий абзац
            # нужно её саму.
            para.paragraph_format.keep_together = True
            para.paragraph_format.keep_with_next = True


def _keep_figure_block(paragraphs: list[Paragraph], caption_index: int) -> None:
    index = caption_index - 1
    while index >= 0 and style_name(paragraphs[index]) == FIGURE_LEGEND:
        paragraphs[index].paragraph_format.keep_with_next = True
        index -= 1
    if index >= 0 and has_picture(paragraphs[index]):
        paragraphs[index].paragraph_format.keep_with_next = True


def apply_layout(
    doc: DocxDocument,
    *,
    page_break: bool,
    profile: Profile | None = None,
    work_type: WorkType | None = None,
) -> None:
    """Apply layout."""
    keep_captions_with_their_object(doc)
    format_sections(doc, page_break=page_break)
    format_dstu_headings(
        doc,
        profile=profile,
        work_type=work_type,
        page_break=page_break,
    )
    center_images(doc)
    drop_machine_paths(doc)
    fit_images(doc)
