"""Replay synthetic observations and publish a local JSON report."""

import json
from pathlib import Path

from showcase.atomic_io import stage_atomic_write
from showcase.daily_metrics import daily_account_metrics
from showcase.quantity import compare_minute_quantities

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples" / "scenario.json"


def build_report(sample):
    """The quantity sample and the historical equity curve are separate inputs."""
    check = compare_minute_quantities(sample["bars"], sample["reference"])
    for field in ("volume", "amount"):
        if not check[f"{field}_verified"]:
            raise ValueError(f"{field} missing or inconsistent with reference")

    rows = daily_account_metrics(sample["equity"], sample["executions"])
    if not rows:
        raise ValueError("empty equity curve")
    return {
        "synthetic": True,
        "volume": check["volume_sum"],
        "amount": check["amount_sum"],
        "daily": rows,
    }


def publish(sample, target):
    report = build_report(sample)

    def write(path):
        text = json.dumps(report, indent=2, allow_nan=False)
        path.write_text(text + "\n", encoding="utf-8")

    with stage_atomic_write(target, write) as staged:
        if json.loads(staged.read_text(encoding="utf-8")) != report:
            raise ValueError("staged report differs from the computed result")
    return report


def main():
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    target = ROOT / "output" / "report.json"
    report = publish(sample, target)
    print("Loong-Stock | synthetic inputs | offline")
    print(f"Reconciled: volume={report['volume']:g}  amount={report['amount']:g}")
    print("Date      Closed  Wins  Win rate  Drawdown  Max drawdown")
    for row in report["daily"]:
        rate = row["win_rate_pct"]
        win = "n/a" if rate is None else f"{rate:.1f}%"
        print(
            f"{row['date']}  {row['closed_count']:>6}  {row['winning_count']:>4}  {win:>8}"
            f"  {row['current_drawdown_pct']:>7.2f}%  {row['max_drawdown_pct']:>11.2f}%"
        )
    print("Published: output/report.json")


if __name__ == "__main__":
    main()
