import sys
from datetime import UTC, datetime, timedelta, tzinfo
from decimal import Decimal
from types import SimpleNamespace

import pytest

from metatrader.domain.analysis import pivots as pivots_module
from metatrader.domain.analysis.pivots import (
    ConfirmedPivot,
    ConfirmedPivotDetector,
    OHLCBar,
)

BASE = datetime(2026, 1, 1, tzinfo=UTC)


def bar(index: int, high: str, low: str, *, closed: bool = True) -> OHLCBar:
    high_value = Decimal(high)
    low_value = Decimal(low)
    open_close = min(max(Decimal("10"), low_value), high_value)
    return OHLCBar(
        BASE + timedelta(minutes=index),
        open_close,
        high_value,
        low_value,
        open_close,
        closed,
    )


def test_high_pivot_is_emitted_only_on_confirmation_bar() -> None:
    detector = ConfirmedPivotDetector(2)
    bars = [
        bar(0, "11", "9"),
        bar(1, "12", "8"),
        bar(2, "20", "10"),
        bar(3, "13", "8"),
    ]
    assert all(detector.update(item) == () for item in bars)
    result = detector.update(bar(4, "12", "9"))
    assert len(result) == 1
    pivot = result[0]
    assert (pivot.kind, pivot.price, pivot.pivot_index, pivot.confirmation_index) == (
        "high",
        Decimal("20"),
        2,
        4,
    )
    assert pivot.timestamp == bars[2].timestamp
    assert pivot.confirmation_timestamp == BASE + timedelta(minutes=4)


def test_low_pivot_and_simultaneous_high_low_pivots() -> None:
    detector = ConfirmedPivotDetector(1)
    detector.update(bar(0, "12", "9"))
    detector.update(bar(1, "12", "2"))
    low = detector.update(bar(2, "11", "8"))
    assert [item.kind for item in low] == ["low"]

    detector.reset()
    detector.update(bar(0, "12", "8"))
    detector.update(bar(1, "20", "1"))
    both = detector.update(bar(2, "13", "7"))
    assert [item.kind for item in both] == ["high", "low"]


def test_asymmetric_windows_and_configuration_properties() -> None:
    detector = ConfirmedPivotDetector(2, 1, allowed_equal_bars=1)
    assert detector.preceding_bars == 2
    assert detector.following_bars == 1
    assert detector.allowed_equal_bars == 1
    assert detector.confirmation_lag == 1
    for item in (bar(0, "9", "8"), bar(1, "11", "7"), bar(2, "20", "6")):
        assert detector.update(item) == ()
    result = detector.update(bar(3, "10", "7"))
    assert [item.pivot_index for item in result if item.kind == "high"] == [2]


def test_allowed_equal_high_plateau_uses_one_deterministic_midpoint() -> None:
    detector = ConfirmedPivotDetector(2, 2, allowed_equal_bars=1)
    emitted = []
    bars = (
        bar(0, "9", "8"),
        bar(1, "11", "7"),
        bar(2, "12", "6"),
        bar(3, "12", "7"),
        bar(4, "9", "8"),
        bar(5, "8", "7"),
        bar(6, "7", "6"),
    )
    for item in bars[:5]:
        emitted.extend(detector.update(item))
    assert not any(item.kind == "high" and item.price == Decimal("12") for item in emitted)
    emitted.extend(detector.update(bars[5]))
    emitted.extend(detector.update(bars[6]))
    high_pivots = [item for item in emitted if item.kind == "high" and item.price == Decimal("12")]
    assert len(high_pivots) == 1
    assert high_pivots[0].pivot_index == 2
    assert high_pivots[0].confirmation_index == 5


