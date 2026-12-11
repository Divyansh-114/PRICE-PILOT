"""Explore a resale scenario with the preserved cross-sectional price model."""

from datetime import datetime, timezone

from .schemas import ForecastRequest, ForecastResult, Vehicle

SCENARIO = "age_mileage_scenario"


class AgeMileageScenario:
    def __init__(self, price):
        self.price = price
        self.version = f"{price.version}-age-mileage"

    def status(self):
        price = self.price.status()
        return {
            "state": price["state"],
            "version": self.version,
            "method": SCENARIO,
            "message": price.get("message") or "Age and mileage scenario using historical advertised prices.",
        }

    def forecast(self, request: ForecastRequest):
        year = datetime.now(timezone.utc).year
        base = request.vehicle
        bounds = self.price.options()["bounds"]
        if (base.vehicle_age + request.years > bounds["vehicle_age"]["max"]
                or base.km_driven + request.years * request.annual_km > bounds["km_driven"]["max"]):
            raise ValueError("The scenario exceeds the model’s recorded age or distance range. Reduce the horizon or annual distance.")
        vehicles = [
            Vehicle.model_validate({
                **base.model_dump(),
                "vehicle_age": base.vehicle_age + offset,
                "km_driven": base.km_driven + offset * request.annual_km,
            })
            for offset in range(request.years + 1)
        ]
        return ForecastResult(
            points=[{"year": year + offset, "value": price} for offset, price in enumerate(self.price.predict(vehicles))],
            model_version=self.version,
            method=SCENARIO,
        )
