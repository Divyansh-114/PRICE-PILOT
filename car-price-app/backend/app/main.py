import json
import os
import pickle

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import CarInput, PredictionResponse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")

app = FastAPI(
    title="Car Price Prediction API",
    description="Predicts used car selling price from a trained Random Forest model.",
    version="1.0.0",
)

# CORS - allow the React frontend to call this API.
# In production, replace "*" with your deployed frontend URL for tighter security.
origins = os.environ.get("CORS_ORIGINS", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Load model artifacts once at startup ---
model = joblib.load(os.path.join(ARTIFACTS_DIR, "random_forest_model.joblib"))

with open(os.path.join(ARTIFACTS_DIR, "label_encoder.pkl"), "rb") as f:
    label_encoder = pickle.load(f)

with open(os.path.join(ARTIFACTS_DIR, "preprocessor.pkl"), "rb") as f:
    preprocessor = pickle.load(f)

with open(os.path.join(ARTIFACTS_DIR, "brand_model_map.json"), "r") as f:
    brand_model_map = json.load(f)

KNOWN_MODELS = set(label_encoder.classes_)


@app.get("/")
def root():
    return {"status": "ok", "message": "Car Price Prediction API is running."}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/options")
def get_options():
    """Returns dropdown options for the frontend form."""
    return {
        "brand_model_map": brand_model_map,
        "seller_type": ["Dealer", "Individual", "Trustmark Dealer"],
        "fuel_type": ["Petrol", "Diesel", "CNG", "LPG", "Electric"],
        "transmission_type": ["Manual", "Automatic"],
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: CarInput):
    if payload.model not in KNOWN_MODELS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unknown car model '{payload.model}'. "
                f"Call GET /options to see the list of supported models."
            ),
        )

    # Build a single-row DataFrame matching the exact columns the
    # preprocessor was fit on. 'Unnamed: 0' is an unused index column
    # that was present at training time — always pass 0 for it.
    row = pd.DataFrame(
        {
            "Unnamed: 0": [0],
            "model": [payload.model],
            "vehicle_age": [payload.vehicle_age],
            "km_driven": [payload.km_driven],
            "seller_type": [payload.seller_type],
            "fuel_type": [payload.fuel_type],
            "transmission_type": [payload.transmission_type],
            "mileage": [payload.mileage],
            "engine": [payload.engine],
            "max_power": [payload.max_power],
            "seats": [payload.seats],
        }
    )

    # Apply the same LabelEncoder used during training
    row["model"] = label_encoder.transform(row["model"])

    # Apply the same ColumnTransformer (OneHotEncoder + StandardScaler)
    transformed = preprocessor.transform(row)

    prediction = model.predict(transformed)[0]

    return PredictionResponse(predicted_price=round(float(prediction), 2))