def test_allowed_equal_low_plateau_uses_one_deterministic_midpoint() -> None:
    detector = ConfirmedPivotDetector(2, 2, allowed_equal_bars=1)
    emitted = []
    bars = (
        bar(0, "12", "9"),
        bar(1, "13", "7"),
        bar(2, "14", "6"),
        bar(3, "13", "6"),
        bar(4, "12", "8"),
        bar(5, "11", "9"),
    )
    for item in bars:
        emitted.extend(detector.update(item))
    low_pivots = [item for item in emitted if item.kind == "low" and item.price == Decimal("6")]
    assert len(low_pivots) == 1
    assert low_pivots[0].pivot_index == 2
    assert low_pivots[0].confirmation_index == 5


def test_oversized_equal_plateau_is_rejected() -> None:
    detector = ConfirmedPivotDetector(1, 2, allowed_equal_bars=1)
    emitted = []
    for item in (
        bar(0, "8", "7"),
        bar(1, "12", "6"),
        bar(2, "12", "7"),
        bar(3, "12", "8"),
        bar(4, "10", "9"),
        bar(5, "9", "8"),
    ):
        emitted.extend(detector.update(item))
    assert not any(item.kind == "high" and item.price == Decimal("12") for item in emitted)


def test_equal_plateau_is_rejected_when_no_equal_bars_are_allowed() -> None:
    detector = ConfirmedPivotDetector(1, 1)
    detector.update(bar(0, "8", "7"))
    detector.update(bar(1, "12", "6"))
    detector.update(bar(2, "12", "7"))
    result = detector.update(bar(3, "10", "8"))
    assert not any(item.kind == "high" and item.price == Decimal("12") for item in result)


def test_non_pivot_window_and_confirmation_lag() -> None:
    detector = ConfirmedPivotDetector(1)
    assert detector.confirmation_lag == 1
    detector.update(bar(0, "10", "8"))
    detector.update(bar(1, "11", "7"))
    assert detector.update(bar(2, "12", "6")) == ()


def test_provisional_bar_cannot_confirm_or_advance_detector() -> None:
    detector = ConfirmedPivotDetector(1)
    provisional = bar(0, "12", "8", closed=False)
    with pytest.raises(ValueError, match="completed bars"):
        detector.update(provisional)
    assert detector.bars_seen == 0


def test_bar_closed_flag_must_be_boolean() -> None:
    with pytest.raises(TypeError, match="is_closed"):
        OHLCBar(BASE, Decimal("10"), Decimal("12"), Decimal("8"), Decimal("10"), 1)  # type: ignore[arg-type]


@pytest.mark.parametrize("preceding", [0, -1, True, 1.5, "2"])
def test_preceding_window_validation(preceding: object) -> None:
    with pytest.raises(ValueError, match="preceding_bars"):
        ConfirmedPivotDetector(preceding)  # type: ignore[arg-type]


@pytest.mark.parametrize("following", [0, -1, True, 1.5, "2"])
def test_following_window_validation(following: object) -> None:
    with pytest.raises(ValueError, match="following_bars"):
        ConfirmedPivotDetector(1, following)  # type: ignore[arg-type]


@pytest.mark.parametrize("allowed", [-1, True, 1.5, "1"])
def test_equal_plateau_allowance_validation(allowed: object) -> None:
    with pytest.raises(ValueError, match="allowed_equal_bars"):
        ConfirmedPivotDetector(1, allowed_equal_bars=allowed)  # type: ignore[arg-type]


def test_combined_window_cannot_exceed_platform_limit() -> None:
    with pytest.raises(ValueError, match="platform limit"):
        ConfirmedPivotDetector(sys.maxsize, 1)


def test_invalid_or_non_monotonic_input_does_not_advance_detector() -> None:
    detector = ConfirmedPivotDetector(1)
    with pytest.raises(TypeError, match="validated OHLCBar"):
        detector.update(object())  # type: ignore[arg-type]
    first = bar(0, "12", "8")
    detector.update(first)
    with pytest.raises(ValueError, match="strictly increasing"):
        detector.update(first)
    assert detector.bars_seen == 1
    detector.reset()
    assert detector.bars_seen == 0
    detector.update(bar(0, "12", "8"))
    detector.update(bar(1, "20", "1"))
    assert len(detector.update(bar(2, "13", "7"))) == 2


