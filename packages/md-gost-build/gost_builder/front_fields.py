"""Remove PAGE fields from a header, footer, or document fragment."""

import posixpath

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.opc import xml_bytes

PAGE = "PAGE"


def strip_page_fields(root: Element) -> None:
    """Delete simple and complex PAGE fields, leaving the other text."""
    _simple(root)
    for paragraph in root.iter(word_tag("p")):
        _complex(paragraph)


def strip_part(
    rel_id: str,
    targets: dict[str, str],
    parts: dict[str, bytes],
) -> None:
    """Delete PAGE fields in one header or footer part."""
    target = targets.get(rel_id)
    if target is None:
        return
    name = _part_name(target)
    part = parts.get(name)
    if part is None:
        return
    root = etree.fromstring(part)
    strip_page_fields(root)
    parts[name] = xml_bytes(root)


def _part_name(target: str) -> str:
    if target.startswith("/"):
        return posixpath.normpath(target.lstrip("/"))
    relative = posixpath.join("word", target)
    return posixpath.normpath(relative)


def _simple(root: Element) -> None:
    for field in list(root.iter(word_tag("fldSimple"))):
        instruction = field.get(word_tag("instr")) or ""
        if PAGE not in instruction.split():
            continue
        parent = field.getparent()
        if parent is not None:
            parent.remove(field)


def _complex(paragraph: Element) -> None:
    current: list[Element] = []
    instruction = ""
    for run in paragraph:
        current, instruction = _take(paragraph, current, instruction, run)


def _take(
    paragraph: Element,
    current: list[Element],
    instruction: str,
    run: Element,
) -> tuple[list[Element], str]:
    if run.tag != word_tag("r"):
        return current, instruction
    marker = _marker(run)
    if marker == "begin":
        return [run], ""
    if not current:
        return current, instruction
    current.append(run)
    pieces = [node.text or "" for node in run.iter(word_tag("instrText"))]
    extra = "".join(pieces)
    instruction = f"{instruction}{extra}"
    if marker == "end" and PAGE in instruction.split():
        for stored in current:
            paragraph.remove(stored)
        return [], ""
    return current, instruction


def _marker(run: Element) -> str:
    char = run.find(word_tag("fldChar"))
    if char is None:
        return ""
    return char.get(word_tag("fldCharType")) or ""
