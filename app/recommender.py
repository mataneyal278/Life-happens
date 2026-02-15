from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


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


ATTRACTIONS = [
    Attraction("a1", "Green Park Picnic Loop", "outdoor", ["family", "couples"], "Tel Aviv", "short", "sunny", 4.6, "https://example.com/park"),
    Attraction("a2", "City Science Museum", "indoor", ["family", "kids"], "Tel Aviv", "medium", "any", 4.8, "https://example.com/museum"),
    Attraction("a3", "Beach Sunset Boardwalk", "outdoor", ["couples", "professionals"], "Tel Aviv", "short", "sunny", 4.4, "https://example.com/beach"),
    Attraction("a4", "Mountain View Farm", "day_trip", ["family", "kids"], "Jerusalem", "long", "sunny", 4.5, "https://example.com/farm"),
    Attraction("a5", "Old City Food Market", "food", ["couples", "professionals"], "Jerusalem", "medium", "any", 4.7, "https://example.com/market"),
]


def _mock_weather(date_start: str | None) -> str:
    if not date_start:
        return "sunny"
    month = datetime.fromisoformat(date_start).month
    return "rainy" if month in {1, 2, 12} else "sunny"


def _score_commute(user_commute: str, attraction_commute: str) -> float:
    levels = {"short": 1, "medium": 2, "long": 3}
    pref = levels.get(user_commute, 2)
    attr = levels.get(attraction_commute, 2)
    return 1.0 if attr <= pref else max(0.0, 1.0 - (attr - pref) * 0.5)


def recommend(profile: dict[str, Any], request: dict[str, Any]) -> list[dict[str, Any]]:
    target_category = (request.get("trip_category") or "").strip().lower()
    weather = _mock_weather(request.get("date_start"))

    scored: list[tuple[float, Attraction, dict[str, float]]] = []
    for a in ATTRACTIONS:
        profile_match = 1.0
        if profile.get("children_count", 0) > 0 and "family" not in a.audience and "kids" not in a.audience:
            profile_match = 0.3

        request_match = 1.0 if not target_category or a.category == target_category else 0.4
        weather_fit = 1.0 if a.weather_pref == "any" or a.weather_pref == weather else 0.4
        hours_fit = 1.0
        commute_fit = _score_commute(profile.get("commute", "medium"), a.commute)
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
    top = scored[:5]

    # Diversity rule: avoid returning 3 same categories when alternatives are close.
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
            close_alternative = next(
                (
                    x
                    for x in top
                    if x[1].category not in used_categories and abs(x[0] - score) <= 0.10
                ),
                None,
            )
            selected.append(close_alternative or item)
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
