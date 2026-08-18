"""Sports (live tennis) domain adapter for caller-provided match state.

Vendor note: this domain is contributed by the Live Tennis API team
(https://livetennisapi.com). It publishes live tennis match state (score,
server, break point, retirement/walkover/completed status) as an AutoPredict
domain so a strategy trading tennis EVENT MARKETS on the existing venue clients
can subscribe to it. It is a data input, not a market or execution venue; judge
accordingly.
"""

from __future__ import annotations

from autopredict.domains.base import DomainFeatureBundle
from autopredict.ingestion.base import IngestionBatch
from autopredict.ingestion.sports.features import build_sports_features


class SportsDomainAdapter:
    """Build a normalized tennis bundle from explicit match-state batches."""

    name = "sports"

    def __init__(self, *, match_state_batch: IngestionBatch) -> None:
        self.match_state_batch = match_state_batch

    @classmethod
    def from_batches(cls, *, match_state_batch: IngestionBatch) -> "SportsDomainAdapter":
        """Return an adapter over an observed tennis match-state batch."""

        return cls(match_state_batch=match_state_batch)

    def build_bundle(self) -> DomainFeatureBundle:
        match_state_batch = self.match_state_batch
        features = build_sports_features(match_state_batch)
        dominant_record = match_state_batch.evidence[-1]
        return DomainFeatureBundle(
            domain="sports",
            features=features,
            metadata={
                "domain": "sports",
                "market_family": str(dominant_record.metadata.get("market_family", "tennis")),
                "regime": str(dominant_record.metadata.get("regime", "in_play")),
                "feature_version": "sports.phase1",
            },
            evidence_ids=match_state_batch.record_ids,
        )
