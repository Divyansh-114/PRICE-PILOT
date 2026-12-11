"""Opt-in serving for reviewed scikit-learn bundles exported from Colab."""
import hashlib
from pathlib import Path
from typing import Literal

import joblib
import numpy as np
import pandas as pd
import sklearn
from pydantic import Field
from sklearn.pipeline import Pipeline

from .config import ROOT
from .pricing import LABELS
from .providers import Unavailable
from .schemas import Interval, Schema, Text, Vehicle

FEATURES = tuple(Vehicle.model_fields)
SHA256 = r'^[a-f0-9]{64}$'
BUNDLE = ROOT / 'ml_models' / 'price'
MAX_BYTES = 32 * 1024 * 1024


class PriceManifest(Schema):
    schema_version: Literal[1]
    version: Text
    model_sha256: str = Field(pattern=SHA256)
    sklearn_version: Text
    algorithm: Text
    target: Literal['advertised_price_inr']
    features: tuple[str, ...]
    reference: Vehicle


class IntervalFit(Schema):
    model_sha256: str = Field(pattern=SHA256)
    calibration_size: int = Field(ge=19)
    radius_90: float = Field(ge=0, le=1_000_000_000)
    radius_95: float = Field(ge=0, le=1_000_000_000)


def read_metadata(path: Path, schema):
    with path.open('rb') as source:
        contents = source.read(16_385)
    if len(contents) > 16_384:
        raise ValueError('Model metadata exceeds the serving size limit.')
    return schema.model_validate_json(contents)


class BundlePrice:
    def __init__(self, model: Pipeline, manifest: PriceManifest):
        self.model, self.manifest = model, manifest
        self.version = manifest.version

    def status(self):
        return {'state': 'available', 'version': self.version, 'checksum': self.manifest.model_sha256,
                'message': self.manifest.algorithm, 'target': self.manifest.target}

    def predict(self, vehicles):
        if any(vehicle.fuel_type.casefold() == 'electric' for vehicle in vehicles):
            raise ValueError('This candidate has no validated electric-vehicle estimates.')
        frame = pd.DataFrame([vehicle.model_dump() for vehicle in vehicles], columns=FEATURES)
        values = np.asarray(self.model.predict(frame), dtype=float)
        if values.shape != (len(vehicles),) or not np.isfinite(values).all():
            raise ValueError('Model returned an invalid price.')
        return np.clip(values, 1, 1_000_000_000).tolist()

    def explain(self, vehicle, price):
        reference = self.manifest.reference
        path = [reference]
        for name in FEATURES:
            path.append(path[-1].model_copy(update={name: getattr(vehicle, name)}))
        estimates = self.predict(path)
        return {'method': 'Sequential feature contributions', 'baseline': estimates[0],
                'factors': [{'name': LABELS[name], 'value': right - left}
                            for name, left, right in zip(FEATURES, estimates, estimates[1:])]}


class BundleIntervals:
    def __init__(self, price, fit):
        if fit.model_sha256 != price.manifest.model_sha256 or fit.radius_90 > fit.radius_95:
            raise ValueError('Calibration must match the active model and produce nested intervals.')
        self.price, self.fit = price, fit
        self.version = f'{price.version[:89]}-conformal'

    def status(self):
        return {'state': 'available', 'version': self.version, 'checksum': self.fit.model_sha256,
                'message': 'Split conformal calibration on an internal listing-price holdout'}

    def intervals(self, vehicle, prediction):
        return [Interval(lower=max(0, prediction - radius), upper=min(1_000_000_000, prediction + radius),
                         coverage=coverage, model_version=self.version)
                for coverage, radius in ((0.90, self.fit.radius_90), (0.95, self.fit.radius_95))]

    def interval(self, vehicle, prediction):
        return self.intervals(vehicle, prediction)[0]


def load_bundle(directory: Path, approved_sha256: str):
    """The independent deployment pin is the trust boundary for deserialization."""
    manifest = read_metadata(directory / 'manifest.json', PriceManifest)
    if (manifest.features != FEATURES or manifest.sklearn_version != sklearn.__version__
            or manifest.model_sha256 != approved_sha256):
        raise ValueError('Model schema, library version, or deployment checksum does not match.')
    with (directory / 'model.joblib').open('rb') as source:
        if source.seek(0, 2) > MAX_BYTES:
            raise ValueError('Price bundle exceeds the preview size budget.')
        source.seek(0)
        if hashlib.file_digest(source, 'sha256').hexdigest() != manifest.model_sha256:
            raise ValueError('Price bundle checksum mismatch.')
        source.seek(0)
        model = joblib.load(source)
    if not isinstance(model, Pipeline) or tuple(model.feature_names_in_) != FEATURES:
        raise ValueError('Bundle does not accept the expected vehicle inputs.')
    return BundlePrice(model, manifest)


def create(settings):
    return load_bundle(BUNDLE, settings.price_model_sha256)


def default_intervals(price):
    artifact = BUNDLE / 'calibration.json'
    if isinstance(price, BundlePrice) and artifact.is_file():
        try:
            return BundleIntervals(price, read_metadata(artifact, IntervalFit))
        except (ValueError, OSError):
            return Unavailable('Calibration does not match the active price bundle.', 'error')
    return Unavailable('Calibrated intervals require a reviewed calibration artifact.')
