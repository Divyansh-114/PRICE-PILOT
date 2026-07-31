from pydantic import BaseModel, Field
from typing import Literal


class CarInput(BaseModel):
    model: str = Field(..., description="Car model name, e.g. 'Baleno'")
    vehicle_age: int = Field(..., ge=0, le=40, description="Age of the vehicle in years")
    km_driven: int = Field(..., ge=0, le=5_000_000, description="Total kilometers driven")
    seller_type: Literal["Dealer", "Individual", "Trustmark Dealer"]
    fuel_type: Literal["Petrol", "Diesel", "CNG", "LPG", "Electric"]
    transmission_type: Literal["Manual", "Automatic"]
    mileage: float = Field(..., ge=0, le=50, description="Mileage in kmpl")
    engine: float = Field(..., ge=0, le=10000, description="Engine displacement in cc")
    max_power: float = Field(..., ge=0, le=1000, description="Max power in bhp")
    seats: int = Field(..., ge=2, le=14)

    class Config:
        json_schema_extra = {
            "example": {
                "model": "Baleno",
                "vehicle_age": 8,
                "km_driven": 80000,
                "seller_type": "Individual",
                "fuel_type": "Petrol",
                "transmission_type": "Manual",
                "mileage": 14,
                "engine": 1197,
                "max_power": 75,
                "seats": 5,
            }
        }


class PredictionResponse(BaseModel):
    predicted_price: float
    currency: str = "INR"
