"""The photo catalog answers in pages. These replies are made up; nothing here asks the real catalog."""

import io
import json
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError

import numpy as np
import pytest
from affine import Affine

from streetshift import fetch, web
from streetshift.areas import Area, bounds
from streetshift.fetch import PX, load_area, photo_files

HILL = Area("Made up hill", -118.59, 34.09, "test")
EPSG, WEST, _, _, NORTH = bounds(HILL)
NEXT = "https://catalog.example/search"


def photo(name, year):
    place = {"proj:epsg": EPSG, "proj:transform": [PX, 0, WEST, 0, -PX, NORTH], "proj:shape": [5000, 5000]}
    return dict(id=name, properties={"datetime": f"{year}-05-01T00:00:00Z", **place}, assets=dict(image=dict(href=f"{name}.tif")))


def page(features, **following):
    links = [dict(rel="root", href="https://catalog.example/")]
    return dict(features=features, links=links + ([dict(rel="next", href=NEXT, **following)] if following else []))


FIRST = [photo(f"old-{i}", 2010) for i in range(100)]
MORE = dict(method="POST", body=dict(collections=["naip"], token="next:old-99"))


@pytest.fixture
def catalog(monkeypatch):
    """Hands out the pages in order and keeps what was asked. A page that is an exception is raised."""
    pages, asked = [], []

    def reply(url, body=None):
        asked.append((url, body))
        now = pages.pop(0)
        if isinstance(now, Exception):
            raise now
        return now

    monkeypatch.setattr(web, "get_json", reply)
    return pages, asked


def test_a_photo_on_the_second_page_is_found(catalog):
    pages, asked = catalog
    pages += [page(FIRST, **MORE), page([photo("wanted", 2022)])]
    assert [f["id"] for f in photo_files(HILL, 2022)] == ["wanted"]
    assert asked[1] == (NEXT, MORE["body"]) and len(asked) == 2


def test_the_next_page_is_asked_for_the_way_the_catalog_says(catalog):
    pages, asked = catalog
    pages += [page([1], method="POST", merge=True, body=dict(token="b")), page([2], method="GET"), page([3], type="application/geo+json"), page([4])]
    assert web.search("naip", [0, 0, 1, 1]) == [1, 2, 3, 4]
    first = asked[0][1]
    assert asked[1:] == [(NEXT, {**first, "token": "b"}), (NEXT, None), (NEXT, None)]


def test_a_failed_second_page_saves_nothing(catalog, tmp_path, monkeypatch):
    pages, _ = catalog
    monkeypatch.setattr(fetch, "PHOTOS", tmp_path)
    monkeypatch.setattr(fetch, "read_part", lambda f, x0, y1, shape: (np.full(shape, 9, np.uint8), Affine(PX, 0, x0, 0, -PX, y1)))
    (tmp_path / "made-up-hill_grid.json").write_text(json.dumps([EPSG, WEST, NORTH]))
    pages += [page([photo("one", 2022)], **MORE), OSError("no answer")]
    with pytest.raises(OSError, match="no answer"):
        load_area(HILL, 2022)
    assert [p.name for p in tmp_path.iterdir()] == ["made-up-hill_grid.json"]
    pages += [page([photo("one", 2022)], **MORE), page([photo("two", 2022)])]
    assert (load_area(HILL, 2022) == 9).all()
    assert json.loads((tmp_path / "made-up-hill_2022.json").read_text())["files"] == ["one", "two"]


@pytest.mark.parametrize("problem, tries", [(HTTPError("", 404, "", None, None), 1), (HTTPError("", 400, "", None, None), 1),
                                            (HTTPError("", 429, "", None, None), 3), (HTTPError("", 503, "", None, None), 3),
                                            (URLError("no connection"), 3), (IncompleteRead(b"{"), 3), (b'{"a": ', 3)])
def test_asks_again_only_when_it_can_help(problem, tries, monkeypatch):
    asked, waits = [], []

    def urlopen(request, timeout):
        asked.append(request)
        reply = problem if len(asked) < 3 else b'{"a": 1}'
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(reply)

    monkeypatch.setattr(web.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(web.time, "sleep", waits.append)
    if tries == 1:
        with pytest.raises(HTTPError):
            web.get_json("https://catalog.example/")
    else:
        assert web.get_json("https://catalog.example/") == {"a": 1}
    assert len(asked) == tries and waits == [2, 4][: tries - 1]


def test_gives_up_after_the_last_try(monkeypatch):
    waits = []
    monkeypatch.setattr(web.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(b"<html>busy"))
    monkeypatch.setattr(web.time, "sleep", waits.append)
    with pytest.raises(ValueError):
        web.get_json("https://catalog.example/")
    assert waits == [2, 4, 8]
