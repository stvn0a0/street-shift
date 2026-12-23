from streetshift.areas import AREAS, bounds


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
