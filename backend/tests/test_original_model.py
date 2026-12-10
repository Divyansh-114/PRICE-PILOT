import gzip
import hashlib
from pathlib import Path
import pickle

import numpy as np
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

from app.schemas import Vehicle
from conftest import VEHICLE

ASSETS = Path(__file__).resolve().parents[2] / "original_ml"


def dense(vector):
    return vector.toarray() if hasattr(vector, "toarray") else vector


def independent_notebook_path():
    features = pd.read_csv(ASSETS / "cardekho_imputated.csv").drop(columns=["car_name", "brand", "selling_price"])
    encoder = LabelEncoder()
    features["model"] = encoder.fit_transform(features["model"])
    columns = features.select_dtypes(exclude="object").columns
    transform = ColumnTransformer([
        ("OneHotEncoder", OneHotEncoder(drop="first"), ["seller_type", "fuel_type", "transmission_type"]),
        ("StandardScaler", StandardScaler(), columns),
    ], remainder="passthrough").fit(features)
    original = ASSETS / "random_forest_model.pkl"
    with (original.open("rb") if original.is_file() else gzip.open(ASSETS / "random_forest_model.pkl.gz", "rb")) as handle:
        forest = pickle.load(handle)
    return encoder, transform, forest


def test_original_assets_and_prediction_consistency(real_price):
    for entry in (ASSETS / "SHA256SUMS").read_text().splitlines():
        if not entry.strip():
            continue
        digest, filename = entry.split("  ", 1)
        path = ASSETS / filename
        if filename.endswith(".ipynb") and not path.is_file():
            continue
        if filename == "random_forest_model.pkl":
            with gzip.open(ASSETS / "random_forest_model.pkl.gz", "rb") as handle:
                assert hashlib.file_digest(handle, "sha256").hexdigest() == digest
            if not path.is_file():
                continue
        with path.open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == digest
    cases = [
        VEHICLE,
        dict(model="Baleno", vehicle_age=8, km_driven=80000, mileage=14, engine=1197, max_power=75,
             seats=5, seller_type="Individual", fuel_type="Petrol", transmission_type="Manual"),
        dict(model="Thar", vehicle_age=3, km_driven=25000, mileage=16.55, engine=2498, max_power=105,
             seats=6, seller_type="Dealer", fuel_type="Diesel", transmission_type="Manual"),
    ]
    cars = [Vehicle.model_validate(case) for case in cases]
    encoder, transform, model = independent_notebook_path()
    inputs = pd.DataFrame(cases)
    inputs.insert(0, "Unnamed: 0", 0)
    inputs["model"] = encoder.transform(inputs["model"])
    vector = transform.transform(inputs)
    assert list(transform.get_feature_names_out()) == list(real_price.preprocessor.get_feature_names_out())
    np.testing.assert_allclose(dense(vector), dense(real_price.transform(cars)), rtol=0, atol=1e-12)
    baseline = model.predict(vector)
    actual = real_price.predict(cars)
    np.testing.assert_allclose(baseline, actual, rtol=0, atol=1e-6)
    for car, original, integrated in zip(cars, baseline, actual):
        print(f"{car.model:12} direct={original:.6f} API adapter={integrated:.6f}")
    del model


def test_individual_shap_reconstructs_price(client, real_price):
    body = {"vehicle": VEHICLE}
    price = client.post("/api/v1/predict", json=body).json()["price"]
    result = client.post("/api/v1/explain", json=body).json()["explanation"]
    assert result is not None
    assert result["method"] == "Tree SHAP"
    assert result["baseline"] + sum(row["value"] for row in result["factors"]) == pytest.approx(price, abs=.05)
    assert any(row["value"] < 0 for row in result["factors"])
    assert any(row["value"] > 0 for row in result["factors"])


def test_unknown_model_is_rejected(client, real_price):
    response = client.post("/api/v1/predict", json={"vehicle": {**VEHICLE, "model": "Unknown Example"}})
    assert response.status_code == 422
    assert response.json()["detail"] == "Select a supported car model."
