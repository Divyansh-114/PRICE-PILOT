# Integrate future models

The backend calls independently configured providers. Keep model-specific preprocessing and the original artifacts in separate directories. The frontend consumes the existing API schemas and does not require changes when a provider follows its contract.

### Train and export from Google Colab

1. Train and evaluate each future provider in Colab. Keep the original price forest and its training CSV untouched. Save the training code and keep train, calibration and evaluation records independent where the model needs all three.
2. Export the fitted model, its preprocessing artifacts and an input/output schema. Record the artifact version, training library versions, SHA-256 checksums and provenance. Include held-out predictions, summary metrics, and two or more reproducible input/output fixtures.
3. Download the validated artifact bundle from Colab. Use the provider folder and environment variable below. Keep its loader lazy and validate its memory, package and request limits before enabling it on the production deployment. Run the existing provider contract tests with the supplied fixtures.
4. Use an explicit unavailable state for missing assets or credentials. For Vercel, keep upload requests under the platform's 4.5 MB request limit, including multipart overhead.

## Artifact and adapter conventions

1. Place a trusted and versioned bundle under a private path such as `ml_models/<module>/<version>/`. Each bundle should contain weights, ordered input metadata, preprocessing state, library constraints and a checksum manifest. Large or private files belong in a mounted volume or approved artifact store.
2. Write a Python module under `backend/app/` or install a module in the project venv. Set the corresponding environment variable to `package.module:factory`. The factory receives an instance of `app.config.Settings`. Supply artifact paths through your adapter's own environment or metadata. Prefer absolute paths in deployment.
3. Each object implements `status() -> dict` containing `state`, `version` and an optional short `message`. Valid states are `available`, `not_configured`, `loading` and `error`. For heavy models, lazy-load under a lock on first use or warm a provider in a separate service. A failed factory becomes unavailable and other features continue to work.
4. Verify the artifact against a trusted SHA-256 manifest before loading. Pin model libraries to the training versions. Use only trusted Pickle/Joblib artifacts. Put PyTorch, YOLO and any other heavy dependencies in the deployment that serves that provider.
5. Test the adapter on held-out inputs and fixtures before enabling it. Store explicit preprocessing versions and artifact hashes along with evaluation metrics. Verify the resulting API with FastAPI's `/docs`.

## Provider contracts

| Module | Configuration | Trusted artifact and directory | Python method |
| --- | --- | --- | --- |
| Price | `PILOT_PRICE_ADAPTER` | Original RF defaults to `original_ml/`; a separately approved replacement could use Joblib or ONNX in `ml_models/price/<version>/` | `predict(list[Vehicle]) -> list[float]`; one INR estimate per input, in order; property `version`. Keep the supplied vehicle schema or version the API if it changes. |
| Explanation | `PILOT_EXPLANATION_ADAPTER` | Model-matched SHAP artifacts or background information in `ml_models/explanation/<version>/` | `explain(vehicle, price) -> dict | None` with `method`, `baseline`, and `factors: [{name, value}]` in INR. The sum must reconstruct the estimate. |
| Depreciation | `PILOT_FORECAST_ADAPTER` | Joblib, ONNX, or another supported format in `ml_models/depreciation/<version>/` | `forecast(ForecastRequest) -> ForecastResult`; input is `vehicle`, `years` (1–10) and annual km; output is `model_version` and ordered `points: [{year, value}]` in INR. |
| Damage | `PILOT_DAMAGE_ADAPTER` | YOLO weights, TorchScript or ONNX in `ml_models/damage/<version>/` | `detect(PIL.Image) -> DamageResult`; input is RGB and EXIF-oriented, output is source width/height, `model_version` and detections `{label, box, confidence, severity?}`. |
| Uncertainty | `PILOT_INTERVAL_ADAPTER` | Trusted calibration JSON or quantile/conformal bundle in `ml_models/uncertainty/<version>/` | `interval(vehicle, price) -> Interval | None` with `lower`, `upper`, coverage as a fraction, and `model_version`. |
| Recommendation | `PILOT_RECOMMENDATION_ADAPTER` | Validated Parquet/CSV, model bundle or internal data connection | `recommend(Recommend) -> dict` with `method`, `version`, and `matches: [{name, historical_price, vehicle}]`. |
| Market | `PILOT_MARKET_ADAPTER` | Approved CSV/Parquet or licensed data API | `metadata()`, `overview(brand,fuel,transmission,seller)`, `catalogue(query, limit)`, and `trends()`. Return provenance, snapshots, and point arrays matching `HistoricalMarket`. |
| LLM | `PILOT_LLM_ADAPTER` or `PILOT_LLM_URL`, `PILOT_LLM_MODEL`, `PILOT_LLM_KEY` | An approved Chat Completions endpoint or private local runtime | `answer(history, tools) -> dict` with `message`, `model_version` and optional `results: [{tool, data}]`. |

