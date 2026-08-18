"""Live tennis match-state normalization.

The rows normalized here describe live tennis matches. They can come from any
authorized provider; :func:`build_match_state_row` maps one match object from
the Live Tennis API (https://livetennisapi.com, vendor-authored — this adapter
is contributed by the Live Tennis API team, judge accordingly) into the shared
row shape, deriving break-point state locally per the documented rule.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from autopredict.ingestion.base import EvidenceRecord, IngestionBatch, SourceConfig

MATCH_STATE_SOURCE = SourceConfig(name="sports.match_state", version="v1")

_STATUS_REGIME = {
    "live": "in_play",
    "upcoming": "scheduled",
    "completed": "settled",
    "cancelled": "settled",
}


def derive_break_point(
    points: Sequence[Any] | None,
    server: int | None,
    is_tiebreak: bool,
) -> bool:
    """Return whether the receiver currently holds break point.

    Break point is true when the receiver is at ``AD`` (advantage) or at ``40``
    while the server is at ``0``/``15``/``30``. It is never true in a tiebreak,
    and it is false whenever the server or the point strings are unknown. This
    mirrors the derivation documented for the Live Tennis API score object.
    """

    if is_tiebreak or server not in (1, 2) or not points:
        return False
    server_index = server - 1
    receiver_index = 1 - server_index
    if len(points) <= max(server_index, receiver_index):
        return False
    server_point = points[server_index]
    receiver_point = points[receiver_index]
    if server_point is None or receiver_point is None:
        return False
    if receiver_point == "AD":
        return True
    return receiver_point == "40" and server_point in ("0", "15", "30")


def build_match_state_row(match: Mapping[str, Any]) -> dict[str, Any]:
    """Map one Live Tennis API match object into a normalized match-state row.

    ``match`` is a single item from ``GET /matches?status=live`` (FREE tier) or
    the embedded ``score`` on ``GET /matches/{matchId}``. Only the fields used
    for feature building are copied. ``win_probability_p1`` is an ULTRA-tier
    field on the score object; it stays ``None`` on lower tiers rather than
    being fabricated.
    """

    score = match.get("score") or {}
    server = score.get("server")
    points = score.get("points")
    is_tiebreak = bool(score.get("is_tiebreak", False))
    status = str(match.get("status", "live"))
    event_status = match.get("event_status")
    payload = {
        "match_id": match.get("id"),
        "tournament": match.get("tournament"),
        "tour": match.get("tour"),
        "surface": match.get("surface"),
        "status": status,
        "event_status": event_status,
        "server": server,
        "points": list(points) if isinstance(points, (list, tuple)) else None,
        "is_tiebreak": is_tiebreak,
        "break_point": derive_break_point(points, server, is_tiebreak),
        "win_probability_p1": score.get("win_probability_p1"),
    }
    regime = _STATUS_REGIME.get(status, "in_play")
    if event_status in ("Retired", "Walk Over"):
        regime = "retirement"
    return {
        "record_id": str(match.get("id")),
        "observed_at": match.get("observed_at"),
        "payload": payload,
        "metadata": {"market_family": "tennis", "regime": regime},
    }


def normalize_match_states(
    rows: Sequence[dict[str, Any]],
    *,
    source_config: SourceConfig = MATCH_STATE_SOURCE,
) -> IngestionBatch:
    """Normalize match-state rows into the shared ingestion batch shape."""

    evidence = tuple(
        EvidenceRecord(
            source=MATCH_STATE_SOURCE.name,
            record_id=str(row["record_id"]),
            observed_at=row["observed_at"],
            payload=dict(row["payload"]),
            metadata={
                "record_type": "match_state",
                **dict(row.get("metadata", {})),
            },
        )
        for row in rows
    )
    return IngestionBatch(
        source_config=source_config,
        evidence=evidence,
        metadata={"domain": "sports"},
    )
