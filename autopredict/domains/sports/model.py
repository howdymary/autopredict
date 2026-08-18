"""Default sports (tennis) model.

AutoPredict does not bundle offline tennis examples as product data. The default
model is a neutral market-implied fallback until a verified model is configured
explicitly, so a packaged example never masquerades as production alpha. The
Live Tennis API supplies live match STATE; it does not ship a proven fair-value
model, which is exactly why the neutral no-edge default is the honest one here.
"""

from __future__ import annotations

from functools import lru_cache

from autopredict.domains.modeling import (
    MarketImpliedNoEdgeModel,
    QuestionConditionedDataset,
    QuestionConditionedExample,
)


@lru_cache(maxsize=1)
def sports_dataset() -> QuestionConditionedDataset:
    """Return the configured sports dataset metadata."""

    return QuestionConditionedDataset(
        name="no_verified_sports_dataset",
        version="none",
        domain="sports",
        examples_by_split={},
    )


def sports_training_examples() -> tuple[QuestionConditionedExample, ...]:
    """Return offline training examples for sports."""

    return sports_dataset().split_examples("train")


def sports_calibration_examples() -> tuple[QuestionConditionedExample, ...]:
    """Return held-out calibration examples for sports."""

    return sports_dataset().split_examples("calibration")


def sports_evaluation_examples() -> tuple[QuestionConditionedExample, ...]:
    """Return held-out evaluation examples for sports."""

    return sports_dataset().split_examples("evaluation")


@lru_cache(maxsize=1)
def build_default_sports_model() -> MarketImpliedNoEdgeModel:
    """Return the production-safe neutral sports model."""

    return MarketImpliedNoEdgeModel("sports_market_implied_no_edge", "sports")
