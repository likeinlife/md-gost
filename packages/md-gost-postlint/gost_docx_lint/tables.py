"""Check table row breaks, repeating headers and formula explanations."""

from xml.etree import ElementTree as ET

from gost_docx_lint.model import WORD, Finding

_ROWS_LISTED = 5
_START_BLOCK_DATA_ROWS = 2
_FORMULA = f'.//{WORD}tc/{WORD}p/{WORD}pPr/{WORD}pStyle[@{WORD}val="GOSTFormula"]'
_HEADER = f"{WORD}trPr/{WORD}tblHeader"


def table_findings(root: ET.Element) -> list[Finding]:
    """Check each formula or table in document order."""
    findings: list[Finding] = []
    for index, table in enumerate(root.findall(f".//{WORD}tbl"), start=1):
        rows = table.findall(f"{WORD}tr")
        if table.find(_FORMULA) is not None:
            if rows and not _row_keeps_next(rows[0]):
                message = f"формула в таблице {index} не удерживается с пояснением"
                findings.append(Finding("POST007", message))
            continue
        findings.extend(_split_findings(index, rows))
        findings.extend(_header_findings(index, rows))
        findings.extend(_start_block_findings(index, rows))
    return findings


def _row_keeps_next(row: ET.Element) -> bool:
    return all(
        paragraph.find(f"{WORD}pPr/{WORD}keepNext") is not None
        for paragraph in row.findall(f".//{WORD}tc/{WORD}p")
    )


def _split_findings(index: int, rows: list[ET.Element]) -> list[Finding]:
    splittable = _splittable_rows(rows)
    if not splittable:
        return []
    row_list = ", ".join(map(str, splittable[:_ROWS_LISTED]))
    suffix = "…" if len(splittable) > _ROWS_LISTED else ""
    message = f"таблица {index}: строки {row_list}{suffix} могут разрываться между страницами"
    return [Finding("POST001", message)]


def _splittable_rows(rows: list[ET.Element]) -> list[int]:
    splittable: list[int] = []
    for row_number, row in enumerate(rows, start=1):
        properties = row.find(f"{WORD}trPr")
        if properties is None or properties.find(f"{WORD}cantSplit") is None:
            splittable.append(row_number)
    return splittable


def _header_findings(index: int, rows: list[ET.Element]) -> list[Finding]:
    header_rows = [row for row in rows if row.find(_HEADER) is not None]
    findings: list[Finding] = []
    for row_number, row in enumerate(header_rows, start=1):
        if _row_keeps_next(row):
            continue
        message = (
            f"таблица {index}: строка шапки {row_number} не удерживается "
            "вместе со следующей строкой таблицы"
        )
        findings.append(Finding("POST004", message))
    return findings


def _start_block_findings(index: int, rows: list[ET.Element]) -> list[Finding]:
    first_data_index = _header_end(rows) + 1
    if first_data_index + _START_BLOCK_DATA_ROWS >= len(rows):
        return []
    first_rows = rows[first_data_index : first_data_index + _START_BLOCK_DATA_ROWS]
    if all(_row_keeps_next(row) for row in first_rows):
        return []
    message = f"таблица {index}: стартовый блок не удерживает первые три строки данных"
    return [Finding("POST008", message)]


def _header_end(rows: list[ET.Element]) -> int:
    header_end = 0
    for row_index, row in enumerate(rows):
        if row_index == 0 or row.find(_HEADER) is not None:
            header_end = row_index
            continue
        break
    return header_end
