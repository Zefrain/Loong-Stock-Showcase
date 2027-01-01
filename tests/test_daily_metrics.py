import pytest

from showcase.daily_metrics import daily_account_metrics


def test_ordinary_gain_loss_and_peak():
    curve = [
        {"date": "20240101", "nav": 1.0},
        {"date": "20240102", "nav": 1.1},
        {"date": "20240103", "nav": 1.05},
    ]
    executions = {
        "20240102": {"status": "matured", "exit_date": "20240102", "return_pct": 10.0},
        "20240103": {"status": "matured", "exit_date": "20240103", "return_pct": -5.0},
    }
    rows = daily_account_metrics(curve, executions)
    assert [row["date"] for row in rows] == ["20240101", "20240102", "20240103"]
    assert rows[0]["closed_count"] == 0
    assert rows[0]["win_rate_pct"] is None
    assert rows[1]["closed_count"] == 1
    assert rows[1]["winning_count"] == 1
    assert rows[1]["win_rate_pct"] == pytest.approx(100.0)
    assert rows[2]["closed_count"] == 2
    assert rows[2]["winning_count"] == 1
    assert rows[2]["win_rate_pct"] == pytest.approx(50.0)
    assert rows[2]["current_drawdown_pct"] == pytest.approx((1.1 - 1.05) / 1.1 * 100.0)
    assert rows[2]["max_drawdown_pct"] == pytest.approx((1.1 - 1.05) / 1.1 * 100.0)


def test_prior_date_and_today_and_cutoff():
    curve = [
        {"date": "20240110", "nav": 1.0},
        {"date": "20240111", "nav": 1.0},
        {"date": "20240112", "nav": 1.0},
    ]
    executions = {
        "a": {"status": "matured", "exit_date": "20240109", "return_pct": 1.0},
        "b": {"status": "matured", "exit_date": "20240111", "return_pct": 2.0},
        "c": {"status": "matured", "exit_date": "20240113", "return_pct": 3.0},
    }
    rows = daily_account_metrics(curve, executions)
    assert rows[0]["closed_count"] == 1
    assert rows[1]["closed_count"] == 2
    assert rows[2]["closed_count"] == 2


def test_non_matured_missing_optional_fields_are_ignored():
    curve = [{"date": "20240101", "nav": 1.0}]
    executions = {
        "a": {"status": "no_cash"},
        "b": {"status": "floating"},
        "c": {"status": "pending_entry"},
        "d": {"status": "unavailable"},
    }
    rows = daily_account_metrics(curve, executions)
    assert rows[0]["closed_count"] == 0
    assert rows[0]["winning_count"] == 0
    assert rows[0]["win_rate_pct"] is None


def test_payoff_ratio_is_opt_in_and_uses_matured_exits_through_each_date():
    curve = [
        {"date": "20240101", "nav": 1.0},
        {"date": "20240102", "nav": 1.0},
        {"date": "20240103", "nav": 1.0},
        {"date": "20240104", "nav": 1.0},
        {"date": "20240105", "nav": 1.0},
    ]
    executions = {
        "positive_one": {"status": "matured", "exit_date": "20240101", "return_pct": 10.0},
        "negative_one": {"status": "matured", "exit_date": "20240102", "return_pct": -5.0},
        "zero": {"status": "matured", "exit_date": "20240103", "return_pct": 0.0},
        "positive_two": {"status": "matured", "exit_date": "20240104", "return_pct": 20.0},
        "future": {"status": "matured", "exit_date": "20240106", "return_pct": 100.0},
        "floating": {"status": "floating", "exit_date": "20240101", "return_pct": 50.0},
    }

    default_rows = daily_account_metrics(curve, executions)
    assert all(
        set(row)
        == {
            "date",
            "winning_count",
            "closed_count",
            "win_rate_pct",
            "current_drawdown_pct",
            "max_drawdown_pct",
        }
        for row in default_rows
    )

    rows = daily_account_metrics(curve, executions, include_payoff_ratio=True)
    assert [row["closed_count"] for row in rows] == [1, 2, 3, 4, 4]
    assert [row["winning_count"] for row in rows] == [1, 1, 1, 2, 2]
    assert [row.get("payoff_ratio") for row in rows] == [
        None,
        2.0,
        2.0,
        3.0,
        3.0,
    ]

    one_sided = daily_account_metrics(
        [{"date": "20240101", "nav": 1.0}],
        {"only_winner": {"status": "matured", "exit_date": "20240101", "return_pct": 1.0}},
        include_payoff_ratio=True,
    )
    assert one_sided[0]["payoff_ratio"] is None


def test_invalid_or_nonfinite_inputs_raise_value_error():
    with pytest.raises(ValueError):
        daily_account_metrics([{"date": "20240101", "nav": float("nan")}], {})
    with pytest.raises(ValueError):
        daily_account_metrics(
            [{"date": "20240101", "nav": 1.0}],
            {"a": {"status": "matured", "exit_date": "20240101", "return_pct": float("inf")}},
        )
    with pytest.raises(ValueError):
        daily_account_metrics(
            [{"date": "20240101", "nav": 1.0}],
            {"a": {"status": "matured", "exit_date": "20240101", "return_pct": None}},
        )


def test_different_nav_peaks():
    curve = [
        {"date": "20240101", "nav": 1.0},
        {"date": "20240102", "nav": 0.95},
        {"date": "20240103", "nav": 1.2},
        {"date": "20240104", "nav": 1.1},
    ]
    rows = daily_account_metrics(curve, {})
    assert rows[1]["current_drawdown_pct"] == pytest.approx(5.0)
    assert rows[2]["current_drawdown_pct"] == pytest.approx(0.0)
    assert rows[3]["current_drawdown_pct"] == pytest.approx((1.2 - 1.1) / 1.2 * 100.0)
    assert rows[3]["max_drawdown_pct"] == pytest.approx((1.2 - 1.1) / 1.2 * 100.0)
