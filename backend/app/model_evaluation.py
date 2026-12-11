"""Public, aggregate-only evaluation contract for approved model bundles."""

import logging
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from .config import ROOT
from .pricing import DATA_HASH, MODEL_HASH
from .schemas import Schema, Text

LOG = logging.getLogger(__name__)
EVALUATION_ROOT = ROOT / 'ml_models' / 'evaluation'
RESEARCH_REPORT = Path(__file__).with_name('assets') / 'colab-listing-evaluation.json'
PROVIDERS = ('price', 'interval', 'damage', 'forecast')
SHA256 = r'^[a-f0-9]{64}$'


class Measure(Schema):
    label: Text
    value: float
    unit: Literal['INR', 'INR²', '%', 'ms', 'MiB', 's', 'count', 'score']


class Series(Schema):
    title: Text
    points: list[Measure] = Field(min_length=1, max_length=40)


class Evaluation(Schema):
    schema_version: Literal[1]
    model_version: Text
    model_sha256: str = Field(pattern=SHA256)
    protocol: Literal['internal_grouped_holdout', 'independent_holdout', 'temporal_holdout']
    dataset: Text
    target: Text
    training_samples: int = Field(gt=0)
    evaluation_samples: int = Field(gt=0)
    metrics: list[Measure] = Field(min_length=1, max_length=40)
    charts: list[Series] = Field(default_factory=list, max_length=10)
    limitations: list[Text] = Field(min_length=1, max_length=12)


class ResearchEvaluation(Schema):
    algorithm: Text
    price: Evaluation
    interval: Evaluation

    @model_validator(mode='after')
    def consistent_evidence(self):
        if (self.price.protocol != 'internal_grouped_holdout' or self.interval.protocol != self.price.protocol
                or self.price.model_sha256 != self.interval.model_sha256
                or self.interval.model_version != self.price.model_version + '-conformal'):
            raise ValueError('The research evaluations must describe the same held-out study.')
        return self


def published_evaluation(path: Path, status: dict) -> Evaluation | None:
    if status.get('state') != 'available' or not status.get('checksum') or not path.is_file():
        return None
    try:
        with path.open('rb') as content:
            data = content.read(96 * 1024 + 1)
        if len(data) > 96 * 1024:
            raise ValueError('Evaluation report exceeds the serving limit.')
        report = Evaluation.model_validate_json(data)
        if report.model_version == status.get('version') and report.model_sha256 == status['checksum']:
            return report
    except (OSError, ValueError):
        LOG.warning('Ignoring invalid public evaluation report for %s', path.stem)
    return None


def model_intelligence(state):
    result = {}
    for name in PROVIDERS:
        status = getattr(state, name).status()
        result[name] = {'status': status, 'evaluation': published_evaluation(EVALUATION_ROOT / f'{name}.json', status)}
    if result['price']['status'].get('checksum') == MODEL_HASH:
        data = state.original_price.data
        result['price']['dataset'] = {
            'name': 'CarDekho Used Car Dataset', 'currency': 'INR',
            'observations': len(data) if data is not None else None, 'sha256': DATA_HASH,
            'target': 'Historical advertised prices', 'algorithm': 'Original Random Forest',
        }
    try:
        result['research'] = ResearchEvaluation.model_validate_json(RESEARCH_REPORT.read_bytes())
    except (OSError, ValueError):
        LOG.warning('Public Colab research evidence could not be loaded.')
        result['research'] = None
    return result
