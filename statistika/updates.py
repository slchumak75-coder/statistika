"""Проверка выбранного локального установщика приложения."""

from pathlib import Path


def is_update_installer(path: Path) -> bool:
    """Accept only a Statistika Setup executable, including browser duplicate suffixes."""
    return (
        path.is_file()
        and path.suffix.casefold() == ".exe"
        and path.name.casefold().startswith("statistika-setup-x64")
    )
