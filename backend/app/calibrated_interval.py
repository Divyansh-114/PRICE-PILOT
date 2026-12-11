"""Apply an independently computed split-conformal radius to the original forest."""

import math
from typing import Literal

from pydantic import Field, model_validator

from .config import ROOT
from .pricing import MODEL_HASH
from .providers import Unavailable
from .schemas import Interval, Schema, Text


class Calibration(Schema):
    schema_version: Literal[1]
    version: Text
    price_model_sha256: str
    dataset_id: Text
    coverage: float = Field(gt=0, lt=1)
    calibration_size: int = Field(gt=0)
    residual_quantile: float = Field(ge=0, le=1_000_000_000)
    evaluation_size: int = Field(gt=0)
    evaluated_coverage: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def validate_calibration(self):
        if self.price_model_sha256 != MODEL_HASH:
            raise ValueError("The calibration belongs to a different price model.")
        if math.ceil((self.calibration_size + 1) * self.coverage) > self.calibration_size:
            raise ValueError("The calibration sample is too small for the requested coverage.")
        return self


class ConformalInterval:
    def __init__(self, calibration: Calibration):
        self.calibration = calibration

    def status(self):
        return {"state": "available", "version": self.calibration.version, "message": "Split-conformal interval"}

    def interval(self, vehicle, prediction):
        fit = self.calibration
        return Interval(
            lower=max(0.0, prediction - fit.residual_quantile),
            upper=min(1_000_000_000, prediction + fit.residual_quantile),
            coverage=fit.coverage,
            model_version=fit.version,
        )


def create(settings):
    if settings.price_adapter:
        return Unavailable("This interval adapter requires the original Random Forest.", "error")
    artifact = ROOT / "ml_models" / "uncertainty" / "calibration.json"
    if not artifact.is_file():
        return Unavailable("A verified independent calibration artifact is required.")
    if artifact.stat().st_size > 16_384:
        return Unavailable("The calibration artifact exceeds its metadata limit.", "error")
    return ConformalInterval(Calibration.model_validate_json(artifact.read_bytes()))
