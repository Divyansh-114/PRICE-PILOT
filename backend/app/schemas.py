from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Text = Annotated[str, Field(min_length=1, max_length=100)]
Money = Annotated[float, Field(ge=0, le=1_000_000_000)]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Vehicle(Schema):
    model: Text
    vehicle_age: int = Field(ge=0, le=100)
    km_driven: int = Field(ge=0, le=10_000_000)
    mileage: float = Field(gt=0, le=500)
    engine: float = Field(gt=0, le=20_000)
    max_power: float = Field(gt=0, le=3_000)
    seats: int = Field(ge=1, le=50)
    seller_type: Text
    fuel_type: Text
    transmission_type: Text


class ValuationRequest(Schema):
    vehicle: Vehicle
    asking_price: Money | None = None


class Deal(Schema):
    estimated_price: float = Field(gt=0, le=1_000_000_000)
    asking_price: Money


class VehicleDeal(Schema):
    vehicle: Vehicle
    asking_price: Money


class MarketFilter(Schema):
    brand: Text | None = None
    fuel: Text | None = None
    transmission: Text | None = None
    seller: Text | None = None


class EMI(Schema):
    vehicle_price: Money
    down_payment: Money
    annual_rate: float = Field(ge=0, le=100)
    months: int = Field(ge=1, le=360)

    @model_validator(mode="after")
    def valid_loan(self):
        if self.down_payment > self.vehicle_price:
            raise ValueError("Down payment cannot exceed the vehicle price.")
        return self


class Ownership(Schema):
    purchase_price: Money
    annual_km: int = Field(ge=0, le=1_000_000)
    mileage: float = Field(ge=0.1, le=500)
    fuel_cost: float = Field(ge=0, le=10_000)
    insurance: Money
    maintenance: Money
    registration: Money
    other_expenses: Money = 0
    years: int = Field(ge=1, le=30)
    resale_value: Money = 0


class Compare(Schema):
    vehicles: list[Vehicle] = Field(min_length=2, max_length=4)
    ownership: list[Ownership] | None = None
    save: bool = False

    @model_validator(mode="after")
    def matching_costs(self):
        if self.ownership is not None and len(self.vehicles) != len(self.ownership):
            raise ValueError("Enter one ownership scenario per car.")
        return self


class Recommend(Schema):
    minimum: Money = 0
    maximum: Money
    brand: Text | None = None
    fuel_type: Text | None = None
    transmission_type: Text | None = None
    seats: int | None = Field(default=None, ge=1, le=50)
    minimum_mileage: float = Field(default=0, ge=0, le=500)
    usage: Literal["any", "city", "highway", "family"] = "any"

    @model_validator(mode="after")
    def valid_range(self):
        if self.minimum > self.maximum:
            raise ValueError("Minimum budget cannot exceed maximum budget.")
        return self


class ForecastRequest(Schema):
    vehicle: Vehicle
    years: int = Field(ge=1, le=10)
    annual_km: int = Field(ge=0, le=1_000_000)


class ForecastPoint(Schema):
    year: int = Field(ge=1900, le=2300)
    value: Money


class ForecastResult(Schema):
    points: list[ForecastPoint] = Field(min_length=1, max_length=11)
    model_version: Text
    method: Literal["age_mileage_scenario"] | None = None


class Detection(Schema):
    label: Text
    box: tuple[float, float, float, float]
    confidence: float = Field(ge=0, le=1)
    severity: Text | None = None


class DamageResult(Schema):
    width: int = Field(gt=0, le=10000)
    height: int = Field(gt=0, le=10000)
    model_version: Text
    detections: list[Detection] = Field(max_length=500)

    @model_validator(mode="after")
    def valid_boxes(self):
        for detection in self.detections:
            x1, y1, x2, y2 = detection.box
            if not (0 <= x1 < x2 <= self.width and 0 <= y1 < y2 <= self.height):
                raise ValueError("Bounding boxes must fit the source image.")
        return self


class Interval(Schema):
    lower: Money
    upper: Money
    coverage: float = Field(gt=0, lt=1)
    model_version: Text

    @model_validator(mode="after")
    def valid_order(self):
        if self.lower > self.upper:
            raise ValueError("Invalid interval bounds.")
        return self


class Credentials(Schema):
    email: Annotated[str, Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
    password: Annotated[str, Field(min_length=12, max_length=128)]

    model_config = ConfigDict(str_strip_whitespace=False)


class Register(Credentials):
    name: Text


class Profile(Schema):
    name: Text
    theme: Literal["light", "dark", "system"]


class SaveVehicle(Schema):
    prediction_id: int = Field(gt=0)


class ChatRequest(Schema):
    message: Annotated[str, Field(min_length=1, max_length=2000)]
    session_id: int | None = Field(default=None, gt=0)
