import gzip
import hashlib
import logging
import math
from pathlib import Path
from threading import Lock
from time import perf_counter

import joblib
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

from .schemas import Vehicle

LOG = logging.getLogger(__name__)
DATA_FILE = "cardekho_imputated.csv"
MODEL_FILE = "random_forest_model.pkl"
PACKAGED_MODEL_FILE = MODEL_FILE + ".gz"
DATA_HASH = "72481e7f9dbe00166742504d68fa5be466a0f271271c536316e1bf1af96a38b0"
MODEL_HASH = "974b04dbcc4990d8edc55cd49717ffe708d5b44540327ae21c7558208c4b9105"
MODEL_VERSION = f"rf-{MODEL_HASH[:12]}"
CATEGORIES = ("seller_type", "fuel_type", "transmission_type")
SPECS = ("vehicle_age", "km_driven", "mileage", "engine", "max_power", "seats")
LABELS = {
    "model": "Car model", "vehicle_age": "Vehicle age", "km_driven": "Distance driven",
    "mileage": "Mileage", "engine": "Engine capacity", "max_power": "Maximum power",
    "seats": "Seats", "seller_type": "Seller type", "fuel_type": "Fuel type",
    "transmission_type": "Transmission", "Unnamed: 0": "Legacy row index",
}


