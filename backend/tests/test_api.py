from io import BytesIO
from uuid import uuid4

import pytest
from PIL import Image

from app.schemas import DamageResult, Detection, ForecastPoint, ForecastResult, Interval
from conftest import VEHICLE

API = "/api/v1"


def register(client, name):
    email = f"{uuid4().hex}@example.test"
    password = "safe-test-password-123"
    result = client.post(API + "/auth/register", json={"email": email, "password": password, "name": name})
    assert result.status_code == 201, result.text
    assert "HttpOnly" in result.headers["set-cookie"]
    client.cookies.update(result.cookies)
    return {"email": email, "password": password}


def test_auth_preferences_and_csrf(client):
    assert client.get(API + "/auth/me").status_code == 401
    credentials = register(client, "Local Driver")
    assert client.patch(API + "/auth/me", json={"name": "Updated", "theme": "dark"}).status_code == 200
    assert client.get(API + "/auth/me").json()["theme"] == "dark"
    assert client.post(API + "/auth/logout", headers={"Origin": "https://foreign.example"}).status_code == 403
    assert client.post(API + "/auth/logout").status_code == 204
    assert client.get(API + "/auth/me").status_code == 401
    assert client.post(API + "/auth/login", json=credentials).json()["name"] == "Updated"


def test_history_saving_reports_and_account_isolation(client, real_price):
    register(client, "First Driver")
    response = client.post(API + "/predict", json={"vehicle": VEHICLE, "asking_price": 950000})
    assert response.status_code == 200, response.text
    result = response.json()
    prediction_id = result["id"]
    assert result["interval"] is None
    assert client.get(API + "/dashboard").json()["deals"] == 1
    assert client.get(API + "/predictions/history").json()[0]["id"] == prediction_id
    assert client.post(API + "/vehicles/save", json={"prediction_id": prediction_id}).status_code == 201
    assert client.post(API + "/vehicles/save", json={"prediction_id": prediction_id}).status_code == 201
    assert len(client.get(API + "/vehicles/saved").json()) == 1
    report = client.get(API + f"/reports/{prediction_id}")
    assert report.headers["content-type"] == "application/pdf"
    assert report.content.startswith(b"%PDF")
    compare = client.post(API + "/compare", json={"vehicles": [VEHICLE, {**VEHICLE, "vehicle_age": 6}], "save": True})
    assert compare.status_code == 200, compare.text
    assert len(client.get(API + "/comparisons").json()) == 1
    assert client.delete(API + f"/vehicles/saved/{prediction_id}").status_code == 204
    assert client.get(API + "/vehicles/saved").json() == []
    assert client.post(API + "/auth/logout").status_code == 204
    register(client, "Second Driver")
    assert client.get(API + "/predictions/history").json() == []
    assert client.get(API + "/comparisons").json() == []
    assert client.get(API + f"/reports/{prediction_id}").status_code == 404
    assert client.get(API + f"/predictions/{prediction_id}").status_code == 404
    assert client.post(API + "/vehicles/save", json={"prediction_id": prediction_id}).status_code == 404


def test_invalid_inputs_and_calculators(client):
    wrong = client.post(API + "/predict", json={"vehicle": {**VEHICLE, "city": "unsupported"}})
    assert wrong.status_code == 422
    assert wrong.json()["fields"][0]["field"] == "body.vehicle.city"
    result = client.post(API + "/deal/analyze", json={"estimated_price": 800000, "asking_price": 920000}).json()
    assert result["percentage"] == pytest.approx(15)
    assert result["difference"] == 120000
    assert result["verdict"] == "Slightly overpriced"
    loan = {"vehicle_price": 120000, "down_payment": 0, "annual_rate": 0, "months": 12}
    emi = client.post(API + "/calculators/emi", json=loan).json()
    assert emi["monthly"] == 10000
    assert emi["interest"] == 0
    assert emi["schedule"][-1]["balance"] == 0
    assert client.post(API + "/calculators/emi", json={**loan, "annual_rate": 1e-15}).json()["monthly"] == 10000
    assert client.post(API + "/calculators/emi", json={**loan, "down_payment": 150000}).status_code == 422
    scenario = dict(purchase_price=600000, annual_km=15000, mileage=15, fuel_cost=100,
                    insurance=10000, maintenance=5000, registration=10000, years=3, resale_value=200000)
    cost = client.post(API + "/calculators/ownership", json=scenario).json()
    assert cost["total"] == 755000
    assert cost["monthly"] == pytest.approx(20972.22)


