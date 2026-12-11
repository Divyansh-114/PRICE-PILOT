from __future__ import annotations

import importlib
import json
import logging
import math
import re
from typing import TYPE_CHECKING, Protocol

import httpx
from fastapi import HTTPException

from .calculators import analyze_deal, emi, ownership
from .schemas import (
    Compare, DamageResult, Deal, EMI, ForecastRequest, ForecastResult, Interval, MarketFilter, Ownership, Recommend, Vehicle, VehicleDeal,
)

if TYPE_CHECKING:
    from PIL import Image

LOG = logging.getLogger(__name__)


class PricePredictionProvider(Protocol):
    version: str

    def status(self) -> dict: ...
    def predict(self, vehicles: list[Vehicle]) -> list[float]: ...


class ExplanationProvider(Protocol):
    def status(self) -> dict: ...
    def explain(self, vehicle: Vehicle, price: float) -> dict | None: ...


class DriftMonitor(Protocol):
    def observe(self, predictions: int = 0, out_of_range: int = 0) -> None: ...
    def snapshot(self) -> dict: ...


class ForecastProvider(Protocol):
    def status(self) -> dict: ...
    def forecast(self, request: ForecastRequest) -> ForecastResult: ...


class DamageProvider(Protocol):
    def status(self) -> dict: ...
    def detect(self, image: Image.Image) -> DamageResult: ...


class IntervalProvider(Protocol):
    def status(self) -> dict: ...
    def interval(self, vehicle: Vehicle, prediction: float) -> Interval | None: ...


class RecommendationProvider(Protocol):
    def status(self) -> dict: ...
    def recommend(self, criteria: Recommend) -> dict: ...


class MarketDataProvider(Protocol):
    def status(self) -> dict: ...
    def metadata(self) -> dict: ...
    def catalogue(self, query: str, limit: int) -> list: ...
    def overview(self, brand=None, fuel=None, transmission=None, seller=None) -> dict: ...
    def trends(self) -> dict: ...


class LLMProvider(Protocol):
    def status(self) -> dict: ...
    def answer(self, history: list[dict], tools: dict) -> dict: ...


class TreeExplanation:
    def __init__(self, model):
        self.model = model

    def status(self):
        status = self.model.status()
        if self.model.explanation_error:
            return {**status, "state": "error", "message": self.model.explanation_error}
        return {**status, "message": status["message"] or "Tree SHAP is verified for each result"}

    def explain(self, vehicle, price):
        return self.model.explain(vehicle, price)


def verified_explanation(adapter, vehicle, price):
    try:
        if adapter.status()["state"] != "available":
            return None
        result = adapter.explain(vehicle, price)
        if result is None:
            return None
        total = result["baseline"] + math.fsum(item["value"] for item in result["factors"])
        if math.isclose(total, price, abs_tol=0.05, rel_tol=1e-6):
            return result
        LOG.error("Explanation provider result did not match the price")
    except Exception:
        LOG.exception("Explanation provider failed")
    return None


class Unavailable:
    def __init__(self, message: str, state="not_configured"):
        self.message = message
        self.state = state

    def status(self):
        return {"state": self.state, "version": None, "message": self.message}


def provider(path, config, fallback):
    if not path:
        return fallback
    try:
        module, name = path.split(":", 1)
        return getattr(importlib.import_module(module), name)(config)
    except Exception:
        LOG.exception("Provider initialization failed")
        return Unavailable("The configured provider failed to initialize.", "error")


def require(provider_instance):
    status = provider_instance.status()
    if status["state"] != "available":
        raise HTTPException(503, status["message"])
    return provider_instance


def guidance_text(content, results):
    if not content or re.search(r"[0-9₹$€£]", content):
        content = "See the application results below." if results else "Enter the car specifications or calculation inputs you want to review."
    return content[:4500]


