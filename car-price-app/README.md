# Used Car Price Estimator

A full-stack app around your trained Random Forest model:
- **Backend**: FastAPI, serves `/predict`
- **Frontend**: React (Vite), a form that calls the backend
- **Model**: `random_forest_model.joblib` + the exact `LabelEncoder` / `ColumnTransformer` from your notebook, refit on `cardekho_imputated.csv` and saved as artifacts so predictions match training exactly

```
car-price-app/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + /predict, /options, /health
│   │   ├── schemas.py         # request/response validation
│   │   └── artifacts/         # model + preprocessor + label encoder
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                  # React app (Vite)
└── render.yaml                # one-click Render deploy blueprint
```

## Important note on your model

Your `random_forest_model.pkl` is a **raw RandomForestRegressor** — it has no memory of feature names or how categories were encoded. I reconstructed the exact preprocessing from your notebook (`Random_Forest_Regression_Implementation.ipynb`) and refit it on your CSV:

1. Drop `car_name`, `brand` (brand is **not** used by the model — only the specific `model` name is)
2. `LabelEncoder` on `model` (120 car models)
3. `ColumnTransformer`: `OneHotEncoder(drop='first')` on `seller_type`, `fuel_type`, `transmission_type` + `StandardScaler` on the numeric columns (including an unused `Unnamed: 0` index column, always passed as `0`, exactly as your notebook did)

I verified this reconstructed pipeline against your saved model on a held-out test split — **R² = 0.93**, consistent with what your notebook would have produced. The three artifacts (`label_encoder.pkl`, `preprocessor.pkl`, plus your model re-saved as a compressed `.joblib`, 22MB instead of 108MB) are in `backend/app/artifacts/`.

## Run locally

**Backend:**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Visit `http://localhost:8000/docs` for interactive API docs.

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```
Visit `http://localhost:5173`. It talks to the backend at `http://localhost:8000` by default (see `frontend/.env.example` — copy to `.env` to override via `VITE_API_URL`).

## API reference

`GET /options` — dropdown data for the frontend (brand→model map, seller/fuel/transmission types)

`POST /predict`
```json
{
  "model": "Baleno",
  "vehicle_age": 8,
  "km_driven": 80000,
  "seller_type": "Individual",
  "fuel_type": "Petrol",
  "transmission_type": "Manual",
  "mileage": 14,
  "engine": 1197,
  "max_power": 75,
  "seats": 5
}
```
→ `{"predicted_price": 322890.0, "currency": "INR"}`

## Deploy to Render

### Option A — Blueprint (easiest)
1. Push this whole `car-price-app/` folder to a GitHub repo.
2. In the Render dashboard: **New → Blueprint**, point it at your repo. Render reads `render.yaml` and creates both services automatically.
3. After the backend deploys, copy its URL (e.g. `https://car-price-backend.onrender.com`) and set it as the frontend's `VITE_API_URL` env var in Render, then redeploy the frontend.
4. Also update the backend's `CORS_ORIGINS` env var to your frontend's URL (e.g. `https://car-price-frontend.onrender.com`) instead of `*`, then redeploy the backend.

### Option B — Manual, two services
**Backend (Web Service, Docker):**
- New → Web Service → connect repo → root directory `backend`
- Render auto-detects the `Dockerfile`
- Add env var `CORS_ORIGINS` = your frontend URL (set `*` temporarily until you have it)
- Deploy → note the resulting URL

**Frontend (Static Site):**
- New → Static Site → connect repo → root directory `frontend`
- Build command: `npm install && npm run build`
- Publish directory: `dist`
- Add env var `VITE_API_URL` = your backend URL from above
- Deploy

Render's free tier spins down services after inactivity — the first request after idling can take ~30-60 seconds while it wakes up. This is normal on the free plan.

### Railway
Same structure applies: two services (backend as a Dockerfile deploy, frontend as a static/Node build), with the same two env vars (`CORS_ORIGINS` on the backend, `VITE_API_URL` on the frontend) pointing at each other's public URLs.

## Notes / things worth knowing
- The `model` field must be one of the 120 car models the encoder was trained on (see `GET /options`); an unrecognized model name returns a `400` with a clear message rather than a silently wrong prediction.
- `brand` is collected in the UI for a nicer dropdown experience but isn't sent to the model — your training pipeline dropped it entirely.
- If you retrain the model later with different features, regenerate `preprocessor.pkl` / `label_encoder.pkl` / the `.joblib` model to keep them in sync — mismatched artifacts will silently produce wrong predictions since a RandomForest has no concept of column names, only column order.
