"""Native Word footnote references and their shared document part."""

from docx.opc.constants import CONTENT_TYPE as CT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.parts.story import StoryPart
from docx.text.paragraph import Paragraph

from gost_builder.errors import BuildError
from gost_builder.reference.notes import FOOTNOTE_REFERENCE

_SEPARATORS = (
    '<w:footnote w:type="separator" w:id="-1">'
    "<w:p><w:r><w:separator/></w:r></w:p></w:footnote>"
    '<w:footnote w:type="continuationSeparator" w:id="0">'
    "<w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>"
)


def _notes(part: StoryPart) -> StoryPart:
    if part.content_type == CT.WML_FOOTNOTES:
        message = "Nested footnotes are not supported"
        raise BuildError(message)
    for rel in part.rels.values():
        if rel.reltype == RT.FOOTNOTES and isinstance(rel.target_part, StoryPart):
            return rel.target_part
    package = part.package
    if package is None:
        message = "Cannot add a footnote outside a DOCX package"
        raise ValueError(message)
    root = parse_xml(f"<w:footnotes {nsdecls('w')}>{_SEPARATORS}</w:footnotes>")
    notes = StoryPart(PackURI("/word/footnotes.xml"), CT.WML_FOOTNOTES, root, package)
    part.relate_to(notes, RT.FOOTNOTES)
    return notes


def footnote(paragraph: Paragraph) -> Paragraph:
    """Create a footnote paragraph with its own styles and relationships."""
    notes = _notes(paragraph.part)
    root = notes.element
    number = str(len(root) - 1)
    reference = OxmlElement("w:footnoteReference")
    reference.set(qn("w:id"), number)
    paragraph.add_run(style=FOOTNOTE_REFERENCE)._r.append(reference)
    note = parse_xml(
        f'<w:footnote {nsdecls("w")} w:id="{number}"><w:p>'
        '<w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr>'
        '<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r>'
        "</w:p></w:footnote>",
    )
    root.append(note)
    return Paragraph(note[0], notes)
