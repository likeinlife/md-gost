"""Create a Word document and write navigation without running a converter."""

import re
from zlib import crc32

from docx.document import Document as DocxDocument
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.text.paragraph import Paragraph

_BOOKMARK_LENGTH = 40


def toc(doc: DocxDocument, depth: int) -> None:
    """Group the title and an updatable TOC field in Word's contents control."""
    control = parse_xml(
        f"<w:sdt {nsdecls('w')}><w:sdtPr><w:docPartObj>"
        '<w:docPartGallery w:val="Table of Contents"/><w:docPartUnique/>'
        "</w:docPartObj></w:sdtPr></w:sdt>",
    )
    body = OxmlElement("w:sdtContent")
    control.append(body)
    heading = doc.add_paragraph("Содержание", "TOC Heading")
    heading._p.addprevious(control)
    body.append(heading._p)
    field = doc.add_paragraph()
    _write_field(field, depth)
    body.append(field._p)


def _write_field(field: Paragraph, depth: int) -> None:
    run = field.add_run()
    run._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin" w:dirty="true"/>'))
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = rf'TOC \o "1-{depth}" \h \z \u'
    run._r.append(instruction)
    for kind in ("separate", "end"):
        run._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="{kind}"/>'))


def _anchor(identifier: str) -> str:
    """Map both ends to the same Word-safe name, even for a long Markdown ID."""
    if len(identifier) <= _BOOKMARK_LENGTH and identifier.replace("-", "_").isidentifier():
        return identifier
    stem = re.sub(r"\W", "_", identifier)
    fingerprint = crc32(identifier.encode())
    suffix = f"_{fingerprint}"
    prefix = f"b_{stem}"[: _BOOKMARK_LENGTH - len(suffix)]
    return f"{prefix}{suffix}"


def bookmark(paragraph: Paragraph, identifier: str) -> None:
    """Enclose the contents of a heading in a paired bookmark."""
    if not identifier:
        return
    existing = paragraph.part.element.xpath(".//w:bookmarkStart")
    number = str(len(existing) + 1)
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), number)
    start.set(qn("w:name"), _anchor(identifier))
    paragraph._p.insert(int(paragraph._p.pPr is not None), start)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), number)
    paragraph._p.append(end)


def link(paragraph: Paragraph, text: str, target: str) -> None:
    """Attach a styled label to a bookmark or an external relationship."""
    hyperlink = OxmlElement("w:hyperlink")
    if target.startswith("#"):
        hyperlink.set(qn("w:anchor"), _anchor(target[1:]))
    else:
        relationship = paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True)
        hyperlink.set(qn("r:id"), relationship)
    hyperlink.append(paragraph.add_run(text, "Hyperlink")._r)
    paragraph._p.append(hyperlink)
