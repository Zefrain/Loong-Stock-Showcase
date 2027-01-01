'''Pure per-date funded-account metrics from canonical equity and executions.'''

import math


def _normalise_date(value, label):
    text = str(value).replace('-', '')
    if len(text) != 8 or not text.isdigit():
        raise ValueError(f'daily_metrics_unavailable: invalid_{label}')
    return text


def _finite_number(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'daily_metrics_unavailable: invalid_{label}') from None
    if not math.isfinite(number):
        raise ValueError(f'daily_metrics_unavailable: nonfinite_{label}')
    return number


def daily_account_metrics(equity_curve, executions, include_payoff_ratio=False):
    curve = []
    for point in equity_curve or []:
        if not isinstance(point, dict):
            raise ValueError('daily_metrics_unavailable: invalid_curve')
        date = _normalise_date(point.get('date'), 'date')
        nav = _finite_number(point.get('nav'), 'nav')
        curve.append((date, nav))
    if not curve:
        return []
    curve.sort(key=lambda item: item[0])
    for index in range(1, len(curve)):
        if curve[index][0] == curve[index - 1][0]:
            raise ValueError('daily_metrics_unavailable: duplicate_curve_date')

    closed = []
    for key, item in (executions or {}).items():
        if not isinstance(item, dict):
            raise ValueError('daily_metrics_unavailable: invalid_execution')
        if item.get('status') != 'matured':
            continue
        exit_date = item.get('exit_date')
        if exit_date is None:
            raise ValueError('daily_metrics_unavailable: missing_exit_date')
        exit_norm = _normalise_date(exit_date, 'exit_date')
        return_pct = _finite_number(item.get('return_pct'), 'return_pct')
        closed.append((exit_norm, return_pct))
    closed.sort(key=lambda item: item[0])

    peak = 1.0
    max_drawdown = 0.0
    closed_count = 0
    winning_count = 0
    positive_sum = 0.0
    negative_sum = 0.0
    positive_count = 0
    negative_count = 0
    index = 0
    rows = []
    for date, nav in curve:
        while index < len(closed) and closed[index][0] <= date:
            closed_count += 1
            return_pct = closed[index][1]
            if return_pct > 0.0:
                winning_count += 1
                positive_sum += return_pct
                positive_count += 1
            elif return_pct < 0.0:
                negative_sum += return_pct
                negative_count += 1
            index += 1
        if nav > peak:
            peak = nav
        current = (peak - nav) / peak * 100.0 if peak > 0.0 else 0.0
        if current > max_drawdown:
            max_drawdown = current
        row = {
            'date': date,
            'winning_count': winning_count,
            'closed_count': closed_count,
            'win_rate_pct': round(winning_count / closed_count * 100.0, 10) if closed_count else None,
            'current_drawdown_pct': round(current, 10),
            'max_drawdown_pct': round(max_drawdown, 10),
        }
        if include_payoff_ratio:
            row['payoff_ratio'] = (
                round(
                    (positive_sum / positive_count)
                    / abs(negative_sum / negative_count),
                    10,
                )
                if positive_count and negative_count
                else None
            )
        rows.append(row)
    return rows