def test_market_and_recommendation(client, real_price):
    prices = client.get(API + "/market/overview", params={"brand": "Hyundai", "fuel": "Petrol"}).json()
    assert prices["type"] == "Historical training dataset"
    assert prices["observations"] == 15411
    assert 0 < prices["count"] < 15411
    assert prices["brands"][0]["name"] == "Hyundai"
    assert client.get(API + "/market/trends").json()["available"] is False
    result = client.post(API + "/recommend", json={"maximum": 900000, "minimum": 400000,
        "brand": "Hyundai", "fuel_type": "Petrol", "transmission_type": "Manual", "minimum_mileage": 15, "usage": "family"})
    assert result.status_code == 200, result.text
    assert result.json()["matches"]
    for row in result.json()["matches"]:
        assert 400000 <= row["historical_price"] <= 900000
        assert row["name"].startswith("Hyundai")
        assert row["vehicle"]["fuel_type"] == "Petrol"
        assert row["vehicle"]["transmission_type"] == "Manual"
        assert row["vehicle"]["seats"] >= 5


class ForecastFixture:
    def status(self):
        return {"state": "available", "version": "test-only"}

    def forecast(self, request):
        return ForecastResult(model_version="test-only", points=[ForecastPoint(year=2027, value=request.annual_km)])


class DamageFixture:
    def status(self):
        return {"state": "available", "version": "test-only"}

    def detect(self, image):
        return DamageResult(width=image.width, height=image.height, model_version="test-only",
            detections=[Detection(label="fixture", box=(1, 1, 10, 10), confidence=0.8, severity="fixture")])


class IntervalFixture:
    def status(self):
        return {"state": "available", "version": "test-only"}

    def interval(self, vehicle, price):
        return Interval(lower=price-5000, upper=price+5000, coverage=.8, model_version="test-only")


class ChatFixture:
    def status(self):
        return {"state": "available", "version": "test-only"}

    def answer(self, history, tools):
        schema, calculate = tools["loan_emi"]
        value = calculate(schema(vehicle_price=120000, down_payment=0, annual_rate=0, months=12))
        return {"message": "See the verified result.", "results": [{"tool": "loan_emi", "data": value}]}


def test_provider_absence_and_adapter_contracts(client, monkeypatch):
    state = client.app.state
    status = client.get(API + "/models/status").json()
    assert status["forecast"]["state"] == "not_configured"
    data = {"vehicle": VEHICLE, "years": 2, "annual_km": 10000}
    result = client.post(API + "/depreciation/predict", json=data)
    assert result.status_code == 503
    assert result.json()["detail"] == "Depreciation forecasting model is not integrated yet."
    photos = BytesIO()
    Image.new("RGB", (20, 20)).save(photos, format="PNG")
    payload = [("files", ("car.png", photos.getvalue(), "image/png"))]
    assert client.post(API + "/damage/detect", files=payload).status_code == 503
    credentials = register(client, "Assistant Driver")
    assert client.post(API + "/chat", json={"message": "How much monthly?"}).status_code == 503

    monkeypatch.setitem(state._state, "forecast", ForecastFixture())
    monkeypatch.setitem(state._state, "damage", DamageFixture())
    monkeypatch.setitem(state._state, "chat", ChatFixture())
    assert client.post(API + "/depreciation/predict", json=data).json()["points"][0]["value"] == 10000
    result = client.post(API + "/damage/detect", files=payload)
    assert result.status_code == 200, result.text
    assert result.json()[0]["detections"][0]["box"] == [1, 1, 10, 10]
    assert client.post(API + "/damage/detect", files=[("files", ("fake.png", b"bad", "image/png"))]).status_code == 422
    assert client.post(API + "/damage/detect", files=[("files", ("large.png", b"0"*(6*1024*1024+1), "image/png"))]).status_code == 413
    assert client.post(API + "/damage/detect", files=payload*5).status_code == 422
    chat = client.post(API + "/chat", json={"message": "How much monthly?"})
    assert chat.status_code == 200, chat.text
    assert chat.json()["results"][0]["data"]["monthly"] == 10000
    session = chat.json()["session_id"]
    assert len(client.get(API + f"/chat/sessions/{session}").json()) == 2
    assert client.post(API + "/auth/logout").status_code == 204
    register(client, "Different Driver")
    assert client.get(API + f"/chat/sessions/{session}").status_code == 404
    assert client.post(API + "/chat", json={"message": "Private reply", "session_id": session}).status_code == 404
    assert client.post(API + "/auth/login", json=credentials).status_code == 200


def test_calibrated_interval_adapter(client, monkeypatch, real_price):
    monkeypatch.setitem(client.app.state._state, "interval", IntervalFixture())
    estimate = client.post(API + "/predict", json={"vehicle": VEHICLE}).json()["price"]
    result = client.post(API + "/predict", json={"vehicle": VEHICLE, "asking_price": estimate+1000}).json()
    assert result["interval"]["model_version"] == "test-only"
    assert result["deal"]["within_calibrated_interval"] is True
