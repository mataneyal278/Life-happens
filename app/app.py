from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from app.recommender import recommend
from app.storage import LocalStore

ALLOWED_FAMILY_STATUS = {"single", "couple", "family_with_kids", "single_parent"}
ALLOWED_GENDER = {"female", "male", "non_binary", "prefer_not_to_say"}
ALLOWED_COMMUTE = {"short", "medium", "long"}


def _to_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() in {"true", "yes", "1"}:
            return True
        if value.lower() in {"false", "no", "0"}:
            return False
    return None


def _validate_profile_payload(payload):
    required = [
        "name",
        "age",
        "gender",
        "city",
        "country",
        "family_status",
        "commute",
    ]
    missing = [k for k in required if payload.get(k) in [None, ""]]
    if missing:
        return None, f"Missing required fields: {', '.join(missing)}"

    try:
        age = int(payload["age"])
    except (TypeError, ValueError):
        return None, "Age must be a number"

    if age < 18 or age > 99:
        return None, "Age must be between 18 and 99"

    gender = str(payload["gender"]).strip()
    if gender not in ALLOWED_GENDER:
        return None, "Invalid gender value"

    family_status = str(payload["family_status"]).strip()
    if family_status not in ALLOWED_FAMILY_STATUS:
        return None, "Invalid family_status value"

    children_count_raw = payload.get("children_count", 0)
    try:
        children_count = int(children_count_raw)
    except (TypeError, ValueError):
        return None, "children_count must be a number"

    has_children = family_status == "family_with_kids"
    if has_children and children_count < 1:
        return None, "children_count must be at least 1 when family_status is family_with_kids"
    if not has_children:
        children_count = 0

    commute = str(payload["commute"]).strip()
    if commute not in ALLOWED_COMMUTE:
        return None, "Invalid commute value"

    preferences = payload.get("preferences", [])
    if not isinstance(preferences, list):
        return None, "preferences must be an array"

    normalized = {
        "name": str(payload["name"]).strip(),
        "age": age,
        "gender": gender,
        "city": str(payload["city"]).strip(),
        "country": str(payload["country"]).strip(),
        "family_status": family_status,
        "has_children": has_children,
        "children_count": children_count,
        "commute": commute,
        "preferences": [str(p).strip() for p in preferences if str(p).strip()],
        "free_time": str(payload.get("free_time", "")).strip(),
        "preferred_times": payload.get("preferred_times", []),
        "budget": str(payload.get("budget", "")).strip(),
        "dietary": str(payload.get("dietary", "")).strip(),
        "avoid": str(payload.get("avoid", "")).strip(),
    }
    return normalized, None


def create_app() -> Flask:
    app = Flask(__name__)
    store = LocalStore("data/local_store.json")

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/onboarding")
    def onboarding():
        payload = request.get_json(force=True)
        normalized, err = _validate_profile_payload(payload)
        if err:
            return jsonify({"error": err}), 400

        profile = store.create_profile(normalized)
        return jsonify(profile)

    @app.get("/api/profile/<user_id>")
    def get_profile(user_id):
        profile = store.get_profile(user_id)
        if not profile:
            return jsonify({"error": "Profile not found"}), 404
        return jsonify(profile)

    @app.put("/api/profile/<user_id>")
    def update_profile(user_id):
        payload = request.get_json(force=True)
        normalized, err = _validate_profile_payload(payload)
        if err:
            return jsonify({"error": err}), 400
        updated = store.update_profile(user_id, normalized)
        if not updated:
            return jsonify({"error": "Profile not found"}), 404
        return jsonify(updated)

    @app.post("/api/recommend")
    def trip_recommend():
        payload = request.get_json(force=True)
        user_id = payload.get("user_id")
        if not user_id:
            return jsonify({"error": "user_id is required"}), 400

        profile = store.get_profile(user_id)
        if not profile:
            return jsonify({"error": "Profile not found. Complete onboarding first."}), 404

        request_record = store.save_trip_request(payload)
        suggestions = recommend(profile, payload)
        return jsonify(
            {
                "request_id": request_record["request_id"],
                "suggestions": suggestions,
                "count": len(suggestions),
            }
        )

    @app.post("/api/feedback")
    def feedback():
        payload = request.get_json(force=True)
        required = ["user_id", "attraction_id"]
        missing = [k for k in required if not payload.get(k)]
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        saved = store.save_feedback(payload)
        return jsonify(saved)

    @app.get("/api/state")
    def state():
        return jsonify(store.snapshot())

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
