import os
from pathlib import Path

from statistika.updates import find_update_installer


def test_update_uses_newest_setup_from_downloads(tmp_path: Path):
    old = tmp_path / "Statistika-Setup-x64.exe"
    new = tmp_path / "Statistika-Setup-x64 (1).exe"
    unrelated = tmp_path / "Statistika.exe"
    for path in (old, new, unrelated):
        path.write_bytes(b"installer")
    old.touch()
    new.touch()
    unrelated.touch()
    old_time = 1_700_000_000
    new_time = old_time + 10
    old.touch()
    new.touch()
    os.utime(old, (old_time, old_time))
    os.utime(new, (new_time, new_time))

    assert find_update_installer(tmp_path) == new


def test_update_reports_missing_setup(tmp_path: Path):
    (tmp_path / "Statistika.exe").write_bytes(b"application")
    assert find_update_installer(tmp_path) is None
