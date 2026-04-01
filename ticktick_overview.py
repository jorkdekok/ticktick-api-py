#!/usr/bin/env python3
"""Haal taken en gewoontes op uit de TickTick-web API.

Gebruik:
  export TICKTICK_TOKEN='...'
  python ticktick_overview.py

Optioneel:
  export TICKTICK_BASE_URL='https://api.ticktick.com'
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any

import requests


DEFAULT_BASE_URL = "https://api.ticktick.com"


def _require_token() -> str:
    token = os.getenv("TICKTICK_TOKEN", "").strip()
    if not token:
        print(
            "FOUT: zet eerst TICKTICK_TOKEN met je TickTick bearer token.",
            file=sys.stderr,
        )
        sys.exit(2)
    return token


def _build_session(token: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ticktick-overview-script/1.0",
        }
    )
    return session


def _get_json(session: requests.Session, url: str) -> Any:
    response = session.get(url, timeout=20)
    response.raise_for_status()
    return response.json()


def _safe_date(value: str | None) -> str:
    if not value:
        return "-"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return value


def print_tasks(state: dict[str, Any]) -> None:
    tasks = state.get("syncTaskBean", {}).get("update", [])
    if not tasks:
        print("\nGeen taken gevonden.")
        return

    print(f"\nTaken ({len(tasks)}):")
    for task in tasks:
        title = task.get("title", "(zonder titel)")
        due = _safe_date(task.get("dueDate"))
        project_id = task.get("projectId", "-")
        status = "done" if task.get("status") == 2 else "open"
        print(f"- [{status}] {title} | due: {due} | project: {project_id}")


def print_habits(habits_payload: Any) -> None:
    habits = habits_payload if isinstance(habits_payload, list) else []
    if not habits:
        print("\nGeen gewoontes gevonden.")
        return

    print(f"\nGewoontes ({len(habits)}):")
    for habit in habits:
        name = habit.get("name", "(zonder naam)")
        color = habit.get("color", "-")
        today_state = habit.get("todayCheckInStatus", "unknown")
        print(f"- {name} | kleur: {color} | vandaag: {today_state}")


def main() -> int:
    token = _require_token()
    base_url = os.getenv("TICKTICK_BASE_URL", DEFAULT_BASE_URL).rstrip("/")

    session = _build_session(token)

    try:
        state = _get_json(session, f"{base_url}/api/v2/batch/check/0")
        habits = _get_json(session, f"{base_url}/api/v2/habits")
    except requests.HTTPError as exc:
        print(f"HTTP-fout: {exc}", file=sys.stderr)
        if exc.response is not None:
            print(exc.response.text[:1000], file=sys.stderr)
        return 1
    except requests.RequestException as exc:
        print(f"Netwerkfout: {exc}", file=sys.stderr)
        return 1

    print_tasks(state)
    print_habits(habits)

    print("\nRuwe JSON (ingekort):")
    print(json.dumps({"tasks_keys": list(state.keys()), "habit_count": len(habits)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