The Pydantic request and response classes live in `backend/app/schemas.py` and the provider protocols in `backend/app/providers.py`.

### Depreciation and interval

Use the exact feature schema, scale and ordering from your training pipeline. Pass calendar year and annual distance through the trained transform. Forecast results are absolute resale prices in INR. Reject out-of-domain rows and verify horizons, output dates and currency in integration tests.

For detector work in a separate development deployment, see the [future detector guide](../FUTURE_DAMAGE_DETECTION_INTEGRATION.md).

Set `PILOT_FORECAST_ADAPTER=age-mileage` to use the existing forest for an age-and-mileage resale scenario. It holds the other features constant, includes the current estimate as its first point, and evaluates the same historical model at each added year and kilometer increment. The public response identifies the method as `age_mileage_scenario`. The original records have no sale dates, so a time-dependent forecast still requires dated sales and out-of-time evaluation.

Supply two private sets of completed sales that were excluded from the original model's training and tuning. Use stable pseudonymous vehicle IDs and transaction IDs. The notebook checks split overlap and matching specifications against the original dataset. It runs the exact serving pipeline and exports `evaluation.json` with MAE, RMSE, R², sample size and observed interval coverage. The separate `calibration.json` contains the conformal radius and original forest checksum. Review provenance and coverage for the intended market and vehicle segments before publishing results. Install the approved metadata as `ml_models/uncertainty/calibration.json` and enable `PILOT_INTERVAL_ADAPTER=backend.app.calibrated_interval:create` on Vercel. Keep the source sale records private. The adapter refuses a calibration made for a different price model. [Calibration and evaluation notebook](https://colab.research.google.com/github/Divyansh-114/PRICE-PILOT/blob/main/notebooks/price_interval_calibration.ipynb)

### Damage

The HTTP route accepts up to four still JPEG, PNG or WebP images, at 6 MiB per file. It validates dimensions, verifies the file, and passes an in-memory, EXIF-corrected RGB image. Apply the model's resizing, letterboxing and normalization inside the adapter. Invert any coordinate transform before returning each `[x1, y1, x2, y2]` box in source pixels. Include severity only when the model supports it. Test mixed file sizes, rotation and edge-aligned boxes.

The included ONNX adapter expects `ml_models/damage/model.onnx` and `ml_models/damage/manifest.json`. Its input is one square RGB tensor in float32 NCHW order, letterboxed in gray and scaled to `[0,1]`. Its single output is `[N,6]` or `[1,N,6]` after NMS, with normalized `x1,y1,x2,y2,confidence,class_id` in the letterboxed image. Class IDs are zero-based. The manifest contains `schema_version` (currently `1`), `version`, `sha256`, `labels` in class order, `input_size`, and `confidence_threshold`. Supply a trusted, appropriately licensed artifact with evaluation results and verify that it works with the pinned CPU ONNX Runtime before enabling `PILOT_DAMAGE_ADAPTER=backend.app.onnx_damage:create`. Add the approved artifact files and runtime to the function bundle only after checking the deployment limits.

