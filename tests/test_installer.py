from pathlib import Path


def test_installer_shows_folder_page_and_reuses_previous_directory_for_upgrades():
    setup = Path(__file__).parents[1] / "installer" / "Statistika.iss"
    contents = setup.read_text(encoding="utf-8")

    assert "DisableDirPage=no" in contents
    assert "UsePreviousAppDir=yes" in contents
