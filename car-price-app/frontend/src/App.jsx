import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const emptyForm = {
  brand: "",
  model: "",
  vehicle_age: 5,
  km_driven: 40000,
  seller_type: "Individual",
  fuel_type: "Petrol",
  transmission_type: "Manual",
  mileage: 18,
  engine: 1200,
  max_power: 80,
  seats: 5,
};

function Odometer({ value }) {
  const digits = useMemo(() => {
    const rounded = Math.round(value).toLocaleString("en-IN");
    return rounded.split("");
  }, [value]);

  return (
    <div className="odometer" aria-label={`Predicted price ₹${Math.round(value)}`}>
      {digits.map((d, i) => (
        <span key={i} className={d === "," ? "odometer-comma" : "odometer-digit"}>
          {d}
        </span>
      ))}
    </div>
  );
}

export default function App() {
  const [options, setOptions] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [optionsError, setOptionsError] = useState(null);

  useEffect(() => {
    fetch(`${API_URL}/options`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load options");
        return res.json();
      })
      .then((data) => {
        setOptions(data);
        const firstBrand = Object.keys(data.brand_model_map)[0];
        setForm((f) => ({
          ...f,
          brand: firstBrand,
          model: data.brand_model_map[firstBrand][0],
        }));
      })
      .catch((err) => setOptionsError(err.message));
  }, []);

  const models = options && form.brand ? options.brand_model_map[form.brand] || [] : [];

  function updateField(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  function handleBrandChange(brand) {
    const firstModel = options.brand_model_map[brand][0];
    setForm((f) => ({ ...f, brand, model: firstModel }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const { brand, ...payload } = form;
      const res = await fetch(`${API_URL}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || "Prediction failed. Please check your inputs.");
      }
      const data = await res.json();
      setResult(data.predicted_price);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <header className="hero">
        <span className="eyebrow">USED CAR VALUATION</span>
        <h1>What's your car worth?</h1>
        <p className="sub">
          Enter the specifics below. A Random Forest model trained on 15,000+ CarDekho
          listings estimates a fair resale price in seconds.
        </p>
      </header>

      {optionsError && (
        <div className="banner banner-error">
          Couldn't reach the prediction service ({optionsError}). Is the backend running at{" "}
          <code>{API_URL}</code>?
        </div>
      )}

      <div className="layout">
        <form className="card form" onSubmit={handleSubmit}>
          <div className="field-row">
            <label>
              Brand
              <select
                value={form.brand}
                onChange={(e) => handleBrandChange(e.target.value)}
                disabled={!options}
              >
                {options &&
                  Object.keys(options.brand_model_map).map((b) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Model
              <select
                value={form.model}
                onChange={(e) => updateField("model", e.target.value)}
                disabled={!options}
              >
                {models.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="field-row">
            <label>
              Vehicle age (years)
              <input
                type="number"
                min={0}
                max={30}
                value={form.vehicle_age}
                onChange={(e) => updateField("vehicle_age", +e.target.value)}
              />
            </label>
            <label>
              Kilometers driven
              <input
                type="number"
                min={0}
                step={500}
                value={form.km_driven}
                onChange={(e) => updateField("km_driven", +e.target.value)}
              />
            </label>
          </div>

          <div className="field-row">
            <label>
              Seller type
              <select
                value={form.seller_type}
                onChange={(e) => updateField("seller_type", e.target.value)}
              >
                {(options?.seller_type || ["Dealer", "Individual", "Trustmark Dealer"]).map(
                  (s) => (
                    <option key={s}>{s}</option>
                  )
                )}
              </select>
            </label>
            <label>
              Fuel type
              <select
                value={form.fuel_type}
                onChange={(e) => updateField("fuel_type", e.target.value)}
              >
                {(options?.fuel_type || ["Petrol", "Diesel", "CNG", "LPG", "Electric"]).map(
                  (f) => (
                    <option key={f}>{f}</option>
                  )
                )}
              </select>
            </label>
          </div>

          <div className="field-row">
            <label>
              Transmission
              <select
                value={form.transmission_type}
                onChange={(e) => updateField("transmission_type", e.target.value)}
              >
                {(options?.transmission_type || ["Manual", "Automatic"]).map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            </label>
            <label>
              Seats
              <input
                type="number"
                min={2}
                max={14}
                value={form.seats}
                onChange={(e) => updateField("seats", +e.target.value)}
              />
            </label>
          </div>

          <div className="field-row three">
            <label>
              Mileage (kmpl)
              <input
                type="number"
                step={0.1}
                min={0}
                value={form.mileage}
                onChange={(e) => updateField("mileage", +e.target.value)}
              />
            </label>
            <label>
              Engine (cc)
              <input
                type="number"
                min={0}
                value={form.engine}
                onChange={(e) => updateField("engine", +e.target.value)}
              />
            </label>
            <label>
              Max power (bhp)
              <input
                type="number"
                step={0.1}
                min={0}
                value={form.max_power}
                onChange={(e) => updateField("max_power", +e.target.value)}
              />
            </label>
          </div>

          <button className="submit" type="submit" disabled={loading || !options}>
            {loading ? "Estimating…" : "Estimate price"}
          </button>

          {error && <div className="banner banner-error small">{error}</div>}
        </form>

        <div className="card result-card">
          <span className="eyebrow">ESTIMATED SELLING PRICE</span>
          {result !== null ? (
            <>
              <div className="rupee-row">
                <span className="rupee-sign">₹</span>
                <Odometer value={result} />
              </div>
              <p className="disclaimer">
                Estimate only, based on historical market data. Actual sale price may vary.
              </p>
            </>
          ) : (
            <p className="placeholder">
              Fill in the form and hit <strong>Estimate price</strong> to see a valuation here.
            </p>
          )}
        </div>
      </div>

      <footer className="footer">
        Powered by a Random Forest regression model · FastAPI · React
      </footer>
    </div>
  );
}
