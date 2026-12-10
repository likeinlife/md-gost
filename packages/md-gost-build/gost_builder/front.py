"""Title, assignment, and annotation that precede a VKR table of contents."""

from enum import StrEnum
from pathlib import Path
from typing import Any, NoReturn

from gost_builder.errors import BuildError
from gost_builder.profile import WorkType

MANIFEST = "book.toml"
FRONT = "front"
DOCX = ".docx"
MARKDOWN = ".md"
NAMED_ITEM_DEPTH = 3
VKR_TYPES = (WorkType.VKR_BACHELOR, WorkType.VKR_OTHER)


class Role(StrEnum):
    """A sheet that book.toml places before the table of contents."""

    TITLE = "title"
    ASSIGNMENT = "assignment"
    ANNOTATION = "annotation"


class Front:
    """The three chapter paths, in sheet order."""

    def __init__(self, title: str, assignment: str, annotation: str) -> None:
        """Store the role paths."""
        self.title = title
        self.assignment = assignment
        self.annotation = annotation

    def paths(self) -> tuple[str, str, str]:
        """Return title, assignment, and annotation in that order."""
        return (self.title, self.assignment, self.annotation)


def read_front(
    config: dict[str, Any],
    work_type: WorkType | None,
    chapters: list[str],
) -> Front | None:
    """Read `[front]` for a VKR and reject any other use of it."""
    raw = config.get(FRONT)
    if work_type is None or work_type not in VKR_TYPES:
        if raw is None:
            return None
        allowed = ", ".join(kind.value for kind in VKR_TYPES)
        _fail(f"{MANIFEST}: `{FRONT}` applies only to `work_type` {allowed}")
    if raw is None:
        _fail(f'{MANIFEST}: `{FRONT}` is required when `work_type` is "{work_type.value}"')
    if config.get("toc", True) is not True:
        _fail(f"{MANIFEST}: `toc` must stay enabled for a VKR")
    frame = config.get("frame")
    if frame is not True and not isinstance(frame, dict):
        _fail(f"{MANIFEST}: `[frame]` is required for a VKR")
    front = _front(raw)
    _check_order(chapters, front)
    return front


def _fail(text: str) -> NoReturn:
    raise BuildError(text)


def _front(raw: object) -> Front:
    if not isinstance(raw, dict):
        _fail(f"{MANIFEST}: `{FRONT}` must be a table")
    unknown = sorted(set(raw) - {role.value for role in Role})
    if unknown:
        names = ", ".join(str(key) for key in unknown)
        _fail(f"{MANIFEST}: unknown `{FRONT}` key {names}")
    paths = [_chapter(raw, role) for role in Role]
    front = Front(*paths)
    if len(set(front.paths())) != len(Role):
        _fail(f"{MANIFEST}: `{FRONT}` paths must be distinct")
    return front


def _chapter(raw: dict[str, object], role: Role) -> str:
    name = raw.get(role.value)
    if not isinstance(name, str) or not name:
        _fail(f"{MANIFEST}: `{FRONT}.{role.value}` must be a chapter path")
    suffix = Path(name).suffix.lower()
    allowed = {DOCX, MARKDOWN} if role is Role.ANNOTATION else {DOCX}
    if suffix not in allowed:
        expected = " or ".join(sorted(allowed))
        _fail(
            f"{MANIFEST}: `{FRONT}.{role.value}` must be a {expected} chapter, got {name!r}",
        )
    return name


def _check_order(chapters: list[str], front: Front) -> None:
    expected = list(front.paths())
    if chapters[: len(expected)] != expected:
        _fail(
            f"{MANIFEST}: `{FRONT}` chapters must start with title, assignment, "
            "annotation, in that order",
        )
    rest = chapters[len(expected) :]
    if any(Path(name).suffix.lower() == MARKDOWN for name in rest):
        return
    _fail(f"{MANIFEST}: a VKR needs a Markdown chapter after `{FRONT}.{Role.ANNOTATION}`")
