from datetime import datetime, timezone
import json
from types import SimpleNamespace

import httpx
import numpy as np
from PIL import Image
import pytest

from app.calibrated_interval import Calibration, ConformalInterval
from app.config import Settings
from app.forecast import AgeMileageScenario
from app.gemma import GEMMA_API_URL, GemmaChat
from app.onnx_damage import DetectorManifest, OnnxDamage
from app.pricing import MODEL_HASH
from app.providers import assistant_tools
from conftest import VEHICLE


def test_age_and_mileage_scenario_matches_the_unchanged_forest(client, real_price, monkeypatch):
    monkeypatch.setitem(client.app.state._state, "forecast", AgeMileageScenario(real_price))
    response = client.post("/api/v1/depreciation/predict", json={"vehicle": VEHICLE, "years": 2, "annual_km": 15000})
    assert response.status_code == 200, response.text
    scenario = response.json()
    assert scenario["method"] == "age_mileage_scenario"
    year = datetime.now(timezone.utc).year
    assert [point["year"] for point in scenario["points"]] == [year, year + 1, year + 2]
    assert scenario["points"][0]["value"] == 930180

    invalid = client.post("/api/v1/depreciation/predict", json={"vehicle": VEHICLE, "years": 10, "annual_km": 1_000_000})
    assert invalid.status_code == 422
    assert "model’s recorded age or distance range" in invalid.json()["detail"]


def test_gemma_uses_native_endpoint_with_validated_allowlisted_tools(monkeypatch):
    httpx_client = httpx.Client

    def respond(request):
        payload = json.loads(request.content)
        assert str(request.url) == GEMMA_API_URL + "/models/gemma-4-31b-it:generateContent"
        assert request.headers["x-goog-api-key"] == "test-key"
        assert payload["contents"][-1]["role"] == "user"
        assert all("functionDeclarations" in group for group in payload["tools"])
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [
            {"functionCall": {"name": "loan_emi", "args": {
                "vehicle_price": 660000, "down_payment": 60000, "annual_rate": 0, "months": 60,
            }}},
            {"functionCall": {"name": "unknown", "args": {}}},
            {"functionCall": {"name": "loan_emi", "args": {
                "vehicle_price": 100, "down_payment": 200, "annual_rate": 0, "months": 60,
            }}},
            {"text": "Hidden reasoning", "thought": True},
        ]}}]})

    monkeypatch.setattr(httpx, "Client", lambda **options: httpx_client(transport=httpx.MockTransport(respond), **options))
    config = Settings(llm_url=GEMMA_API_URL, llm_model="gemma-4-31b-it", llm_key="test-key", _env_file=None)
    chat = GemmaChat(config)
    reply = chat.answer([{"role": "user", "content": "Calculate the loan payment."}], assistant_tools(None, None, None, config))
    assert reply["message"] == "See the application results below."
    assert len(reply["results"]) == 1
    assert reply["results"][0]["tool"] == "loan_emi"
    assert reply["results"][0]["data"]["monthly"] == 10000


def test_interval_requires_compatible_independent_calibration_metadata():
    fields = dict(schema_version=1, version="fixture-interval", price_model_sha256=MODEL_HASH,
                  dataset_id="fixture-only", coverage=0.9, calibration_size=20, residual_quantile=50000,
                  evaluation_size=10, evaluated_coverage=0.9)
    assert ConformalInterval(Calibration(**fields)).interval(None, 30000).model_dump() == {
        "lower": 0, "upper": 80000, "coverage": 0.9, "model_version": "fixture-interval",
    }
    with pytest.raises(ValueError, match="different price model"):
        Calibration(**(fields | {"price_model_sha256": "wrong"}))
    with pytest.raises(ValueError, match="too small"):
        Calibration(**(fields | {"calibration_size": 3}))


def test_damage_adapter_unletterboxes_verified_detection_shape(monkeypatch, tmp_path):
    provider = OnnxDamage(tmp_path / "fixture.onnx", DetectorManifest(
        schema_version=1, version="fixture-damage", sha256="a" * 64, labels=["dent"],
        input_size=200, confidence_threshold=0.5,
    ))

    class FixtureSession:
        def get_inputs(self):
            return [SimpleNamespace(name="image")]

        def run(self, outputs, inputs):
            assert inputs["image"].shape == (1, 3, 200, 200)
            assert inputs["image"].dtype == np.float32
            return [np.array([[0.25, 0.3, 0.75, 0.7, 0.8, 0], [0.25, 0.3, 0.75, 0.7, 0.3, 0]])]

    monkeypatch.setattr(provider, "_get_session", FixtureSession)
    with Image.new("RGB", (400, 200)) as image:
        result = provider.detect(image)
    assert (result.width, result.height) == (400, 200)
    assert len(result.detections) == 1
    assert result.detections[0].label == "dent"
    assert result.detections[0].box == pytest.approx((100, 20, 300, 180))
