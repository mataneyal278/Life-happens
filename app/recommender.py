from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

USER_AGENT = "LifeHappensLocal/1.0 (free-api-mode)"


@dataclass
class Attraction:
    id: str
    name: str
    category: str
    audience: list[str]
    city: str
    commute: str
    weather_pref: str
    rating: float
    link: str
    lat: float
    lon: float


FALLBACK_ATTRACTIONS = [
    Attraction("fb1", "City Museum", "indoor", ["family", "kids"], "Tel Aviv", "short", "any", 4.2, "https://www.openstreetmap.org", 32.0853, 34.7818),
    Attraction("fb2", "Urban Park", "outdoor", ["family", "couples"], "Tel Aviv", "short", "sunny", 4.1, "https://www.openstreetmap.org", 32.0830, 34.7800),
    Attraction("fb3", "Food Market", "food", ["couples", "social"], "Tel Aviv", "medium", "any", 4.3, "https://www.openstreetmap.org", 32.0700, 34.7700),
]


def _fetch_json(url: str, *, method: str = "GET", data: bytes | None = None) -> Any:
    req = Request(url=url, method=method, data=data)
    req.add_header("User-Agent", USER_AGENT)
    if method == "POST":
        req.add_header("Content-Type", "application/x-www-form-urlencoded; charset=utf-8")
    with urlopen(req, timeout=8) as res:
        return json.loads(res.read().decode("utf-8"))


def _geocode_city(city: str, country: str) -> tuple[float, float] | None:
    query = urlencode(
        {
            "q": f"{city}, {country}",
            "format": "jsonv2",
            "limit": 1,
            "addressdetails": 0,
        }
    )
    url = f"https://nominatim.openstreetmap.org/search?{query}"
    rows = _fetch_json(url)
    if not rows:
        return None
    return float(rows[0]["lat"]), float(rows[0]["lon"])


def _km_distance(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    r = 6371.0
    dlat = math.radians(b_lat - a_lat)
    dlon = math.radians(b_lon - a_lon)
    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(a_lat))
        * math.cos(math.radians(b_lat))
        * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(h))


def _distance_to_commute(distance_km: float) -> str:
    if distance_km <= 7:
        return "short"
    if distance_km <= 25:
        return "medium"
    return "long"


def _infer_category(raw: str) -> str:
    text = (raw or "").lower()
    mapping = {
        "food": ["food", "restaurant", "dining", "eat", "cafe", "coffee"],
        "indoor": ["museum", "indoor", "gallery", "science", "aquarium"],
        "outdoor": ["outdoor", "park", "beach", "hike", "picnic", "nature"],
        "day_trip": ["trip", "day trip", "road", "farm"],
    }
    for cat, keys in mapping.items():
        if any(k in text for k in keys):
            return cat
    return ""


def _overpass_query(lat: float, lon: float, radius_m: int) -> str:
    return f"""
[out:json][timeout:25];
(
  node["tourism"~"attraction|museum|gallery|zoo|aquarium"](around:{radius_m},{lat},{lon});
  node["leisure"~"park|garden|nature_reserve|playground"](around:{radius_m},{lat},{lon});
  node["amenity"~"restaurant|cafe|arts_centre|theatre"](around:{radius_m},{lat},{lon});
  way["tourism"~"attraction|museum|gallery|zoo|aquarium"](around:{radius_m},{lat},{lon});
  way["leisure"~"park|garden|nature_reserve|playground"](around:{radius_m},{lat},{lon});
  way["amenity"~"restaurant|cafe|arts_centre|theatre"](around:{radius_m},{lat},{lon});
);
out center tags 80;
""".strip()


def _element_to_category(tags: dict[str, str]) -> str:
    tourism = tags.get("tourism", "")
    leisure = tags.get("leisure", "")
    amenity = tags.get("amenity", "")

    if amenity in {"restaurant", "cafe"}:
        return "food"
    if tourism in {"museum", "gallery", "aquarium", "zoo"} or amenity in {"arts_centre", "theatre"}:
        return "indoor"
    if leisure in {"park", "garden", "nature_reserve", "playground"}:
        return "outdoor"
    if tourism == "attraction":
        return "day_trip"
    return "outdoor"


def _audience_from_tags(tags: dict[str, str], category: str) -> list[str]:
    audiences = ["couples", "professionals"]
    if category in {"outdoor", "indoor"}:
        audiences.append("family")
    if tags.get("leisure") == "playground":
        audiences.extend(["kids", "family"])
    return list(dict.fromkeys(audiences))


