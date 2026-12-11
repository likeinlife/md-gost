"""Place marked figure legends between the image and its caption."""

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from lxml.etree import _Element as Element

from gost_builder.ooxml import WORD_TAG_PREFIX
from gost_builder.postprocess.styles import style_name
from gost_builder.profile import Profile
from gost_builder.reference.captions import FIGURE_LEGEND

IMAGE_CAPTION = "GOSTImageCaption"


def place_figure_legends(doc: DocxDocument, *, profile: Profile | None) -> None:
    """Move legends that follow a caption to sit between the picture and it."""
    if profile is not Profile.DSTU:
        return
    body = doc.element.body
    for child in list(body.iterchildren(f"{WORD_TAG_PREFIX}p")):
        paragraph = Paragraph(child, doc)
        if style_name(paragraph) != IMAGE_CAPTION:
            continue
        legends = _following_legends(child, doc)
        if not legends:
            continue
        _insert_before_caption(child, legends)


def _following_legends(caption: Element, doc: DocxDocument) -> list[Element]:
    legends: list[Element] = []
    sibling = caption.getnext()
    while sibling is not None and sibling.tag == qn("w:p"):
        paragraph = Paragraph(sibling, doc)
        if style_name(paragraph) != FIGURE_LEGEND:
            break
        legends.append(sibling)
        sibling = sibling.getnext()
    return legends


def _insert_before_caption(caption: Element, legends: list[Element]) -> None:
    parent = caption.getparent()
    if parent is None:
        return
    for legend in legends:
        parent.remove(legend)
        caption.addprevious(legend)
