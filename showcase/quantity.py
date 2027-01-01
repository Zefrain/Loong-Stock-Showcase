"""Source-independent quantity tolerance; missing facts stay unknown."""

from decimal import Decimal, InvalidOperation
from typing import Any, Iterable


RELATIVE_TOLERANCE = Decimal("0")  # Synthetic integer inputs must match exactly.


def _channel(values, expected):
    if not values or any(value is None for value in values):
        return None, None, None, False, False
    try:
        observed = [Decimal(str(value)) for value in values]
        if any(not value.is_finite() or value < 0 for value in observed):
            raise ValueError("minute quantities must be finite and nonnegative")
        total = sum(observed, Decimal(0))
        if expected is None:
            return float(total), None, None, False, False
        reference = Decimal(str(expected))
        if not reference.is_finite() or reference < 0:
            raise ValueError("daily quantity reference must be finite and nonnegative")
    except (InvalidOperation, TypeError) as error:
        raise ValueError("invalid minute or daily quantity") from error
    difference = total - reference
    exact = difference == 0
    relative = abs(difference) / reference if reference else (Decimal(0) if exact else None)
    accepted = exact or (relative is not None and relative <= RELATIVE_TOLERANCE)
    return (
        float(total),
        float(difference),
        float(relative) if relative is not None else None,
        exact,
        accepted,
    )


def compare_minute_quantities(rows: Iterable[dict[str, Any]], daily: dict[str, Any]):
    """Compare normalized shares/CNY after the caller validates scope and bars.

    Tolerance acceptance does not establish an absent interval had no trades,
    and does not establish price completeness or matching-level tick coverage.
    """
    bars = list(rows)
    result = {
        "relative_tolerance": float(RELATIVE_TOLERANCE),
        "comparison_policy": "same_scope_quantity_relative_error",
    }
    for name, field in (("volume", "v"), ("amount", "amount")):
        values = [
            row.get("volume", row.get("v")) if name == "volume" else row.get("amount")
            for row in bars
        ]
        total, difference, relative, exact, accepted = _channel(values, daily.get(field))
        result.update(
            {
                f"{name}_sum": total,
                f"daily_{name}": daily.get(field),
                f"{name}_difference": difference,
                f"{name}_relative_error": relative,
                f"{name}_exact": exact,
                f"{name}_verified": accepted,
            }
        )
    return result