def _fetch_osm_attractions(city: str, country: str, commute_pref: str) -> tuple[list[Attraction], tuple[float, float] | None]:
    center = _geocode_city(city, country)
    if not center:
        return [], None
    lat, lon = center
    radius_by_commute = {"short": 7000, "medium": 22000, "long": 50000}
    radius = radius_by_commute.get(commute_pref, 22000)

    query = _overpass_query(lat, lon, radius)
    data = _fetch_json("https://overpass-api.de/api/interpreter", method="POST", data=urlencode({"data": query}).encode("utf-8"))

    elements = data.get("elements", [])
    out: list[Attraction] = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name")
        if not name:
            continue

        el_lat = el.get("lat") if el.get("lat") is not None else el.get("center", {}).get("lat")
        el_lon = el.get("lon") if el.get("lon") is not None else el.get("center", {}).get("lon")
        if el_lat is None or el_lon is None:
            continue

        category = _element_to_category(tags)
        distance_km = _km_distance(lat, lon, float(el_lat), float(el_lon))
        commute = _distance_to_commute(distance_km)
        weather_pref = "sunny" if category in {"outdoor", "day_trip"} else "any"

        if tags.get("website"):
            link = tags["website"]
        else:
            link = f"https://www.openstreetmap.org/{el.get('type','node')}/{el.get('id')}"

        out.append(
            Attraction(
                id=f"osm-{el.get('id')}",
                name=name,
                category=category,
                audience=_audience_from_tags(tags, category),
                city=city,
                commute=commute,
                weather_pref=weather_pref,
                rating=4.0,
                link=link,
                lat=float(el_lat),
                lon=float(el_lon),
            )
        )

    dedup: dict[str, Attraction] = {}
    for item in out:
        dedup[item.name.lower()] = item
    return list(dedup.values())[:30], center


def _fetch_weather_label(lat: float, lon: float, date_start: str | None) -> str:
    target_date = date_start or date.today().isoformat()
    query = urlencode(
        {
            "latitude": f"{lat:.5f}",
            "longitude": f"{lon:.5f}",
            "daily": "weathercode",
            "timezone": "auto",
            "start_date": target_date,
            "end_date": target_date,
        }
    )
    data = _fetch_json(f"https://api.open-meteo.com/v1/forecast?{query}")
    codes = data.get("daily", {}).get("weathercode", [])
    if not codes:
        return "sunny"
    code = int(codes[0])
    if code in {0, 1, 2, 3}:
        return "sunny"
    if code in {45, 48}:
        return "cloudy"
    if code in {51, 53, 55, 61, 63, 65, 80, 81, 82}:
        return "rainy"
    if code in {71, 73, 75, 77, 85, 86}:
        return "snow"
    return "cloudy"


def _score_commute(user_commute: str, attraction_commute: str) -> float:
    levels = {"short": 1, "medium": 2, "long": 3}
    pref = levels.get(user_commute, 2)
    attr = levels.get(attraction_commute, 2)
    return 1.0 if attr <= pref else max(0.0, 1.0 - (attr - pref) * 0.5)


def recommend(profile: dict[str, Any], request: dict[str, Any]) -> list[dict[str, Any]]:
    target_category = (request.get("trip_category") or "").strip().lower() or _infer_category(request.get("raw_text", ""))
    commute_pref = str(profile.get("commute", "medium")).strip().lower()

    try:
        candidates, center = _fetch_osm_attractions(profile.get("city", ""), profile.get("country", ""), commute_pref)
        if not candidates:
            candidates = FALLBACK_ATTRACTIONS
        if center:
            weather = _fetch_weather_label(center[0], center[1], request.get("date_start"))
        else:
            weather = "sunny"
    except Exception:
        candidates = FALLBACK_ATTRACTIONS
        weather = "sunny"

    scored: list[tuple[float, Attraction, dict[str, float]]] = []
    for a in candidates:
        profile_match = 1.0
        if profile.get("has_children") and ("family" not in a.audience and "kids" not in a.audience):
            profile_match = 0.4

        request_match = 1.0 if not target_category or a.category == target_category else 0.45
        weather_fit = 1.0 if a.weather_pref == "any" or a.weather_pref == weather else 0.45
        hours_fit = 1.0
        commute_fit = _score_commute(commute_pref, a.commute)
        popularity = max(0.0, min(1.0, a.rating / 5.0))

        score = (
            profile_match * 0.30
            + request_match * 0.25
            + weather_fit * 0.15
            + hours_fit * 0.15
            + commute_fit * 0.10
            + popularity * 0.05
        )
        scored.append(
            (
                score,
                a,
                {
                    "profile_match": profile_match,
                    "request_match": request_match,
                    "weather_fit": weather_fit,
                    "commute_fit": commute_fit,
                },
            )
        )

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:10]

    selected: list[tuple[float, Attraction, dict[str, float]]] = []
    used_categories: set[str] = set()
    for item in top:
        if len(selected) == 3:
            break
        score, attraction, _ = item
        if attraction.category not in used_categories or len(selected) < 2:
            selected.append(item)
            used_categories.add(attraction.category)
        else:
            alt = next((x for x in top if x[1].category not in used_categories and abs(x[0] - score) <= 0.10), None)
            selected.append(alt or item)
            used_categories.add(selected[-1][1].category)

    results: list[dict[str, Any]] = []
    for score, a, factors in selected:
        results.append(
            {
                "attraction_id": a.id,
                "attraction_name": a.name,
                "category": a.category,
                "official_link": a.link,
                "estimated_commute": a.commute,
                "weather_summary": weather,
                "match_score": round(score * 100, 1),
                "why": [
                    f"Profile fit: {round(factors['profile_match'] * 100)}%",
                    f"Request intent match: {round(factors['request_match'] * 100)}%",
                    f"Commute feasibility: {round(factors['commute_fit'] * 100)}%",
                ],
            }
        )
    return results[:3]
