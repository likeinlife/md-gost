"""Preserve lexical namespace references when moving Word's alternate content."""

from itertools import count

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError

_MCE = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
_INHERITED = tuple(
    f"{_MCE}{name}"
    for name in (
        "Ignorable",
        "MustUnderstand",
        "PreserveAttributes",
        "PreserveElements",
        "ProcessContent",
    )
)
_CHOICE = f"{_MCE}Choice"
_REQUIRES = "Requires"
_QNAME_LISTS = frozenset(
    (f"{_MCE}PreserveAttributes", f"{_MCE}PreserveElements", f"{_MCE}ProcessContent"),
)


class _Prefixes:
    """Allocate prefix aliases unique across host and donor scopes."""

    def __init__(self, roots: list[Element]) -> None:
        self.occupied: set[str] = set()
        for root in roots:
            for node in root.iter():
                self.occupied.update(filter(None, node.nsmap))
        self.bindings: dict[str, str] = {}
        self._names = (f"gostMC{serial}" for serial in count(1))

    def translate(self, raw: str, node: Element, attribute: str) -> str:
        tokens = (self._rename(token, node, attribute) for token in raw.split())
        return " ".join(tokens)

    def install(self, document: Element) -> None:
        if self.bindings:
            declarations = {prefix: uri for uri, prefix in self.bindings.items()}
            keep = self.occupied.union(declarations)
            etree.cleanup_namespaces(document, top_nsmap=declarations, keep_ns_prefixes=list(keep))

    def _rename(self, token: str, node: Element, attribute: str) -> str:
        prefix, separator, local = token.partition(":")
        if not separator and attribute in _QNAME_LISTS:
            namespace = node.nsmap.get(None)
            if not namespace:
                return token
            separator, local = ":", token
        else:
            namespace = node.nsmap.get(prefix)
        if not namespace:
            message = f"Префикс {prefix!r} в атрибуте совместимости DOCX не определён."
            raise BuildError(message)
        if namespace not in self.bindings:
            self.bindings[namespace] = next(
                name for name in self._names if name not in self.occupied
            )
        return f"{self.bindings[namespace]}{separator}{local}"


def _attributes(node: Element, prefixes: _Prefixes) -> dict[str, str]:
    attributes = (*_INHERITED, _REQUIRES) if node.tag == _CHOICE else _INHERITED
    rewritten: dict[str, str] = {}
    for key in attributes:
        raw = node.get(key)
        if raw is not None:
            rewritten[key] = prefixes.translate(raw, node, key)
    return rewritten


def _inherit(child: Element, inherited: dict[str, str]) -> None:
    for key, tokens in inherited.items():
        combined = f"{tokens} {child.get(key, '')}".split()
        child.set(key, " ".join(dict.fromkeys(combined)))


def _inherited(body: Element, prefixes: _Prefixes) -> dict[str, str]:
    inherited: dict[str, str] = {}
    for ancestor in (*reversed(list(body.iterancestors())), body):
        for key, tokens in _attributes(ancestor, prefixes).items():
            previous = inherited.get(key, "")
            inherited[key] = f"{previous} {tokens}".strip()
    return inherited


def _prepare(body: Element, prefixes: _Prefixes) -> None:
    inherited = _inherited(body, prefixes)
    for child in body:
        for node in child.iter():
            node.attrib.update(_attributes(node, prefixes))
        _inherit(child, inherited)


def preserve_prefixes(document: Element, bodies: list[Element]) -> None:
    """Keep MC prefix lists and QNames valid after lxml reconciles namespaces."""
    prefixes = _Prefixes([document, *bodies])
    for body in bodies:
        _prepare(body, prefixes)
    prefixes.install(document)
