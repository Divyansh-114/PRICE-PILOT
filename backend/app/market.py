import pandas as pd

from .pricing import DATA_HASH, DATA_FILE
from .schemas import Recommend, Vehicle


class HistoricalMarket:
    version = f"cardekho-{DATA_HASH[:12]}"

    def __init__(self, data: pd.DataFrame, updated: str | None):
        self.data = data
        self.updated = updated

    def status(self):
        return {"state": "available", "version": self.version, "message": "Historical training dataset"}

    def metadata(self):
        return {
            "source": DATA_FILE, "version": self.version, "checksum": DATA_HASH,
            "last_updated": self.updated, "type": "Historical training dataset",
            "observations": len(self.data),
        }

    def catalogue(self, query: str, limit: int = 20):
        rows = self.data.loc[self.data["seats"] > 0]
        if query:
            labels = rows.brand + " " + rows.model + " " + rows.fuel_type + " " + rows.transmission_type
            for word in query.casefold().split():
                rows = rows.loc[labels.loc[rows.index].str.casefold().str.contains(word, regex=False)]
        return [
            {"label": f"{row['brand']} {row['model']}", "vehicle": vehicle_of(row)}
            for row in rows.drop_duplicates(["brand", "model", "fuel_type", "transmission_type"]).head(limit).to_dict("records")
        ]

    def overview(self, brand=None, fuel=None, transmission=None, seller=None):
        df = self.data
        for column, value in {"brand": brand, "fuel_type": fuel, "transmission_type": transmission, "seller_type": seller}.items():
            if value:
                df = df[df[column] == value]

        def counts(field, limit=12):
            return [{"name": str(name), "value": int(count)} for name, count in df[field].value_counts().head(limit).items()]

        def averages(field, limit=30):
            stats = df.groupby(field, observed=True).selling_price.agg(["mean", "size"])
            if field == "brand":
                stats = stats.nlargest(limit, "size")
            return [{"name": str(name), "value": round(row["mean"]), "count": int(row["size"])} for name, row in stats.iterrows()]

        distance = df.assign(distance=pd.cut(df.km_driven, [-1, 30_000, 60_000, 100_000, 150_000, float("inf")],
                                            labels=["≤30k", "30–60k", "60–100k", "100–150k", "150k+"]))
        prices = df.assign(price_band=pd.cut(df.selling_price, [-1, 300_000, 600_000, 1_000_000, 2_000_000, float("inf")],
                                            labels=["≤3L", "3–6L", "6–10L", "10–20L", "20L+"]))
        return {
            **self.metadata(), "count": len(df), "average": round(df.selling_price.mean()) if len(df) else None,
            "brands": averages("brand", 12), "age": averages("vehicle_age"),
            "fuel": counts("fuel_type"), "transmission": counts("transmission_type"),
            "models": counts("car_name"), "sellers": counts("seller_type"),
            "distance": [{"name": str(k), "value": round(v)} for k, v in distance.groupby("distance", observed=True).selling_price.mean().items()],
            "prices": [{"name": str(k), "value": int(v)} for k, v in prices.price_band.value_counts(sort=False).items()],
        }

    def trends(self):
        return {"available": False, "points": [], "message": "This dataset has no listing dates for historical price trends."}


def vehicle_of(row):
    return Vehicle(**{name: row[name] for name in Vehicle.model_fields}).model_dump()


class RulesRecommender:
    version = "historical-rules-v1"

    def __init__(self, data: pd.DataFrame):
        self.data = data

    def status(self):
        return {"state": "available", "version": self.version, "message": "Rule-based historical matches"}

    def recommend(self, criteria: Recommend):
        df = self.data
        match = (
            df.selling_price.between(criteria.minimum, criteria.maximum)
            & (df.mileage >= criteria.minimum_mileage) & (df.seats > 0)
        )
        for column in ("brand", "fuel_type", "transmission_type"):
            selected = getattr(criteria, column)
            if selected:
                match &= df[column].str.casefold() == selected.casefold()
        minimum_seats = max(criteria.seats or 1, 5 if criteria.usage == "family" else 1)
        rank = {
            "city": ["mileage", "selling_price"], "highway": ["max_power", "km_driven"],
            "family": ["seats", "selling_price"], "any": ["selling_price", "km_driven"],
        }[criteria.usage]
        ranked = df[match & (df.seats >= minimum_seats)].sort_values(
            rank, ascending=[criteria.usage == "any", True], kind="stable",
        )
        rows = ranked.drop_duplicates(["brand", "model"]).head(12).to_dict("records")
        return {"method": "Rule-based historical matches", "version": self.version, "matches": [
            {"name": row["brand"] + " " + row["model"], "historical_price": row["selling_price"], "vehicle": vehicle_of(row)}
            for row in rows
        ]}
