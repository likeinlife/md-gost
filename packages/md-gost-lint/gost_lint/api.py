"""Run Markdown rules on an already parsed work."""

from pathlib import Path

from gost_core import Work

from gost_lint.config import Chain
from gost_lint.file_cache import FileCache
from gost_lint.report import Issue, write_report
from gost_lint.rules.registry import load_all as load_rules
from gost_lint.runner import RuleRun, RuleRunner


def lint_work(work: Work, root: Path, *, cache: FileCache | None = None) -> list[Issue]:
    """Apply the default rules and the configuration cascade to this snapshot."""
    config = Chain(root)
    request = RuleRun([work], load_rules(), config, root, cache=cache)
    return RuleRunner(request).run()


def check(work: Work, root: Path) -> int:
    """Print a plain text report and return a nonzero status on errors."""
    return write_report(lint_work(work, root))
