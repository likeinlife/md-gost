"""Edit document XML to apply the GOST frame geometry and headers."""

from lxml.etree import _Element as Element

from gost_builder.frame.sections import configure_section, set_page_start
from gost_builder.ooxml import APPENDIX_HEADER_ID, RELATIONSHIPS_NAMESPACE, word_tag
from gost_builder.ooxml.sections import reorder_sectpr


def edit_document(tree: Element, ids: dict[str, str], page_start: int) -> None:
    """Set geometry and header links before adding appendix page numbers."""
    for index, section in enumerate(tree.findall(f".//{word_tag('sectPr')}")):
        if not _is_appendix(section):
            configure_section(section, ids, first=index == 0)
        if index == 0:
            set_page_start(section, page_start)
        reorder_sectpr(section)


def _is_appendix(section: Element) -> bool:
    identifier = f"{{{RELATIONSHIPS_NAMESPACE}}}id"
    refs = section.findall(word_tag("headerReference"))
    return any(header.get(identifier) == APPENDIX_HEADER_ID for header in refs)
