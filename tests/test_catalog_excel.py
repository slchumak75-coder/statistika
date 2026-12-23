from pathlib import Path

import pytest

from statistika.catalog import Catalog, CatalogError, GROUPS, RecognitionRule
from statistika.catalog_excel import export_catalog_excel, import_catalog_excel


def test_excel_round_trip_preserves_points_rule_options_and_empty_rules(tmp_path: Path) -> None:
    original = Catalog(
        {35: "Вина виноградные", 100: "Чулочно-носочные изделия"},
        {
            35: (
                RecognitionRule(
                    "красное вино", at_start=True, exclude=True,
                    also=("винный напиток",), also_at_start=("вино столовое",), disabled=True,
                ),
            ),
            36: (),
        },
        "catalog.pdf",
    )
    path = tmp_path / "Справочник.xlsx"

    export_catalog_excel(original, path)
    loaded = import_catalog_excel(path)

    assert loaded.points == original.points
    assert loaded.source == original.source
    assert loaded.rules[35] == original.rules[35]
    assert loaded.rules[36] == ()
    assert all(group in loaded.rules for group in GROUPS)


def test_excel_import_rejects_duplicate_points(tmp_path: Path) -> None:
    from openpyxl import load_workbook

    path = tmp_path / "catalog.xlsx"
    export_catalog_excel(Catalog({35: "Вина"}), path)
    workbook = load_workbook(path)
    workbook["Пункты PDF"].append((35, "Повтор"))
    workbook.save(path)

    with pytest.raises(CatalogError, match="повторяется"):
        import_catalog_excel(path)


def test_excel_import_requires_expected_sheets(tmp_path: Path) -> None:
    from openpyxl import Workbook

    path = tmp_path / "invalid.xlsx"
    Workbook().save(path)

    with pytest.raises(CatalogError, match="должны быть листы"):
        import_catalog_excel(path)
