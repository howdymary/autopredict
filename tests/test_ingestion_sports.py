"""Tests for sports (live tennis) ingestion normalization."""

from __future__ import annotations

from datetime import datetime

import pytest

from autopredict.ingestion.sports import (
    build_match_state_row,
    build_sports_features,
    derive_break_point,
    normalize_match_states,
)
from tests.domain_rows import sports_match_state_rows


def test_sports_ingestion_normalizes_rows() -> None:
    """Observed match-state rows should normalize into a shared sports batch."""

    batch = normalize_match_states(sports_match_state_rows())

    assert batch.source.domain == "sports"
    assert batch.source.name == "sports.match_state"
    assert len(batch.records) == 2
    assert batch.records[0].payload["win_probability_p1"] == pytest.approx(0.72)
    assert batch.records[-1].payload["event_status"] == "Retired"


def test_sports_feature_builder_emits_stable_values() -> None:
    """Feature extraction should be deterministic for provided match state."""

    features = build_sports_features(normalize_match_states(sports_match_state_rows()))

    assert features["num_matches"] == 2
    assert features["num_live"] == 2
    assert features["num_retired"] == 1
    assert features["num_break_points"] == 1
    assert features["has_break_point"] is True
    assert features["num_tiebreaks"] == 0
    assert features["max_win_probability_p1"] == pytest.approx(0.72)
    assert features["has_win_probability"] is True


def test_break_point_rule_matches_documented_derivation() -> None:
    """Break point holds at AD, or receiver 40 vs server 0/15/30; never in a tiebreak."""

    # server=1, receiver (p2) at 40, server at 30 -> break point.
    assert derive_break_point(["30", "40"], server=1, is_tiebreak=False) is True
    # server=2, receiver (p1) at AD -> break point.
    assert derive_break_point(["AD", "40"], server=2, is_tiebreak=False) is True
    # 40-40 (deuce) is not a break point.
    assert derive_break_point(["40", "40"], server=1, is_tiebreak=False) is False
    # Never in a tiebreak.
    assert derive_break_point(["6", "5"], server=1, is_tiebreak=True) is False
    # Unknown server / points -> false, not fabricated.
    assert derive_break_point(["40", "AD"], server=None, is_tiebreak=False) is False
    assert derive_break_point([None, None], server=1, is_tiebreak=False) is False


def test_build_match_state_row_maps_live_tennis_api_match() -> None:
    """A raw Live Tennis API match maps into a normalizable row with derived break point."""

    match = {
        "id": 555,
        "tournament": "Sample Cup",
        "tour": "atp",
        "surface": "clay",
        "status": "live",
        "event_status": None,
        "observed_at": datetime(2026, 8, 18, 14, 0, 0),
        "score": {
            "server": 2,
            "points": ["15", "AD"],
            "is_tiebreak": False,
            "win_probability_p1": 0.4,
        },
    }

    row = build_match_state_row(match)
    batch = normalize_match_states((row,))

    assert row["record_id"] == "555"
    # server=2 => receiver is p1 at "15"; p2 (server) at "AD" => not a break point against server.
    assert row["payload"]["break_point"] is False
    assert row["metadata"]["market_family"] == "tennis"
    assert batch.records[0].payload["match_id"] == 555