The checked pretrained candidates lack a verified combination of deployment rights, data provenance and a lightweight, validated export for this project. CarDD and VehiDE-derived models require checking the original data terms. Naiscorp identifies its weights as proprietary. ColCar distributes AGPL weights and its training data page gives a license without documenting the source photographs. [CarDD licensing](https://cardd-ustc.github.io/docs/CarDD_license.pdf) · [VehiDE paper](https://www.tandfonline.com/doi/full/10.1080/24751839.2024.2367387) · [Naiscorp model card](https://huggingface.co/Naiscorp/car-damage-detection) · [ColCar model card](https://huggingface.co/beaunix/colcar-vision) · [ColCar training dataset](https://universe.roboflow.com/landebeau7/car-damage-type-detection-end-game-ranzq)

The Colab training notebook prepares a separate SSDLite model from authorized COCO data, checks that vehicles and image bytes are unique across splits, and reports held-out detection metrics and false alarms on intact cars. It exports `model.onnx`, `manifest.json` and `evaluation.json` after checking that the CPU ONNX predictions agree with the evaluated TorchVision model at the deployment threshold. The publisher's CC0 damage polygons are a candidate input. Export their boxes to COCO and add authorized intact-car negatives. Keep the source photos and split files private unless they are approved for publication. [Colab damage training notebook](https://colab.research.google.com/github/Divyansh-114/PRICE-PILOT/blob/main/notebooks/damage_detection_training.ipynb) · [Humans in the Loop CC0 dataset](https://humansintheloop.org/resources/datasets/car-parts-and-car-damages-dataset/)

### Historical data and recommendations

The standard providers in `backend/app/market.py` are working examples. A replacement can use verified listings with authorized access. Keep source and date metadata, return the same shape, and label the actual dataset type. Recommendations should use the observed record data, filter by the requested criteria, and document how results are ranked.

### Assistant

Set `PILOT_LLM_URL` to the trusted provider's API base including `/v1` where required. Model and credentials are read only by the backend. The built-in adapter restricts calls to declared service tools, validates tool inputs via Pydantic and returns service results separately from generated guidance. Test unavailable providers, missing inputs, timeouts and rejected tool requests. Keep account data out of custom provider calls except for the messages required for a response.

For free hosted Gemma, use `PILOT_LLM_URL=https://generativelanguage.googleapis.com/v1beta`, `PILOT_LLM_MODEL=gemma-4-31b-it`, and the existing sensitive `PILOT_LLM_KEY`. The native adapter makes one request per chat turn, limits response length, and executes only declared application functions. It sends chat text to Google, so keep personal and confidential information out of prompts. Quota exhaustion returns HTTP 429. [Hosted Gemma API](https://gemma.ai/deployment/gemini-api/) · [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)

## Example adapter factory

This example validates an operator-supplied API response. Its model source must be an actual authorized forecasting service. The test module supplies self-contained fixtures that require no credentials.

~~~python
# backend/app/custom_forecast.py
import os

import httpx

from .schemas import ForecastResult


class RemoteForecast:
    version = "resale-2026-01"

    def __init__(self, endpoint):
        self.endpoint = endpoint

    def status(self):
        return {"state": "available", "version": self.version}

    def forecast(self, request):
        response = httpx.post(self.endpoint, json=request.model_dump(mode="json"), timeout=15)
        response.raise_for_status()
        return ForecastResult.model_validate(response.json())


def create(settings):
    return RemoteForecast(os.environ["FORECAST_SERVICE_URL"])
~~~

Set `PILOT_FORECAST_ADAPTER=app.custom_forecast:create` and define `FORECAST_SERVICE_URL` on the backend. A similar factory can return an object implementing the damage, interval or assistant method. Use the documented fixtures in `backend/tests/test_api.py` to validate the interfaces against real API requests.

## Monitoring and tracking

Check `/api/v1/models/status`, `/api/v1/models/telemetry` and health from a deployment monitor. The default bounds monitor records completed predictions and out-of-range rejections per process. Implement the `DriftMonitor` interface to route aggregate drift indicators to a dedicated sink. Do not treat bounds counts as statistical drift detection.

An optional `PILOT_MLFLOW_TRACKING_URI` can be passed to the separately installed MLflow client through `mlflow.set_tracking_uri(settings.mlflow_tracking_uri)`. Log experiment version, calibration/evaluation parameters, data hash and artifact hash in your offline training project. The web application leaves experiment tracking inactive by default.
