"""Inspect a single DOCX package, optionally printing a CLI report."""

import sys
import zipfile
from importlib import import_module
from pathlib import Path
from xml.etree import ElementTree as ET

from gost_docx_lint.captions import caption_findings
from gost_docx_lint.images import image_findings
from gost_docx_lint.model import Finding
from gost_docx_lint.properties import style_names
from gost_docx_lint.tables import table_findings

READ_ERRORS = (OSError, KeyError, ET.ParseError, zipfile.BadZipFile)


def _style_names(payload: bytes) -> dict[str, str]:
    """Use the builder's XML engine when available, keeping standalone checks portable."""
    try:
        engine = import_module("lxml.etree")
    except ImportError:
        return style_names(ET.fromstring(payload))
    parser = engine.XMLParser(resolve_entities=False, no_network=True)
    try:
        root = engine.fromstring(payload, parser)
    except SyntaxError as exc:
        raise ET.ParseError(str(exc)) from exc
    return style_names(root)


def inspect_docx(path: Path) -> list[Finding]:
    """Read document.xml and report verifiable OOXML layout risks."""
    with zipfile.ZipFile(path) as package:
        root = ET.fromstring(package.read("word/document.xml"))
        names = _style_names(package.read("word/styles.xml"))
    return [
        *caption_findings(root, names),
        *table_findings(root, names),
        *image_findings(root),
    ]


def check(path: Path) -> int:
    """Print OOXML findings for one DOCX and return the process status."""
    if not path.is_file() or path.suffix.lower() != ".docx":
        sys.stderr.write(f"md-gost postlint: ожидается существующий .docx: {path}\n")
        return 2
    try:
        findings = inspect_docx(path)
    except READ_ERRORS as error:
        sys.stderr.write(f"md-gost postlint: не удалось прочитать OOXML {path}: {error}\n")
        return 2
    for finding in findings:
        sys.stdout.write(f"{path}: warning [{finding.code}] {finding.message}\n")
    if findings:
        sys.stdout.write(f"md-gost postlint: замечаний — {len(findings)}\n")
    else:
        sys.stdout.write("md-gost postlint: замечаний нет\n")
    return 0