class OpenAICompatible:
    """Call a configured Chat Completions endpoint with a bounded service allowlist."""

    def __init__(self, config):
        self.url = config.llm_url.rstrip("/") + "/chat/completions"
        self.key = config.llm_key
        self.version = config.llm_model

    def status(self):
        return {"state": "available", "version": self.version, "message": "Configured language model"}

    def answer(self, history, tools):
        allowed = [
            {"type": "function", "function": {
                "name": name, "description": function.__doc__, "parameters": schema.model_json_schema()
            }} for name, (schema, function) in tools.items()
        ]
        messages = [{
            "role": "system",
            "content": (
                "You are a car buying guide. For every valuation and calculation use a declared service. "
                "The app shows tool results directly, so omit monetary values and all numbers in your prose. "
                "Provide qualitative guidance or ask the user for missing inputs. Never invent a valuation."
            ),
        }, *history[-12:]]
        headers = {"Authorization": f"Bearer {self.key}"}
        results = []
        with httpx.Client(timeout=20, follow_redirects=False) as client:
            for round_number in range(3):
                payload = {"model": self.version, "messages": messages, "max_tokens": 500}
                if round_number < 2:
                    payload["tools"] = allowed
                response = client.post(self.url, headers=headers, json=payload)
                response.raise_for_status()
                message = response.json()["choices"][0]["message"]
                calls = message.get("tool_calls") or []
                if not calls or round_number == 2:
                    content = (message.get("content") or "").strip()
                    return {"message": guidance_text(content, results), "results": results, "model_version": self.version}
                calls = calls[:3]
                messages.append({"role": "assistant", "content": message.get("content"), "tool_calls": calls})
                for call in calls:
                    name = call["function"]["name"]
                    try:
                        schema, function = tools[name]
                        data = schema.model_validate_json(call["function"]["arguments"])
                        result = function(data)
                        results.append({"tool": name, "data": result})
                    except (KeyError, ValueError, HTTPException):
                        result = {"error": "The request requires valid application inputs."}
                    messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
        raise RuntimeError("Chat provider exceeded the service call limit")


def interval_results(adapter, vehicle, price):
    if adapter.status()["state"] != "available":
        return []
    try:
        multi_interval = getattr(adapter, 'intervals', None)
        values = multi_interval(vehicle, price) if multi_interval else [adapter.interval(vehicle, price)]
        return [Interval.model_validate(value).model_dump() for value in values if value is not None]
    except Exception:
        LOG.exception('Calibrated prediction interval provider failed')
        return []


def assistant_tools(price, explanation_provider, recommendation, config, intervals=None, forecast=None, market=None):
    def valuation(vehicle):
        """Estimate a vehicle price with the active model and show available calibrated intervals."""
        engine = require(price)
        estimate = engine.predict([vehicle])[0]
        result = {"model": vehicle.model, "price": estimate, "version": engine.version}
        if intervals is not None:
            result['intervals'] = interval_results(intervals, vehicle, estimate)
        return result

    def explanation(vehicle):
        """Explain a valuation with verified individual feature contributions when available."""
        engine = require(price)
        estimate = engine.predict([vehicle])[0]
        return {"model": vehicle.model, "price": estimate, "explanation": verified_explanation(explanation_provider, vehicle, estimate)}

    def compare(data):
        """Compare modeled prices and supplied specifications for two to four vehicles without saving."""
        engine = require(price)
        estimates = engine.predict(data.vehicles)
        return {"version": engine.version, "vehicles": [
            {"specs": car.model_dump(), "price": value} for car, value in zip(data.vehicles, estimates)
        ]}

    def deal(data):
        """Estimate the supplied car and compare its value with the seller's asking price."""
        estimate = require(price).predict([data.vehicle])[0]
        return analyze_deal(Deal(estimated_price=estimate, asking_price=data.asking_price), config.fair_percent, config.high_percent)

    def loan(data):
        """Calculate estimated monthly loan payments in INR."""
        return {key: value for key, value in emi(data).items() if key != "schedule"}

    def running_cost(data):
        """Calculate total ownership costs using the user's expense assumptions."""
        return ownership(data)

    def recommend(data):
        """Find historical vehicles matching budget and preferences."""
        return require(recommendation).recommend(data)

    def market_overview(data):
        """Summarize historical advertised listings by optional brand, fuel, transmission and seller."""
        overview = require(market).overview(**data.model_dump())
        return {key: overview[key] for key in ("type", "source", "version", "last_updated", "count", "average", "brands")}

    def resale(data):
        """Simulate a hypothetical age-and-mileage scenario with historical advertised prices."""
        return require(forecast).forecast(data).model_dump()

    tools = {
        "price_valuation": (Vehicle, valuation), "price_explanation": (Vehicle, explanation), "compare_cars": (Compare, compare),
        "fair_deal": (VehicleDeal, deal), "loan_emi": (EMI, loan),
        "ownership_cost": (Ownership, running_cost), "recommend_cars": (Recommend, recommend),
    }
    if forecast is not None and forecast.status()['state'] == 'available':
        tools['resale_scenario'] = (ForecastRequest, resale)
    if market is not None and market.status()['state'] == 'available':
        tools['historical_market'] = (MarketFilter, market_overview)
    return tools
