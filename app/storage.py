from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any
from uuid import uuid4


class LocalStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write(
                {
                    "profiles": {},
                    "trip_requests": [],
                    "feedback": [],
                }
            )

    def _read(self) -> dict[str, Any]:
        with self.path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: dict[str, Any]) -> None:
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def create_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            user_id = str(uuid4())
            profile = {
                "user_id": user_id,
                "name": payload.get("name", ""),
                "age": int(payload["age"]),
                "gender": payload.get("gender", "prefer_not_to_say"),
                "city": payload["city"],
                "country": payload["country"],
                "family_status": payload.get("family_status", ""),
                "has_children": bool(payload.get("has_children", False)),
                "children_count": int(payload.get("children_count", 0)),
                "commute": payload.get("commute", "flexible"),
                "preferences": payload.get("preferences", []),
                "free_time": payload.get("free_time", ""),
                "preferred_times": payload.get("preferred_times", []),
                "budget": payload.get("budget", ""),
                "dietary": payload.get("dietary", ""),
                "avoid": payload.get("avoid", ""),
            }
            data["profiles"][user_id] = profile
            self._write(data)
            return profile

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        data = self._read()
        return data["profiles"].get(user_id)

    def update_profile(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            data = self._read()
            current = data["profiles"].get(user_id)
            if not current:
                return None
            updated = {**current, **payload, "user_id": user_id}
            data["profiles"][user_id] = updated
            self._write(data)
            return updated

    def save_trip_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            request = {
                "request_id": str(uuid4()),
                **payload,
            }
            data["trip_requests"].append(request)
            self._write(data)
            return request

    def save_feedback(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            item = {
                "feedback_id": str(uuid4()),
                **payload,
            }
            data["feedback"].append(item)
            self._write(data)
            return item

    def snapshot(self) -> dict[str, Any]:
        return self._read()
