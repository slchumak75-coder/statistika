"""Экспорт и импорт товарного справочника в Excel."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from statistika.catalog import GROUPS, Catalog, CatalogError, RecognitionRule

_POINTS_SHEET = "Пункты PDF"
_RULES_SHEET = "Правила"
_SOURCE_SHEET = "Источник"
_POINTS_HEADERS = ("Номер пункта", "Описание")
_RULE_HEADERS = (
    "Группа", "Фраза", "В начале названия", "Исключение", "Дополнительные фразы",
    "Доп. фразы в начале", "Отключено", "Список явно пуст",
)


def _style_header(sheet, row: int, count: int) -> None:
    for column in range(1, count + 1):
        cell = sheet.cell(row, column)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="214060")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    sheet.freeze_panes = f"A{row + 1}"
    sheet.auto_filter.ref = f"A{row}:{sheet.cell(sheet.max_row, count).coordinate}"


def export_catalog_excel(catalog: Catalog, path: Path) -> None:
    workbook = Workbook()
    points = workbook.active
    points.title = _POINTS_SHEET
    points.append(_POINTS_HEADERS)
    for number, description in sorted(catalog.points.items()):
        points.append((number, description))
    _style_header(points, 1, len(_POINTS_HEADERS))
    points.column_dimensions["A"].width = 18
    points.column_dimensions["B"].width = 100
    for row in points.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")

    rules_sheet = workbook.create_sheet(_RULES_SHEET)
    rules_sheet.append(_RULE_HEADERS)
    for group in GROUPS:
        group_rules = catalog.recognition_rules(group)
        if not group_rules:
            # Пустой явный список не означает «вернуться к встроенным правилам».
            rules_sheet.append((group, "", False, False, "[]", "[]", False, True))
        for rule in group_rules:
            rules_sheet.append((
                group, rule.phrase, rule.at_start, rule.exclude,
                json.dumps(rule.also, ensure_ascii=False), json.dumps(rule.also_at_start, ensure_ascii=False),
                rule.disabled, False,
            ))
    _style_header(rules_sheet, 1, len(_RULE_HEADERS))
    for column, width in zip("ABCDEFGH", (12, 48, 19, 14, 48, 48, 14, 19), strict=True):
        rules_sheet.column_dimensions[column].width = width
    for row in rules_sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    source_sheet = workbook.create_sheet(_SOURCE_SHEET)
    source_sheet.append(("Параметр", "Значение"))
    source_sheet.append(("Источник описаний", catalog.source))
    _style_header(source_sheet, 1, 2)
    source_sheet.column_dimensions["A"].width = 24
    source_sheet.column_dimensions["B"].width = 90

    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    workbook.close()


def _positive_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value or value < 1:
        raise CatalogError(f"{label}: ожидается положительный целый номер.")
    return int(value)


def _bool(value: Any, label: str) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, "", 0):
        return False
    if value in (1, "1", "Да", "да", "TRUE", "true", "Истина", "истина"):
        return True
    if value in ("Нет", "нет", "FALSE", "false", "Ложь", "ложь"):
        return False
    raise CatalogError(f"{label}: используйте Да/Нет или TRUE/FALSE.")


def _phrases(value: Any, label: str) -> tuple[str, ...]:
    if value in (None, ""):
        return ()
    try:
        decoded = json.loads(value) if isinstance(value, str) else value
    except json.JSONDecodeError as error:
        raise CatalogError(f"{label}: список дополнительных фраз должен быть JSON-массивом.") from error
    if not isinstance(decoded, list) or any(
        not isinstance(item, str) or not item.strip() or not any(char.isalnum() for char in item)
        for item in decoded
    ):
        raise CatalogError(f"{label}: ожидается JSON-массив непустых фраз с буквами или цифрами.")
    return tuple(" ".join(item.split()) for item in decoded)


def import_catalog_excel(path: Path) -> Catalog:
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        raise CatalogError(f"Не удалось открыть Excel-справочник: {error}") from error
    try:
        if _POINTS_SHEET not in workbook.sheetnames or _RULES_SHEET not in workbook.sheetnames:
            raise CatalogError(f"В книге должны быть листы «{_POINTS_SHEET}» и «{_RULES_SHEET}».")
        points: dict[int, str] = {}
        point_sheet = workbook[_POINTS_SHEET]
        if tuple(cell.value for cell in point_sheet[1][:2]) != _POINTS_HEADERS:
            raise CatalogError(f"На листе «{_POINTS_SHEET}» ожидаются колонки: номер пункта, описание.")
        for row_number, row in enumerate(point_sheet.iter_rows(min_row=2, values_only=True), start=2):
            number_value = row[0] if row else None
            description_value = row[1] if len(row) > 1 else None
            if number_value in (None, "") and description_value in (None, ""):
                continue
            number = _positive_int(number_value, f"{_POINTS_SHEET}, строка {row_number}")
            if number in points:
                raise CatalogError(f"Пункт №{number} повторяется в Excel-справочнике.")
            if not isinstance(description_value, str) or not description_value.strip():
                raise CatalogError(f"Для пункта №{number} нужно заполнить описание.")
            points[number] = description_value

        rules: dict[int, list[RecognitionRule]] = {group: [] for group in GROUPS}
        explicitly_empty: set[int] = set()
        rule_sheet = workbook[_RULES_SHEET]
        if tuple(cell.value for cell in rule_sheet[1][:len(_RULE_HEADERS)]) != _RULE_HEADERS:
            raise CatalogError(f"На листе «{_RULES_SHEET}» изменены или отсутствуют заголовки столбцов.")
        for row_number, row in enumerate(rule_sheet.iter_rows(min_row=2, values_only=True), start=2):
            row = tuple(row)
            if not any(value not in (None, "") for value in row):
                continue
            row = (*row, *(None for _ in range(len(_RULE_HEADERS) - len(row))))
            group = _positive_int(row[0], f"{_RULES_SHEET}, строка {row_number}")
            if group not in GROUPS:
                raise CatalogError(f"Группа №{group} недоступна для распознавания (строка {row_number}).")
            if _bool(row[7], f"Строка {row_number}, Список явно пуст"):
                if isinstance(row[1], str) and row[1].strip():
                    raise CatalogError(f"Строка {row_number}: для явно пустого списка поле «Фраза» должно быть пустым.")
                if rules[group]:
                    raise CatalogError(f"Группа №{group}: пустой список задан вместе с правилами.")
                explicitly_empty.add(group)
                continue
            if group in explicitly_empty:
                raise CatalogError(f"Группа №{group}: правила заданы вместе с пустым списком.")
            phrase = row[1]
            if not isinstance(phrase, str) or not phrase.strip() or not any(char.isalnum() for char in phrase):
                raise CatalogError(f"Не заполнена корректная фраза в строке {row_number} листа «{_RULES_SHEET}».")
            rules[group].append(RecognitionRule(
                phrase=" ".join(phrase.split()),
                at_start=_bool(row[2], f"Строка {row_number}, В начале названия"),
                exclude=_bool(row[3], f"Строка {row_number}, Исключение"),
                also=_phrases(row[4], f"Строка {row_number}, Дополнительные фразы"),
                also_at_start=_phrases(row[5], f"Строка {row_number}, Доп. фразы в начале"),
                disabled=_bool(row[6], f"Строка {row_number}, Отключено"),
            ))
        source = ""
        if _SOURCE_SHEET in workbook.sheetnames:
            source_sheet = workbook[_SOURCE_SHEET]
            if source_sheet.max_row >= 2:
                source = source_sheet.cell(2, 2).value or ""
                if not isinstance(source, str):
                    raise CatalogError("На листе «Источник» ожидается текстовое значение.")
        return Catalog(points, {group: tuple(items) for group, items in rules.items()}, source)
    finally:
        workbook.close()
