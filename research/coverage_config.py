"""Keep forecast locations separate from the reviewed field research scope."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def coverage(places, pilot):
    names, points = set(), set()
    if not isinstance(pilot, dict) or not pilot:
        raise ValueError("Missing pilot sites")
    if not isinstance(places, list):
        raise ValueError("Expected a list of locations")
    for site in places:
        if not isinstance(site, dict) or set(site) != {"name", "region", "lat", "lon"}:
            raise ValueError("Unexpected location fields")
        for label in (site["name"], site["region"]):
            if not isinstance(label, str) or not label or label.strip() != label or not label.isprintable():
                raise ValueError("Invalid location label")
        name = site["name"]
        point = site["lat"], site["lon"]
        for n, bound in zip(point, (90, 180)):
            if type(n) not in (int, float) or not -bound <= n <= bound:
                raise ValueError("Invalid latitude or longitude")
        if name.casefold() in names or point in points:
            raise ValueError("Duplicate name or coordinates")
        names.add(name.casefold())
        points.add(point)
    selected = {p["name"]: p for p in places if p["name"] in pilot}
    if {n: [p["lat"], p["lon"]] for n, p in selected.items()} != pilot:
        raise ValueError("Pilot site missing or moved")
    return selected


def load_coverage():
    places = json.loads((BASE / "locations.json").read_text())
    pilot = json.loads((BASE / "pilot.json").read_text())
    return places, coverage(places, pilot)
