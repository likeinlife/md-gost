"""Merge editable source documents into the completed Markdown package."""

from dataclasses import replace
from pathlib import Path

from docx import Document
from lxml.etree import _Element as Element
from lxml.etree import fromstring

from gost_builder.frame.archive import read_package, write_package
from gost_builder.frame.sections import word_tag
from gost_builder.inserts import compatibility, format_parts, opc, verify
from gost_builder.inserts.chapter import ChapterImporter, document_body
from gost_builder.inserts.identifiers import DocumentIds
from gost_builder.inserts.order import ChapterOrder
from gost_builder.inserts.sections import SectionHeaders, assemble


def _prepare_headers(output: Path) -> SectionHeaders:
    document = Document(str(output)) if output.exists() else Document()
    _, header = document.part.add_header_part()
    _, footer = document.part.add_footer_part()
    even_odd = document.settings.odd_and_even_pages_header_footer
    # Word has one document-wide switch. Each section gets its source's effective
    # odd/even references, including an explicit empty header/footer where needed.
    document.settings.odd_and_even_pages_header_footer = True
    document.save(str(output))
    return SectionHeaders(header, footer, host_even_odd=even_odd)


def _page_start(body: Element) -> int | None:
    sections = body.iter(word_tag("sectPr"))
    first = next(sections, None)
    if first is None:
        return None
    numbering = first.find(word_tag("pgNumType"))
    if numbering is None:
        return None
    start = numbering.get(word_tag("start"))
    return None if start is None else int(start)


def _assemble(host: dict[str, bytes], headers: SectionHeaders, order: ChapterOrder) -> None:
    document = fromstring(host[format_parts.DOCUMENT])
    body = document_body(document)
    importer = ChapterImporter(host, DocumentIds.from_document(document, host))
    bodies, parities = importer.load(order.sources)
    compatibility.preserve_prefixes(document, bodies)
    order.mark_edges(body)
    assemble(
        body,
        bodies,
        replace(headers, inserts_even_odd=parities),
        page_start=_page_start(body),
    )
    host[format_parts.DOCUMENT] = opc.xml_bytes(document)


def insert_documents(output: Path, order: ChapterOrder, *, hide_front: bool = False) -> None:
    """Join the completed Markdown package and the inserted documents in manifest order."""
    headers = _prepare_headers(output)
    host = read_package(output)
    _assemble(host, headers, order)
    verify.verify_relationships(host)
    write_package(output, host)
    if hide_front:
        verify.hide_front_page_numbers(output)
