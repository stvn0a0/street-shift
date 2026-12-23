from streetshift.areas import AREAS, USED, bounds


def names(split):
    return {a.name for a in AREAS if a.split == split}


def test_split_matches_design():
    assert names("train") == {
        "Topanga", "Hollywood Hills", "Whittier hills", "La Jolla", "Ventura hills", "Orinda hills",
    }
    assert names("tune") == {"Laguna Beach hills"}
    assert names("calibrate") == {"Santa Barbara foothills", "San Luis Obispo"}
    assert names("test") == {"Malibu hills", "La Canada foothills", "San Clemente", "Pacifica"}
    assert names("spare") == {"Thousand Oaks hills", "Santa Cruz foothills"}


def test_every_box_is_3_km_in_its_own_zone():
    boxes = {a.name: bounds(a) for a in AREAS}
    assert boxes["Pacifica"][0] == 26910
    assert boxes["Topanga"][0] == 26911
    for _, x0, y0, x1, y1 in boxes.values():
        assert (x1 - x0, y1 - y0) == (3000, 3000)


def test_box_is_centered_on_the_area():
    from pyproj import Transformer

    for area in AREAS:
        epsg, x0, y0, x1, y1 = bounds(area)
        back = Transformer.from_crs(epsg, 4269, always_xy=True)
        lon, lat = back.transform((x0 + x1) / 2, (y0 + y1) / 2)
        assert abs(lon - area.lon) < 1e-4 and abs(lat - area.lat) < 1e-4


def test_new_hills_come_after_the_used_ones():
    """Made-up shifts are seeded by a hill's place in the list, so the first 15 must never move."""
    assert [a.name for a in USED] == [
        "Topanga", "Hollywood Hills", "Whittier hills", "La Jolla", "Ventura hills", "Orinda hills", "Laguna Beach hills",
        "Santa Barbara foothills", "San Luis Obispo", "Malibu hills", "La Canada foothills", "San Clemente", "Pacifica",
        "Thousand Oaks hills", "Santa Cruz foothills",
    ]
    assert AREAS[:15] == USED and not {a.split for a in USED} & {"new", "reserve"}
    assert len(names("new")) == 12
    assert [a.name for a in AREAS if a.split == "reserve"] == ["Burbank foothills", "Escondido hills", "Danville hills"]


def test_hills_do_not_overlap():
    boxes = [bounds(a) for a in AREAS]
    for i, (zone, x0, y0, x1, y1) in enumerate(boxes):
        for other, u0, v0, u1, v1 in boxes[:i]:
            assert zone != other or x1 <= u0 or u1 <= x0 or y1 <= v0 or v1 <= y0
