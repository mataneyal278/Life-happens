from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

from app.recommender import recommend
from app.storage import LocalStore


def create_app() -> Flask:
    app = Flask(__name__)
    store = LocalStore("data/local_store.json")
    guide_html = (
        Path(__file__).resolve().parents[1]
        / "Life-Happens-Guide"
        / "server"
        / "templates"
        / "landing-page.html"
    )

    @app.get("/")
    def index():
        if guide_html.exists():
            html = guide_html.read_text(encoding="utf-8")
            html = html.replace("APP_NAME_PLACEHOLDER", "Life Happens")
            html = html.replace("EXPS_URL_PLACEHOLDER", request.host)
            return Response(html, mimetype="text/html")
        return render_template("index.html")

    @app.post("/api/onboarding")
    def onboarding():
        payload = request.get_json(force=True)
        required = ["name", "age", "city", "country"]
        missing = [k for k in required if not payload.get(k)]
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        age = int(payload["age"])
        if age < 18 or age > 99:
            return jsonify({"error": "Age must be between 18 and 99"}), 400

        profile = store.create_profile(payload)
        return jsonify(profile)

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
