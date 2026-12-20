"""Mechanical md-lint repairs shared by the CLI and language server."""

from collections.abc import Collection
from pathlib import Path

from gost_core.markdown.document import Document, FormatScope
from gost_core.work import Profile, Work

from gost_lint.changes import Change, selected_documents, write_files
from gost_lint.config import Chain
from gost_lint.repairs import NEWLINE, Repair, applicable_repairs
from gost_lint.rules.numbering import heading_repairs
from gost_lint.rules.registry import load_all as load_rules
from gost_lint.spacing import WHITESPACE_RULES, spaces
from gost_lint.typography import HYPHEN, QUOTES, typography_repairs
from gost_lint.unit_space import UNIT_SPACE, unit_repairs

NUMBER_DOT = "STRUCT008"
STRUCTURAL_NUMBER = "STRUCT009"
FIXABLE = (NUMBER_DOT, STRUCTURAL_NUMBER, HYPHEN, QUOTES, UNIT_SPACE, *WHITESPACE_RULES)


def repairs(
    document: Document,
    rules: Collection[str] = FIXABLE,
    scope: FormatScope | None = None,
) -> list[Repair]:
    """Handle repairs."""
    if not rules:
        return []
    scope = scope or document.format_scope
    changes = [entry for entry in spaces(document, scope) if entry.rule in rules]
    changes.extend(
        entry
        for entry in heading_repairs(document)
        if entry.rule in rules and scope.editable(entry.line, entry.start, entry.end)
    )
    changes.extend(typography_repairs(document, rules))
    if UNIT_SPACE in rules:
        changes.extend(unit_repairs(document))
    return changes


def enabled_rules(config: Chain, path: Path, selected: Collection[str] = FIXABLE) -> set[str]:
    """Handle enabled rules."""
    if config.is_skipped(path):
        return set()
    known = load_rules()
    wanted = set(FIXABLE).intersection(selected)
    return {key for key in wanted if config.level_for(known[key], path) != "off"}


def autofix(
    text: str,
    rules: Collection[str] = FIXABLE,
    profile: Profile | None = None,
) -> str:
    """Apply safe source edits, retaining original CR, LF or CRLF separators."""
    document = Document.from_text(Path("chapter.md"), Path(), text)
    document.profile = profile
    return _fixed_text(document, rules)


def _fixed_text(document: Document, rules: Collection[str]) -> str:
    parts = NEWLINE.split(document.text)
    for edit in reversed(applicable_repairs(repairs(document, rules))):
        index = 2 * edit.line
        parts[index] = edit.replace(parts[index])
    return "".join(parts)


def apply_fixes(works: list[Work], config: Chain, selected: Collection[str]) -> list[str]:
    """Prepare repairs for every selected chapter before publishing any of them."""
    changes: list[Change] = []
    for doc in selected_documents(works):
        rules = enabled_rules(config, doc.path, selected)
        if rules:
            fixed = _fixed_text(doc, rules)
            if fixed != doc.text:
                changes.append(Change.for_document(doc, fixed))
    if changes:
        for work in works:
            config.validate_work(work)
        write_files(changes)
    return [change.rel for change in changes]
