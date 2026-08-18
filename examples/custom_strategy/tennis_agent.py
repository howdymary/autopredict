"""Observe-only tennis event-market walkthrough for the sports domain.

Vendor note: the ``sports`` domain and the Live Tennis API feed it consumes are
contributed by the Live Tennis API team (https://livetennisapi.com). Live Tennis
API is a live-tennis DATA provider, not a market or execution venue: this example
publishes live match STATE (score, server, break point, retirement status) as a
domain input to a strategy that trades tennis EVENT MARKETS on AutoPredict's
existing venue clients. Judge accordingly.

The default sports model is the production-safe market-implied no-edge model, so
this walkthrough is observe-only: it prints the neutral forecast and the resulting
HOLD decision. It never places a live order and never invents a fair value.

Run it with ``python examples/custom_strategy/run_tennis.py``.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add repository root to path for imports.
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from autopredict.core.types import MarketCategory, MarketState
from autopredict.domains.sports import SportsDomainAdapter, TennisSpecialistStrategy
from autopredict.evaluation import PredictionMarketBacktester, ResolvedMarketSnapshot
from autopredict.ingestion.sports import build_match_state_row, normalize_match_states
from autopredict.prediction_market import (
    PredictionMarketAgent,
    VenueConfig,
    VenueName,
)


def sample_live_matches() -> tuple[dict, ...]:
    """Return a couple of Live Tennis API-shaped live matches.

    In a real run these come from ``GET /matches?status=live`` (FREE tier). The
    ``win_probability_p1`` field is populated only on the ULTRA tier; it is left
    out here to show that break point and score alone already drive the feature
    bundle without it.
    """

    observed_at = datetime(2026, 8, 18, 13, 0, 0)
    return (
        {
            "id": 101,
            "tournament": "Example Open",
            "tour": "atp",
            "surface": "hard",
            "status": "live",
            "event_status": None,
            "observed_at": observed_at,
            # server 1 at 30, receiver (p2) at 40 -> receiver holds break point.
            "score": {"server": 1, "points": ["30", "40"], "is_tiebreak": False},
        },
        {
            "id": 102,
            "tournament": "Example Open",
            "tour": "wta",
            "surface": "hard",
            "status": "live",
            "event_status": "Retired",
            "observed_at": observed_at + timedelta(minutes=4),
            "score": {"server": None, "points": [None, None], "is_tiebreak": False},
        },
    )


def build_sports_bundle():
    """Turn sample live matches into a normalized sports domain bundle."""

    rows = [build_match_state_row(match) for match in sample_live_matches()]
    batch = normalize_match_states(rows)
    return SportsDomainAdapter.from_batches(match_state_batch=batch).build_bundle()


def run_walkthrough() -> None:
    """Print the observe-only neutral forecast and HOLD decision for a tennis market."""

    bundle = build_sports_bundle()

    print("=" * 72)
    print("SPORTS DOMAIN BUNDLE (from live tennis match state)")
    print("=" * 72)
    print(f"  domain:          {bundle.domain}")
    print(f"  market_family:   {bundle.metadata['market_family']}")
    print(f"  regime:          {bundle.metadata['regime']}")
    print(f"  feature_version: {bundle.metadata['feature_version']}")
    print("  features:")
    for key, value in sorted(bundle.features.items()):
        print(f"    {key}: {value}")

    # A tennis event market on the existing venue client. The market probability
    # is the venue's, not ours; the specialist stays neutral against it.
    market = MarketState(
        market_id="polymarket-tennis-example",
        question="Will player 1 win the Example Open match?",
        market_prob=0.58,
        expiry=datetime.now() + timedelta(hours=2),
        category=MarketCategory.SPORTS,
        best_bid=0.56,
        best_ask=0.60,
        bid_liquidity=200.0,
        ask_liquidity=200.0,
    )
    venue = VenueConfig(name=VenueName.POLYMARKET, fee_bps=10.0)

    backtester = PredictionMarketBacktester()
    result = backtester.run(
        PredictionMarketAgent(strategy=TennisSpecialistStrategy()),
        (
            ResolvedMarketSnapshot(
                market=market,
                venue=venue,
                outcome=1,
                metadata={"source": "tennis_example"},
                domain_bundle=bundle,
            ),
        ),
    )

    decision = result.decisions[0]
    forecast = result.forecasts[0]

    print("\n" + "=" * 72)
    print("OBSERVE-ONLY DECISION")
    print("=" * 72)
    print(f"  market_prob:     {market.market_prob}")
    print(f"  forecast_prob:   {forecast.probability}")
    print(f"  forecast_source: {forecast.metadata['forecast_source']}")
    print(f"  decision:        {decision.status.value}")
    print(f"  trades placed:   {len(result.trades)}")
    print(
        "\nThe default sports model returns the venue's own probability as a neutral"
        "\nno-edge forecast, so the specialist HOLDS. Wire a verified model to trade."
    )


if __name__ == "__main__":
    run_walkthrough()
