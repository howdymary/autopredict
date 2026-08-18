"""Feature builders for live tennis match-state evidence."""

from __future__ import annotations

from typing import Any

from autopredict.ingestion.base import IngestionBatch


def build_sports_features(match_state_batch: IngestionBatch) -> dict[str, Any]:
    """Build a small deterministic tennis match-state feature payload."""

    records = match_state_batch.evidence
    win_probabilities = [
        float(record.payload["win_probability_p1"])
        for record in records
        if record.payload.get("win_probability_p1") is not None
    ]
    num_break_points = sum(1 for record in records if bool(record.payload.get("break_point")))
    num_tiebreaks = sum(1 for record in records if bool(record.payload.get("is_tiebreak")))
    num_live = sum(1 for record in records if record.payload.get("status") == "live")
    num_completed = sum(1 for record in records if record.payload.get("status") == "completed")
    num_retired = sum(
        1 for record in records if record.payload.get("event_status") in ("Retired", "Walk Over")
    )
    return {
        "num_matches": len(records),
        "num_live": num_live,
        "num_completed": num_completed,
        "num_retired": num_retired,
        "num_break_points": num_break_points,
        "has_break_point": num_break_points > 0,
        "num_tiebreaks": num_tiebreaks,
        "max_win_probability_p1": max(win_probabilities) if win_probabilities else 0.0,
        "has_win_probability": bool(win_probabilities),
    }
