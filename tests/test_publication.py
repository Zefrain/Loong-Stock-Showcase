"""Exercise the public example with both valid and incomplete inputs."""

import json

import pytest

from demo import SAMPLE, publish
from showcase.atomic_io import stage_atomic_write
from showcase.quantity import compare_minute_quantities


@pytest.fixture
def sample():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


def test_report_is_an_as_of_view(tmp_path, sample):
    target = tmp_path / "report.json"
    publish(sample, target)
    saved = json.loads(target.read_text(encoding="utf-8"))
    assert saved["volume"] == 60 and saved["amount"] == 610
    first, second, third, _, last = saved["daily"]
    assert first["win_rate_pct"] is None
    assert second["win_rate_pct"] == 100
    assert third["current_drawdown_pct"] == 3
    assert last["closed_count"] == 2 and last["win_rate_pct"] == 50
    assert last["current_drawdown_pct"] == 0 and last["max_drawdown_pct"] == 3


@pytest.mark.parametrize("field, value", [("amount", None), ("amount", 0), ("volume", 11)])
def test_rejected_update_preserves_previous_bytes(tmp_path, sample, field, value):
    target = tmp_path / "report.json"
    publish(sample, target)
    previous = target.read_bytes()
    sample["bars"][0][field] = value
    with pytest.raises(ValueError, match=field):
        publish(sample, target)
    assert target.read_bytes() == previous
    assert list(tmp_path.iterdir()) == [target]


def test_missing_amount_is_not_zero():
    actual = compare_minute_quantities([{"volume": 0, "amount": None}], {"v": 0, "amount": 0})
    assert actual["volume_verified"]
    assert actual["amount_sum"] is None
    assert not actual["amount_verified"]


def test_abort_after_writing_before_replace(tmp_path):
    target = tmp_path / "report.json"
    target.write_bytes(b"old")
    with pytest.raises(RuntimeError, match="rejected"):
        with stage_atomic_write(target, lambda path: path.write_bytes(b"new")) as staged:
            assert staged.read_bytes() == b"new"
            assert target.read_bytes() == b"old"
            raise RuntimeError("rejected")
    assert target.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [target]
