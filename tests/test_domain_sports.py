"""Tests for the sports (live tennis) domain adapter and specialist strategy."""

from __future__ import annotations

from datetime import datetime, timedelta

from autopredict.core.types import MarketCategory, MarketState
from autopredict.domains import (
    DomainFeatureBundle,
    RoutedSpecialistStrategy,
    SportsDomainAdapter,
    TennisSpecialistStrategy,
)
from autopredict.evaluation import PredictionMarketBacktester, ResolvedMarketSnapshot
from autopredict.ingestion.sports import normalize_match_states
from autopredict.prediction_market import (
    DecisionStatus,
    PredictionMarketAgent,
    VenueConfig,
    VenueName,
    create_default_registry,
)
from tests.domain_rows import sports_match_state_rows


def _sports_bundle() -> DomainFeatureBundle:
    return SportsDomainAdapter.from_batches(
        match_state_batch=normalize_match_states(sports_match_state_rows()),
    ).build_bundle()


def _market(market_id: str, market_prob: float) -> MarketState:
    return MarketState(
        market_id=market_id,
        question=f"Will {market_id} resolve YES?",
        market_prob=market_prob,
        expiry=datetime.now() + timedelta(days=1),
        category=MarketCategory.SPORTS,
        best_bid=max(market_prob - 0.02, 0.01),
        best_ask=min(market_prob + 0.02, 0.99),
        bid_liquidity=200.0,
        ask_liquidity=200.0,
    )


def test_sports_adapter_emits_required_labels_and_features() -> None:
    """The sports adapter should emit a bundle with required metadata labels."""

    bundle = _sports_bundle()

    assert isinstance(bundle, DomainFeatureBundle)
    assert bundle.domain == "sports"
    assert bundle.metadata["domain"] == "sports"
    assert bundle.metadata["market_family"] == "tennis"
    assert bundle.metadata["regime"]
    assert bundle.metadata["feature_version"] == "sports.phase1"
    features, metadata = bundle.as_snapshot_inputs()
    assert features["num_matches"] == 2
    assert metadata["market_family"] == "tennis"


def test_default_registry_includes_tennis_specialist() -> None:
    """The default scaffold registry should expose the tennis specialist."""

    registry = create_default_registry()

    assert "tennis_specialist" in registry.names()


def test_tennis_specialist_holds_with_neutral_market_implied_default_model() -> None:
    """The default production model should not trade without verified edge data."""

    venue = VenueConfig(name=VenueName.POLYMARKET, fee_bps=10.0)
    backtester = PredictionMarketBacktester()

    result = backtester.run(
        PredictionMarketAgent(strategy=TennisSpecialistStrategy()),
        (
            ResolvedMarketSnapshot(
                market=_market("tennis-market", 0.42),
                venue=venue,
                outcome=1,
                metadata={"source": "unit_test"},
                domain_bundle=_sports_bundle(),
            ),
        ),
    )

    assert result.decisions[0].status == DecisionStatus.HOLD
    assert result.decisions[0].metadata["domain"] == "sports"
    assert result.forecasts[0].metadata["forecast_source"] == "market_implied_no_edge"
    assert result.forecasts[0].probability == 0.42
    assert result.trades == ()


def test_routed_strategy_dispatches_sports_markets_to_tennis_specialist() -> None:
    """Sports-labeled markets should use the tennis specialist rather than generic."""

    venue = VenueConfig(name=VenueName.POLYMARKET, fee_bps=10.0)
    backtester = PredictionMarketBacktester()

    result = backtester.run(
        PredictionMarketAgent(strategy=RoutedSpecialistStrategy()),
        (
            ResolvedMarketSnapshot(
                market=_market("tennis-routed", 0.55),
                venue=venue,
                outcome=1,
                metadata={"source": "unit_test"},
                domain_bundle=_sports_bundle(),
            ),
        ),
    )

    assert result.decisions[0].status == DecisionStatus.HOLD
    assert result.forecasts[0].metadata["domain"] == "sports"
    assert result.forecasts[0].metadata["forecast_source"] == "market_implied_no_edge"
    assert result.trades == ()
