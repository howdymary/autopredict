"""Sports (live tennis) domain adapters."""

from autopredict.domains.sports.adapter import SportsDomainAdapter
from autopredict.domains.sports.model import (
    build_default_sports_model,
    sports_calibration_examples,
    sports_dataset,
    sports_evaluation_examples,
    sports_training_examples,
)
from autopredict.domains.sports.strategy import TennisSpecialistStrategy

__all__ = [
    "SportsDomainAdapter",
    "TennisSpecialistStrategy",
    "build_default_sports_model",
    "sports_calibration_examples",
    "sports_dataset",
    "sports_evaluation_examples",
    "sports_training_examples",
]