def test_bar_validation() -> None:
    with pytest.raises(TypeError, match="datetime"):
        OHLCBar("bad", Decimal("1"), Decimal("2"), Decimal("0"), Decimal("1"), True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="timezone-aware"):
        OHLCBar(datetime(2026, 1, 1), Decimal("1"), Decimal("2"), Decimal("0"), Decimal("1"), True)
    with pytest.raises(TypeError, match="Decimal"):
        OHLCBar(BASE, 1, Decimal("2"), Decimal("0"), Decimal("1"), True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="finite"):
        OHLCBar(BASE, Decimal("1"), Decimal("NaN"), Decimal("0"), Decimal("1"), True)
    with pytest.raises(ValueError, match="low <= open/close <= high"):
        OHLCBar(BASE, Decimal("3"), Decimal("2"), Decimal("0"), Decimal("1"), True)
    with pytest.raises(ValueError, match="low <= open/close <= high"):
        OHLCBar(BASE, Decimal("1"), Decimal("2"), Decimal("1.5"), Decimal("1.8"), True)


def test_confirmed_pivot_rejects_invalid_kind_time_price_and_indices() -> None:
    valid = {
        "kind": "high",
        "timestamp": BASE,
        "price": Decimal("12"),
        "confirmation_timestamp": BASE + timedelta(minutes=1),
        "pivot_index": 0,
        "confirmation_index": 1,
    }
    with pytest.raises(ValueError, match="kind"):
        ConfirmedPivot(**(valid | {"kind": "side"}))  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="datetime"):
        ConfirmedPivot(**(valid | {"timestamp": "bad"}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="timezone-aware"):
        ConfirmedPivot(**(valid | {"timestamp": datetime(2026, 1, 1)}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="precede"):
        ConfirmedPivot(**(valid | {"confirmation_timestamp": BASE}))
    with pytest.raises(ValueError, match="finite Decimal"):
        ConfirmedPivot(**(valid | {"price": Decimal("NaN")}))
    with pytest.raises(ValueError, match="non-negative integer"):
        ConfirmedPivot(**(valid | {"pivot_index": True}))
    with pytest.raises(ValueError, match="non-negative integer"):
        ConfirmedPivot(**(valid | {"pivot_index": -1}))
    with pytest.raises(ValueError, match="after pivot_index"):
        ConfirmedPivot(**(valid | {"confirmation_index": 0}))
    with pytest.raises(ValueError, match="after pivot_index"):
        ConfirmedPivot(**(valid | {"confirmation_index": -1}))
    with pytest.raises(ValueError, match="finite Decimal"):
        ConfirmedPivot(**(valid | {"price": 12}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="after pivot_index"):
        ConfirmedPivot(**(valid | {"confirmation_index": True}))


def test_confirmed_pivot_event_is_not_rewritten_by_later_bars() -> None:
    detector = ConfirmedPivotDetector(1, 1)
    detector.update(bar(0, "8", "6"))
    detector.update(bar(1, "20", "7"))
    first = detector.update(bar(2, "10", "8"))
    assert len(first) == 1
    confirmed = first[0]
    detector.update(bar(3, "9", "9"))
    detector.update(bar(4, "11", "8"))
    assert confirmed == first[0]
    assert (confirmed.pivot_index, confirmed.confirmation_index) == (1, 2)


def test_candidate_must_dominate_both_preceding_and_following_bars() -> None:
    cases = (
        ("high", (bar(0, "21", "8"), bar(1, "20", "7"), bar(2, "10", "9"))),
        ("high", (bar(0, "10", "8"), bar(1, "20", "7"), bar(2, "21", "9"))),
        ("low", (bar(0, "12", "0"), bar(1, "13", "1"), bar(2, "11", "5"))),
        ("low", (bar(0, "12", "5"), bar(1, "13", "1"), bar(2, "11", "0"))),
    )
    for kind, bars in cases:
        detector = ConfirmedPivotDetector(1)
        events = tuple(event for item in bars for event in detector.update(item))
        assert not any(event.kind == kind and event.pivot_index == 1 for event in events)


def test_plateau_without_enough_preceding_history_is_rejected() -> None:
    detector = ConfirmedPivotDetector(1, 1, allowed_equal_bars=1)
    events = []
    for item in (bar(0, "12", "8"), bar(1, "12", "9"), bar(2, "10", "10")):
        events.extend(detector.update(item))
    assert not any(event.kind == "high" and event.price == Decimal("12") for event in events)


def test_equal_plateau_at_window_start_does_not_wrap_to_newest_bar() -> None:
    detector = ConfirmedPivotDetector(1, 1, allowed_equal_bars=5)
    events = []
    for index, low in enumerate(("8", "9", "10")):
        events.extend(detector.update(bar(index, "12", low)))
    assert not any(event.kind == "high" and event.price == Decimal("12") for event in events)
    assert detector.bars_seen == 3


class _NoUTCOffset(tzinfo):
    def utcoffset(self, _dt: datetime | None) -> timedelta | None:
        return None

    def dst(self, _dt: datetime | None) -> timedelta | None:
        return None


def test_ohlc_bar_rejects_timezone_without_utc_offset() -> None:
    invalid_timestamp = datetime(2026, 1, 1, tzinfo=_NoUTCOffset())
    with pytest.raises(ValueError, match="timezone-aware"):
        OHLCBar(
            invalid_timestamp,
            Decimal("10"),
            Decimal("12"),
            Decimal("8"),
            Decimal("10"),
            True,
        )


@pytest.mark.parametrize("field", ["timestamp", "confirmation_timestamp"])
def test_confirmed_pivot_rejects_timezone_without_utc_offset(field: str) -> None:
    invalid_timestamp = datetime(2026, 1, 1, tzinfo=_NoUTCOffset())
    valid = {
        "kind": "high",
        "timestamp": BASE,
        "price": Decimal("12"),
        "confirmation_timestamp": BASE + timedelta(minutes=1),
        "pivot_index": 0,
        "confirmation_index": 1,
    }
    with pytest.raises(ValueError, match="timezone-aware"):
        ConfirmedPivot(**(valid | {field: invalid_timestamp}))  # type: ignore[arg-type]


def test_detector_accepts_window_equal_to_platform_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pivots_module, "sys", SimpleNamespace(maxsize=4))
    detector = ConfirmedPivotDetector(2, 1)
    assert detector._window.maxlen == 4


def test_detector_window_has_exact_bounded_capacity() -> None:
    detector = ConfirmedPivotDetector(2, 1, allowed_equal_bars=2)
    expected_capacity = 2 + 1 + 2 + 1
    assert detector._window.maxlen == expected_capacity


def test_equal_bar_before_preceding_window_does_not_reject_pivot() -> None:
    detector = ConfirmedPivotDetector(1, 1, allowed_equal_bars=1)
    bars = (
        bar(0, "20", "8"),
        bar(1, "10", "9"),
        bar(2, "20", "7"),
        bar(3, "11", "8"),
    )
    events = tuple(event for item in bars for event in detector.update(item))
    assert any(
        event.kind == "high" and event.price == Decimal("20") and event.pivot_index == 2
        for event in events
    )


def test_bars_older_than_preceding_window_do_not_affect_pivot() -> None:
    detector = ConfirmedPivotDetector(1, 1, allowed_equal_bars=1)
    bars = (
        bar(0, "21", "8"),
        bar(1, "10", "9"),
        bar(2, "20", "7"),
        bar(3, "11", "8"),
    )
    events = tuple(event for item in bars for event in detector.update(item))
    assert any(
        event.kind == "high" and event.price == Decimal("20") and event.pivot_index == 2
        for event in events
    )


@pytest.mark.parametrize(
    ("kind", "preceding", "following", "bars", "pivot_index"),
    [
        (
            "high",
            2,
            1,
            (bar(0, "20", "5"), bar(1, "10", "6"), bar(2, "20", "7"), bar(3, "11", "8")),
            2,
        ),
        (
            "high",
            1,
            2,
            (bar(0, "10", "8"), bar(1, "20", "7"), bar(2, "11", "8"), bar(3, "20", "9")),
            1,
        ),
        (
            "low",
            2,
            1,
            (bar(0, "30", "5"), bar(1, "31", "10"), bar(2, "32", "5"), bar(3, "33", "9")),
            2,
        ),
        (
            "low",
            1,
            2,
            (bar(0, "30", "10"), bar(1, "31", "5"), bar(2, "32", "9"), bar(3, "33", "5")),
            1,
        ),
    ],
)
def test_equal_prices_anywhere_in_comparison_windows_reject_pivots(
    kind: str,
    preceding: int,
    following: int,
    bars: tuple[OHLCBar, ...],
    pivot_index: int,
) -> None:
    detector = ConfirmedPivotDetector(preceding, following)
    events = tuple(event for item in bars for event in detector.update(item))
    assert not any(event.kind == kind and event.pivot_index == pivot_index for event in events)


@pytest.mark.parametrize(
    ("kind", "bars", "expected_price"),
    [
        (
            "high",
            (
                bar(0, "10", "5"),
                bar(1, "12", "6"),
                bar(2, "12", "7"),
                bar(3, "12", "8"),
                bar(4, "11", "9"),
            ),
            Decimal("12"),
        ),
        (
            "low",
            (
                bar(0, "30", "10"),
                bar(1, "31", "8"),
                bar(2, "32", "8"),
                bar(3, "33", "8"),
                bar(4, "34", "9"),
            ),
            Decimal("8"),
        ),
    ],
)
def test_plateau_midpoint_for_three_equal_bars(
    kind: str,
    bars: tuple[OHLCBar, ...],
    expected_price: Decimal,
) -> None:
    detector = ConfirmedPivotDetector(1, 1, allowed_equal_bars=2)
    events = tuple(event for item in bars for event in detector.update(item))
    pivots = [event for event in events if event.kind == kind and event.price == expected_price]
    assert len(pivots) == 1
    assert pivots[0].pivot_index == 2
    assert pivots[0].confirmation_index == 4


def test_confirmed_pivots_are_invariant_to_future_bar_mutations() -> None:
    bars = (
        bar(0, "10", "8"),
        bar(1, "12", "7"),
        bar(2, "11", "8"),
        bar(3, "9", "6"),
        bar(4, "10", "7"),
        bar(5, "13", "8"),
        bar(6, "11", "9"),
        bar(7, "10", "7"),
        bar(8, "12", "8"),
        bar(9, "9", "9"),
    )

    def collect(sequence: tuple[OHLCBar, ...]) -> tuple[ConfirmedPivot, ...]:
        detector = ConfirmedPivotDetector(1, 1)
        return tuple(event for item in sequence for event in detector.update(item))

    complete_events = collect(bars)
    assert complete_events

    for cutoff in range(3, len(bars)):
        expected_prefix_events = tuple(
            event for event in complete_events if event.confirmation_index < cutoff
        )
        assert collect(bars[:cutoff]) == expected_prefix_events

        mutated_future = tuple(
            bar(index, "1000", "999") if index % 2 == 0 else bar(index, "2", "1")
            for index in range(cutoff, len(bars))
        )
        mutated_events = collect(bars[:cutoff] + mutated_future)
        assert (
            tuple(event for event in mutated_events if event.confirmation_index < cutoff)
            == expected_prefix_events
        )

