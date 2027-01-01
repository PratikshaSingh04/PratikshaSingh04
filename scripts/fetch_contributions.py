#!/usr/bin/env python3
"""Fetch real daily contribution counts from GitHub's public contributions fragment.

Writes data/contributions.json with raw daily entries plus derived metrics:
- total_contributions
- active_days
- avg_per_active_day
- current_streak {length, start, end}
- longest_streak {length, start, end}
- best_day {date, count}
- monthly [{month, label, total}]

Pure Python standard library — no token and no extra pip packages required.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_USER = os.environ.get("GH_PROFILE_USER", "PratikshaSingh04")
DEFAULT_OUT = ROOT / "data" / "contributions.json"


class _CalendarParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.cells: list[dict[str, str]] = []
        self.tooltips: dict[str, str] = {}
        self._active_tip_for: str | None = None
        self._tip_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        if tag == "td" and "ContributionCalendar-day" in attr_map.get("class", ""):
            if attr_map.get("data-date"):
                self.cells.append(attr_map)
        elif tag == "tool-tip" and attr_map.get("for"):
            self._active_tip_for = attr_map["for"]
            self._tip_buf = []

    def handle_data(self, data: str) -> None:
        if self._active_tip_for is not None:
            self._tip_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "tool-tip" and self._active_tip_for is not None:
            self.tooltips[self._active_tip_for] = "".join(self._tip_buf).strip()
            self._active_tip_for = None
            self._tip_buf = []


def parse_contributions_html(html: str) -> list[dict[str, object]]:
    parser = _CalendarParser()
    parser.feed(html)
    if not parser.cells:
        raise RuntimeError("No calendar cells found — GitHub contribution markup may have changed.")

    days: list[dict[str, object]] = []
    for attr in parser.cells:
        date = attr["data-date"]
        td_id = attr.get("id", "")
        tip = parser.tooltips.get(td_id, "")
        level_raw = attr.get("data-level", "0")
        level = int(level_raw) if level_raw.isdigit() else 0

        if not tip or re.search(r"no contributions?", tip, re.I):
            count = 0
        else:
            m = re.match(r"([\d,]+)\s+contribution", tip, re.I)
            count = int(m.group(1).replace(",", "")) if m else 0
        days.append({"date": date, "count": count, "level": level})

    days.sort(key=lambda d: str(d["date"]))
    return days


def compute_current_streak(days: list[dict[str, object]]) -> tuple[int, str | None, str | None]:
    if not days:
        return 0, None, None
    idx = len(days) - 1
    if int(days[idx]["count"]) == 0:
        idx -= 1  # Don't break the streak on an unfinished today
    end_idx = idx
    streak = 0
    while idx >= 0 and int(days[idx]["count"]) > 0:
        streak += 1
        idx -= 1
    if streak == 0:
        return 0, None, None
    return streak, str(days[idx + 1]["date"]), str(days[end_idx]["date"])


def compute_longest_streak(days: list[dict[str, object]]) -> tuple[int, str | None, str | None]:
    longest = run = 0
    longest_start = longest_end = None
    run_start_idx = 0
    for i, d in enumerate(days):
        if int(d["count"]) > 0:
            if run == 0:
                run_start_idx = i
            run += 1
            if run > longest:
                longest = run
                longest_start = str(days[run_start_idx]["date"])
                longest_end = str(d["date"])
        else:
            run = 0
    return longest, longest_start, longest_end


def build_payload(username: str, days: list[dict[str, object]]) -> dict[str, object]:
    total = sum(int(d["count"]) for d in days)
    active_days = sum(1 for d in days if int(d["count"]) > 0)
    best = max(days, key=lambda d: (int(d["count"]), str(d["date"])))
    cur_len, cur_start, cur_end = compute_current_streak(days)
    long_len, long_start, long_end = compute_longest_streak(days)

    monthly_totals: dict[str, int] = {}
    for d in days:
        key = str(d["date"])[:7]
        monthly_totals[key] = monthly_totals.get(key, 0) + int(d["count"])

    # Keep the last 12 months cleanly ordered
    month_keys = sorted(monthly_totals.keys())[-12:]
    monthly = []
    for k in month_keys:
        y, m = k.split("-")
        label = dt.date(int(y), int(m), 1).strftime("%b")
        monthly.append({"month": k, "label": label, "total": monthly_totals[k]})

    return {
        "username": username,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "range": {"start": str(days[0]["date"]), "end": str(days[-1]["date"])},
        "total_contributions": total,
        "active_days": active_days,
        "avg_per_active_day": round(total / active_days, 1) if active_days else 0.0,
        "current_streak": {"length": cur_len, "start": cur_start, "end": cur_end},
        "longest_streak": {"length": long_len, "start": long_start, "end": long_end},
        "best_day": {"date": str(best["date"]), "count": int(best["count"])},
        "monthly": monthly,
        "days": days,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch GitHub contributions into JSON.")
    ap.add_argument("--user", default=DEFAULT_USER, help="GitHub username")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output JSON path")
    ap.add_argument("--from-file", type=Path, default=None, help="Parse a local HTML snapshot instead of fetching")
    args = ap.parse_args()

    if args.from_file is not None:
        html = args.from_file.read_text(encoding="utf-8-sig")
    else:
        url = f"https://github.com/users/{args.user}/contributions"
        req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-bot/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode("utf-8", errors="replace")

    days = parse_contributions_html(html)
    payload = build_payload(args.user, days)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(
        f"wrote {args.out}: {payload['total_contributions']} contributions, "
        f"{payload['active_days']} active days, "
        f"longest streak {payload['longest_streak']['length']}d, "
        f"best day {payload['best_day']['date']} ({payload['best_day']['count']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
