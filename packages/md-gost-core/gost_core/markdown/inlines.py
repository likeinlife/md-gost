"""Inline syntax shared by diagnostics, editor navigation and the Word writer."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, replace

from gost_core.markdown.syntax import REF_KEY

TOKEN = re.compile(
    r"(?P<escape>\\[\\`*_$[\]{}|])"
    r"|(?P<comment><!--.*?-->)"
    r"|(?P<code>(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`))"
    r"|(?P<math>(?<!\$)\$(?![\s$])(?:\\.|[^$\\])*?(?<!\s)\$(?!\$))"
    r"|(?P<link>\[(?P<label>[^\]\n]+)\]\((?P<target>[^)\n]+)\))"
    r"|(?P<note>\[\^[^\]\n]+\]|\^\[(?:[^\[\]]|\[[^\[\]]*\])+\])"
    r"|(?P<cite>\[@(?:fig|tbl|bib|eq|lst):[^\]]*\])"
    r"|(?P<strong>\*\*(?=\S).+?(?<!\s)\*\*)"
    r"|(?P<emph>(?<!\*)\*(?![\s*]).+?(?<!\s)\*(?!\*))"
    r"|(?P<break> {2,}\n[ \t]*|\n[ \t]*)",
    re.DOTALL,
)


@dataclass(frozen=True)
class Inline:
    """Offsets are half-open Python code point ranges within the parent block."""

    kind: str
    text: str
    start: int
    end: int
    children: tuple["Inline", ...] = ()
    target: str = ""

    def walk(self, kind: str) -> Iterator["Inline"]:
        """Visit nodes of one kind in reading order, including nested markup."""
        if self.kind == kind:
            yield self
        for child in self.children:
            yield from child.walk(kind)


def _citation_keys(raw: str, start: int) -> tuple[Inline, ...]:
    keys: list[Inline] = []
    for key in REF_KEY.finditer(raw):
        begin = start + key.start() + 1
        name = key[0][1:]
        keys.append(Inline("key", name, begin, begin + len(name)))
    return tuple(keys)


def _node(match: re.Match[str], offset: int) -> Inline:
    kind = match.lastgroup or "text"
    start = offset + match.start()
    end = offset + match.end()
    raw = match[0]
    if kind == "cite":
        return Inline(kind, raw, start, end, _citation_keys(raw, start))
    if kind == "note" and raw.startswith("^"):
        return _styled(kind, raw, start, end)
    if kind == "link":
        return Inline(kind, match["label"], start, end, target=match["target"])
    if kind in {"strong", "emph"}:
        return _styled(kind, raw, start, end)
    return Inline(kind, _literal(kind, raw, match["ticks"]), start, end)


def _styled(kind: str, raw: str, start: int, end: int) -> Inline:
    width = 1 if kind == "emph" else 2
    stop = -1 if kind == "note" else -width
    body = raw[width:stop]
    return Inline(kind, body, start, end, parse_inlines(body, start + width))


def _literal(kind: str, raw: str, ticks: str | None) -> str:
    if ticks:
        width = len(ticks)
        return raw[width:-width].replace("\n", " ")
    if kind == "escape":
        return raw[1:]
    if kind == "math":
        return raw[1:-1]
    return raw


def parse_inlines(text: str, offset: int = 0) -> tuple[Inline, ...]:
    """Preserve literal gaps and represent opaque spans as leaves."""
    nodes: list[Inline] = []
    cursor = 0
    for match in TOKEN.finditer(text):
        if cursor < match.start():
            nodes.append(
                Inline(
                    "text",
                    text[cursor : match.start()],
                    offset + cursor,
                    offset + match.start(),
                ),
            )
        nodes.append(_node(match, offset))
        cursor = match.end()
    if cursor < len(text):
        last = offset + len(text)
        tail = Inline("text", text[cursor:], offset + cursor, last)
        nodes.append(tail)
    return tuple(nodes)


def without_prefix(nodes: tuple[Inline, ...], size: int) -> tuple[Inline, ...]:
    """Trim an initial text label while preserving inline markup and source offsets."""
    first = nodes[0]
    if len(first.text) == size:
        return nodes[1:]
    text = first.text[size:]
    rest = replace(first, text=text, start=first.start + size)
    return (rest, *nodes[1:])
