"""Verify that two editable source documents can reuse the same bookmark and drawing IDs."""

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.identifiers import (
    BOOKMARK,
    DRAWING,
    NAME,
    WORD_ID,
    ChapterIds,
    DocumentIds,
)
from gost_builder.ooxml import WORD_NAMESPACE

SOURCE = f"""<w:body xmlns:w="{WORD_NAMESPACE}"><w:p>
      <w:bookmarkStart w:id="0" w:name="Title"/><w:bookmarkEnd w:id="0"/>
      <w:hyperlink w:anchor="Title"/><w:fldSimple w:instr="PAGEREF Title"/>
      <w:r><w:fldChar w:fldCharType="begin"/></w:r>
      <w:r><w:instrText>REF Ti</w:instrText></w:r><w:r><w:instrText>tle</w:instrText></w:r>
      <w:r><w:fldChar w:fldCharType="end"/></w:r>
    </w:p></w:body>"""


def test_rebase_bookmarks_and_drawings() -> None:
    root = etree.fromstring(SOURCE)
    drawing = etree.SubElement(root, DRAWING, id="0")
    identifiers = ChapterIds(DocumentIds.from_document(root, {}), str)
    identifiers.apply(root)
    bookmark = next(root.iter(BOOKMARK))
    name = bookmark.attrib[NAME]
    assert name != "Title"
    assert _attr(root, "hyperlink", "anchor") == name
    assert _attr(root, "bookmarkEnd", "id") == bookmark.attrib[WORD_ID]
    assert drawing.attrib["id"] != "0"
    _check_fields(root, name)


def _attr(root: Element, tag: str, attribute: str) -> str:
    node = next(root.iter(word_tag(tag)))
    return node.attrib[word_tag(attribute)]


def _check_fields(root: Element, name: str) -> None:
    assert _attr(root, "fldSimple", "instr") == f"PAGEREF {name}"
    assert next(root.iter(word_tag("instrText"))).text == f"REF {name}"
