"""Generate the editor schema for book.toml from the manifest configuration."""

import json
from dataclasses import MISSING, fields
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from gost_core.profile import Profile, Setting, WorkType

from gost_builder.frame.settings import DEFAULTS, SHEETS
from gost_builder.front import FRONT, VKR_TYPES, Role
from gost_builder.manifest import MAX_TOC_DEPTH, MIN_TOC_DEPTH, PAGE_NUMBER_PATTERN, Manifest
from gost_builder.object_numbering import OPTION, ObjectNumbering

TYPE = "type"
STRING = "string"
DESC = "description"
PROPS = "properties"
NEED = "required"
WHEN = "if"
THEN = "then"
SCALAR_TYPES: MappingProxyType[Any, str] = MappingProxyType({str: STRING, bool: "boolean"})
SCHEMA_PATH = Path(__file__).resolve().parent / "book.schema.json"


def make_schema() -> dict[str, Any]:
    """Describe supported manifest fields and their actual defaults."""
    properties: dict[str, Any] = {}
    required = []
    for manifest_field in fields(Manifest):
        if DESC not in manifest_field.metadata:
            continue
        name = manifest_field.name
        schema = {
            DESC: manifest_field.metadata[DESC],
            **_field_schema(name, manifest_field.type),
        }
        if manifest_field.default is MISSING:
            required.append(name)
        elif manifest_field.default is not None:
            schema["default"] = manifest_field.default
        properties[name] = schema
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Манифест book.toml",
        DESC: "Настройки сборки документа md-to-gost.",
        TYPE: "object",
        PROPS: properties,
        NEED: required,
        "additionalProperties": False,
        "allOf": _profile_rules(),
    }


def _field_schema(name: str, annotation: type | str) -> dict[str, Any]:
    choice = _named_choice(name)
    if choice is not None:
        return choice
    if name == "output":
        return {TYPE: STRING, "pattern": r"^.+\.[dD][oO][cC][xX]$"}
    if name == FRONT:
        descriptions = {
            Role.TITLE: "Файл титульного листа, .docx.",
            Role.ASSIGNMENT: "Файл бланка задания, .docx.",
            Role.ANNOTATION: "Файл аннотации, .md или .docx.",
        }
        properties = {role.value: {TYPE: STRING, DESC: descriptions[role]} for role in Role}
        return {
            TYPE: "object",
            PROPS: properties,
            NEED: [role.value for role in Role],
            "additionalProperties": False,
        }
    layout = _layout_schema(name)
    if layout is not None:
        return layout
    return {TYPE: SCALAR_TYPES[annotation]}


def _named_choice(name: str) -> dict[str, Any] | None:
    choices: MappingProxyType[str, type[StrEnum]] = MappingProxyType(
        {
            Setting.PROFILE.value: Profile,
            Setting.WORK_TYPE.value: WorkType,
            OPTION: ObjectNumbering,
        },
    )
    kind = choices.get(name)
    return None if kind is None else _choice_schema(kind)


def _choice_schema(kind: type[StrEnum]) -> dict[str, Any]:
    return {TYPE: STRING, "enum": [member.value for member in kind]}


def _layout_schema(name: str) -> dict[str, Any] | None:
    if name == "chapters":
        return {TYPE: "array", "items": {TYPE: STRING}, "minItems": 1}
    if name == "frame":
        return {"oneOf": [{TYPE: "boolean"}, _frame_schema()]}
    if name == "page_numbers":
        return {"oneOf": [{TYPE: "boolean"}, {TYPE: STRING, "pattern": PAGE_NUMBER_PATTERN}]}
    if name == "toc_depth":
        return {TYPE: "integer", "minimum": MIN_TOC_DEPTH, "maximum": MAX_TOC_DEPTH}
    return None


def _profile_rules() -> list[dict[str, Any]]:
    profile = Setting.PROFILE.value
    work = Setting.WORK_TYPE.value
    need_profile = {NEED: [profile]}
    vkr = {
        PROPS: {work: {"enum": [kind.value for kind in VKR_TYPES]}},
        NEED: [work],
    }
    return [
        {
            WHEN: {PROPS: {profile: {"const": Profile.DSTU.value}}, **need_profile},
            THEN: {NEED: [work]},
        },
        {WHEN: {NEED: [work]}, THEN: need_profile},
        {WHEN: vkr, THEN: {NEED: [FRONT]}},
        {WHEN: {NEED: [FRONT]}, THEN: vkr},
        {
            WHEN: {
                PROPS: {OPTION: {"const": ObjectNumbering.SECTION.value}},
                NEED: [OPTION],
            },
            THEN: {PROPS: {profile: {"const": Profile.DSTU.value}}, **need_profile},
        },
    ]


def _frame_schema() -> dict[str, Any]:
    properties: dict[str, Any] = {}
    for name, default in DEFAULTS.items():
        properties[name] = {TYPE: [STRING, "integer"], "default": default}
    properties[SHEETS] = {
        TYPE: [STRING, "integer"],
        DESC: "Задаёт «Листов» вручную. По умолчанию Word считает все страницы (NUMPAGES).",
    }
    return {TYPE: "object", PROPS: properties, "additionalProperties": False}


if __name__ == "__main__":
    SCHEMA_PATH.write_text(
        f"{json.dumps(make_schema(), ensure_ascii=False, indent=2)}\n",
        encoding="utf-8",
    )
