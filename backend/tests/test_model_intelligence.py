import json
from types import SimpleNamespace

import pytest

from app import model_evaluation
from app.price_bundle import BundleIntervals, IntervalFit
from app.pricing import MODEL_HASH, MODEL_VERSION
from app.providers import interval_results
from conftest import VEHICLE
from app.schemas import Vehicle


def test_model_intelligence_uses_only_matching_aggregate_evidence(client, monkeypatch, tmp_path):
    monkeypatch.setattr(model_evaluation, 'EVALUATION_ROOT', tmp_path)
    endpoint = '/api/v1/models/intelligence'
    initial = client.get(endpoint).json()
    assert initial['price']['status']['version'] == MODEL_VERSION
    assert initial['price']['dataset']['observations'] == 15411
    assert initial['price']['evaluation'] is None
    assert initial['research']['price']['evaluation_samples'] == 2284
    assert initial['research']['price']['model_sha256'] != initial['price']['status']['checksum']
    artifact = tmp_path / 'price.json'
    fixture = dict(schema_version=1, model_version=MODEL_VERSION, model_sha256='0' * 64,
                   protocol='independent_holdout', dataset='Test fixture', target='Test fixture',
                   training_samples=1, evaluation_samples=1, limitations=['API contract fixture'],
                   metrics=[{'label':'Fixture metric', 'value':0, 'unit':'score'}])
    artifact.write_text(json.dumps(fixture), encoding='utf-8')
    assert client.get(endpoint).json()['price']['evaluation'] is None
    fixture['model_sha256'] = MODEL_HASH
    artifact.write_text(json.dumps(fixture), encoding='utf-8')
    assert client.get(endpoint).json()['price']['evaluation']['metrics'] == fixture['metrics']
    fixture['private_rows'] = ['fixture']
    artifact.write_text(json.dumps(fixture), encoding='utf-8')
    assert client.get(endpoint).json()['price']['evaluation'] is None


def test_candidate_intervals_are_nested_and_checksum_bound():
    price = SimpleNamespace(manifest=SimpleNamespace(model_sha256=MODEL_HASH), version='fixture')
    compatible = IntervalFit(model_sha256=MODEL_HASH, calibration_size=20, radius_90=10, radius_95=20)
    adapter = BundleIntervals(price, compatible)
    intervals = interval_results(adapter, Vehicle(**VEHICLE), 100)
    assert [(item['coverage'], item['lower'], item['upper']) for item in intervals] == [(0.9, 90, 110), (0.95, 80, 120)]
    with pytest.raises(ValueError, match='nested intervals'):
        BundleIntervals(price, compatible.model_copy(update={'radius_95': 1}))
    with pytest.raises(ValueError, match='match the active model'):
        BundleIntervals(price, compatible.model_copy(update={'model_sha256': '0' * 64}))
