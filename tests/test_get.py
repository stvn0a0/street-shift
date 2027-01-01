"""The download command, with made-up photos."""

import json

import pytest

from streetshift import get
from streetshift.fetch import Unusable


@pytest.fixture
def made(tmp_path, monkeypatch):
    """Every download works, unless a test puts a message in `broken` under (area, year), or under the area alone for its mask."""
    asked, broken = [], {}
    monkeypatch.setattr(get, "PHOTOS", tmp_path)
    monkeypatch.setattr(get, "MASKS", tmp_path)

    def saves(key, name, note):
        asked.append(key)
        if key in broken:
            raise Unusable(broken[key])
        if not (tmp_path / name).exists():
            (tmp_path / name).write_text(json.dumps(note))

    monkeypatch.setattr(get, "area_grid", lambda area: None)
    monkeypatch.setattr(get, "still_ground", lambda area: saves(area.name, f"{get.slug(area)}.json", dict(landslides=0, still=0.9)))
    monkeypatch.setattr(get, "load_area", lambda area, year: saves(
        (area.name, year), f"{get.slug(area)}_{year}.json", dict(files=["one"], dates=["2022-05-01"], filled=1.0)))
    return asked, broken, tmp_path


def test_names_in_any_case_and_only_once(made):
    get.main(["topanga", "Topanga"])
    assert sorted(made[0][1:]) == [("Topanga", y) for y in get.YEARS] and made[0][0] == "Topanga"


@pytest.mark.parametrize("names, says", [([], "name at least one area"), (["Topanga", "Atlantis"], "unknown area: Atlantis\n")])
def test_without_a_known_name_it_lists_the_areas(made, names, says):
    with pytest.raises(SystemExit) as stop:
        get.main(names)
    assert says in str(stop.value) and "Topanga, Hollywood Hills" in str(stop.value)
    assert not made[0]


def test_one_bad_hill_does_not_stop_the_others_but_the_command_fails(made):
    asked, broken, _ = made
    broken.update({"Topanga": "no elevations", ("La Jolla", 2022): "covers only 25%"})
    with pytest.raises(SystemExit) as stop:
        get.main(["Topanga", "La Jolla"])
    assert "no elevations" in str(stop.value) and "covers only 25%" in str(stop.value)
    assert ("La Jolla", 2024) in asked and ("Topanga", 2022) not in asked


def test_what_an_older_version_saved_is_pointed_out(made):
    _, _, folder = made
    (folder / "topanga.json").write_text(json.dumps(dict(landslides=0, still=0.0)))
    (folder / "topanga_2022.json").write_text(json.dumps(dict(files=["one"], dates=["2022-05-01"], filled=0.25)))
    with pytest.raises(SystemExit) as stop:
        get.main(["Topanga"])
    assert "topanga.npy" in str(stop.value) and "topanga_2022.npy" in str(stop.value)
