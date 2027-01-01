"""Recompute return and drawdown from published daily percentage series."""

import csv
from datetime import date
from pathlib import Path

from showcase.daily_metrics import daily_account_metrics


def summarize(curve):
    """Use the first close as the base, including for the running peak."""
    base = curve[0]["nav"]
    relative = [{"date": p["date"], "nav": p["nav"] / base} for p in curve]
    metrics = daily_account_metrics(relative, {})
    return (relative[-1]["nav"] - 1) * 100, metrics[-1]["max_drawdown_pct"]


def main():
    versions = ("v1.1.0", "v5.2.0")
    curves = {version: [] for version in versions}
    path = Path(__file__).parent / "history" / "equity.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            day = date.fromisoformat(row["date"]).isoformat()
            for version, curve in curves.items():
                value = row[f"{version}_return_pct"]
                if not value and not curve:
                    continue
                nav = 1 + float(value) / 100
                if nav <= 0 or (curve and day <= curve[-1]["date"]):
                    raise ValueError(f"invalid equity point for {version} at {day}")
                curve.append({"date": day, "nav": nav})
    if not all(curves.values()):
        raise ValueError("empty history")
    start = max(curve[0]["date"] for curve in curves.values())
    shared = {v: [p for p in curve if p["date"] >= start] for v, curve in curves.items()}
    calendars = {tuple(p["date"] for p in curve) for curve in shared.values()}
    if len(calendars) != 1 or not all(shared.values()):
        raise ValueError("unaligned history")
    print("Window  Version  First       Last        Points    Return    Max DD")
    for window, series in [("full", curves), ("shared", shared)]:
        for version, curve in series.items():
            gain, drawdown = summarize(curve)
            print(
                f"{window:6}  {version:7}  {curve[0]['date']}  {curve[-1]['date']}"
                f"  {len(curve):6}  {gain:+8.2f}%  {drawdown:7.2f}%"
            )


if __name__ == "__main__":
    main()