def checksum(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


class BoundsMonitor:
    def __init__(self):
        self.predictions = 0
        self.out_of_range = 0
        self.lock = Lock()

    def observe(self, predictions: int = 0, out_of_range: int = 0):
        with self.lock:
            self.predictions += predictions
            self.out_of_range += out_of_range

    def snapshot(self):
        with self.lock:
            return {"predictions": self.predictions, "rejected_outside_training_bounds": self.out_of_range}


class PriceProvider:
    """Reconstruct only the notebook's fitted preprocessing and load its forest."""

    version = MODEL_VERSION

    def __init__(self, directory: Path):
        self.directory = directory
        self.data = None
        self.model = None
        self.explainer = None
        self.error = None
        self.explanation_error = None
        self.explanation_lock = Lock()
        self.options_data = None
        self.loading = True
        self.monitor = BoundsMonitor()

    def load(self):
        try:
            dataset = self.directory / DATA_FILE
            if checksum(dataset) != DATA_HASH:
                raise ValueError("Training dataset checksum mismatch")
            self.data = pd.read_csv(dataset)
            self.options_data = self._vehicle_options()
            self.spec_limits = self.data[list(SPECS)].agg(["min", "max"])
            self.seat_counts = self.data["seats"].unique()
            original = self.data.drop(columns=["car_name", "brand", "selling_price"]).copy()
            self.encoder = LabelEncoder()
            original["model"] = self.encoder.fit_transform(original["model"])
            self.numeric = list(original.select_dtypes(include="number").columns)
            self.preprocessor = ColumnTransformer([
                ("OneHotEncoder", OneHotEncoder(drop="first"), list(CATEGORIES)),
                ("StandardScaler", StandardScaler(), self.numeric),
            ], remainder="passthrough").fit(original)
            if sklearn.__version__ != "1.9.0":
                raise ValueError("Forest artifact requires scikit-learn 1.9.0")
            package = self.directory / PACKAGED_MODEL_FILE
            weights = self.directory / MODEL_FILE
            with (gzip.open(package, "rb") if package.is_file() else weights.open("rb")) as artifact:
                if hashlib.file_digest(artifact, "sha256").hexdigest() != MODEL_HASH:
                    raise ValueError("Forest artifact checksum mismatch")
                artifact.seek(0)
                model = joblib.load(artifact)
            if model.n_features_in_ != len(self.preprocessor.get_feature_names_out()):
                raise ValueError("Forest and notebook preprocessing shapes differ")
            self.model = model
        except Exception:
            self.error = "Original price model could not be loaded."
            LOG.exception(self.error)
        finally:
            self.loading = False

    def status(self):
        state = "loading" if self.loading else "available" if self.model is not None else "error"
        return {"state": state, "version": self.version, "message": self.error, "checksum": MODEL_HASH}

    def options(self):
        return self.options_data

    def _vehicle_options(self):
        data = self.data
        labels = data[["model", "brand"]].drop_duplicates().groupby("model")["brand"].agg(
            lambda names: " / ".join(sorted(names))
        )
        options = [{"value": model, "label": f"{brand} {model}"} for model, brand in labels.items()]
        return {
            "models": sorted(options, key=lambda row: row["label"].casefold()),
            "brands": sorted(data["brand"].unique().tolist()),
            **{column: sorted(data[column].unique().tolist()) for column in CATEGORIES},
            "seats": sorted(int(value) for value in data.seats.unique() if value > 0),
            "bounds": {
                name: {"min": float(data[name].min()), "max": float(data[name].max())}
                for name in SPECS if name != "seats"
            },
        }

    def transform(self, vehicles: list[Vehicle]):
        frame = pd.DataFrame([car.model_dump() for car in vehicles])
        # The notebook sets this internal legacy index to 0 for manually entered cars.
        frame.insert(0, "Unnamed: 0", 0)
        if not frame["model"].isin(self.encoder.classes_).all():
            raise ValueError("Select a supported car model.")
        frame["model"] = self.encoder.transform(frame["model"])
        for category, allowed in zip(CATEGORIES, self.preprocessor.named_transformers_["OneHotEncoder"].categories_):
            if not frame[category].isin(allowed).all():
                raise ValueError(f"Select a supported {LABELS[category].lower()}.")
        limits = self.spec_limits
        outside = ((frame[list(SPECS)] < limits.loc["min"]) | (frame[list(SPECS)] > limits.loc["max"])).any(axis=1)
        if outside.any():
            self.monitor.observe(out_of_range=int(outside.sum()))
            raise ValueError("One or more specifications are outside the dataset's observed range.")
        if not frame["seats"].isin(self.seat_counts).all():
            raise ValueError("Select a supported number of seats.")
        return self.preprocessor.transform(frame)

    def predict(self, vehicles: list[Vehicle]):
        transformed = self.transform(vehicles)
        start = perf_counter()
        predictions = [float(price) for price in self.model.predict(transformed)]
        self.monitor.observe(predictions=len(predictions))
        LOG.info("valuation version=%s count=%d inference_ms=%.1f", self.version, len(vehicles), (perf_counter() - start) * 1000)
        return predictions

    def explain(self, car: Vehicle, price: float):
        if self.explanation_error:
            return None
        vector = self.transform([car])
        if hasattr(vector, "toarray"):
            vector = vector.toarray()
        try:
            with self.explanation_lock:
                if self.explanation_error:
                    return None
                if self.explainer is None:
                    import shap
                    self.explainer = shap.TreeExplainer(self.model, feature_perturbation="tree_path_dependent")
                values = self.explainer.shap_values(vector, check_additivity=False)[0]
                baseline = float(self.explainer.expected_value[0])
            contributions = {}
            for name, value in zip(self.preprocessor.get_feature_names_out(), values):
                group, feature = name.split("__", 1)
                if group == "OneHotEncoder":
                    feature = next(key for key in CATEGORIES if feature.startswith(key + "_"))
                label = LABELS[feature]
                contributions[label] = contributions.get(label, 0.0) + float(value)
            if not math.isclose(baseline + sum(contributions.values()), price, abs_tol=0.05, rel_tol=1e-6):
                raise ValueError("SHAP values do not reconstruct the model prediction")
            return {
                "method": "Tree SHAP", "baseline": baseline,
                "factors": sorted(
                    [{"name": name, "value": value} for name, value in contributions.items()],
                    key=lambda factor: abs(factor["value"]), reverse=True,
                ),
            }
        except Exception:
            self.explanation_error = "A verified individual explanation is unavailable."
            LOG.exception(self.explanation_error)
            return None
