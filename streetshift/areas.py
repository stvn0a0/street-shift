"""The still hill areas and what each one is allowed to be used for."""

from dataclasses import dataclass

from pyproj import Transformer

SIZE_M = 3000


@dataclass(frozen=True)
class Area:
    name: str
    lon: float
    lat: float
    split: str  # train, tune, calibrate, test, spare, new or reserve
    size: tuple[int, int] = (SIZE_M, SIZE_M)  # meters east-west and north-south


AREAS = [
    Area("Topanga", -118.59, 34.09, "train"),
    Area("Hollywood Hills", -118.36, 34.12, "train"),
    Area("Whittier hills", -118.02, 33.99, "train"),
    Area("La Jolla", -117.25, 32.84, "train"),
    Area("Ventura hills", -119.27, 34.29, "train"),
    Area("Orinda hills", -122.18, 37.88, "train"),
    Area("Laguna Beach hills", -117.77, 33.55, "tune"),
    Area("Santa Barbara foothills", -119.70, 34.45, "calibrate"),
    Area("San Luis Obispo", -120.66, 35.29, "calibrate"),
    Area("Malibu hills", -118.70, 34.06, "test"),
    Area("La Canada foothills", -118.20, 34.21, "test"),
    Area("San Clemente", -117.61, 33.44, "test"),
    Area("Pacifica", -122.48, 37.60, "test"),
    Area("Thousand Oaks hills", -118.87, 34.15, "spare"),
    Area("Santa Cruz foothills", -122.03, 37.00, "spare"),
    # Added for version 2 of the bars. Shifts are seeded by place in this list, so only ever add at the end.
    Area("Glendora foothills", -117.850, 34.160, "new"),
    Area("Chino Hills", -117.745, 33.955, "new"),
    Area("Ojai hills", -119.230, 34.465, "new"),
    Area("Carpinteria foothills", -119.490, 34.425, "new"),
    Area("Poway hills", -117.020, 32.985, "new"),
    Area("Simi Valley hills", -118.700, 34.300, "new"),
    Area("Morro Bay hills", -120.800, 35.375, "new"),
    Area("Los Gatos foothills", -121.965, 37.215, "new"),
    Area("Oakland hills", -122.185, 37.815, "new"),
    Area("Mill Valley hills", -122.560, 37.905, "new"),
    Area("Fremont hills", -121.910, 37.545, "new"),
    Area("Monterey hills", -121.860, 36.560, "new"),
    Area("Burbank foothills", -118.300, 34.215, "reserve"),
    Area("Escondido hills", -117.050, 33.150, "reserve"),
    Area("Danville hills", -121.950, 37.850, "reserve"),
]
USED = AREAS[:15]  # everything the first version and the quick tries have seen


def bounds(area: Area) -> tuple[int, int, int, int, int]:
    """The area's box as (EPSG code, west, south, east, north), in whole meters."""
    zone = int((area.lon + 180) // 6) + 1
    epsg = 26900 + zone  # NAD83 / UTM north, the system the photos use
    to_utm = Transformer.from_crs(4269, epsg, always_xy=True)
    x, y = to_utm.transform(area.lon, area.lat)
    wide, high = area.size
    x0, y0 = round(x) - wide // 2, round(y) - high // 2
    return epsg, x0, y0, x0 + wide, y0 + high
