"""Audit and prepare the licensed, archived CarDekho listing snapshot."""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE = 'https://www.kaggle.com/datasets/manishkr1754/cardekho-used-car-data'
DATASET_DIGEST = '72481e7f9dbe00166742504d68fa5be466a0f271271c536316e1bf1af96a38b0'
CATEGORICAL = ('model', 'seller_type', 'fuel_type', 'transmission_type')
NUMERIC = ('vehicle_age', 'km_driven', 'mileage', 'engine', 'max_power', 'seats')
FEATURES = ('model', *NUMERIC, 'seller_type', 'fuel_type', 'transmission_type')
TARGET = 'selling_price'


def digest(path: Path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def load_snapshot(path: Path):
    if digest(path) != DATASET_DIGEST:
        raise ValueError('The licensed CarDekho snapshot does not match its expected digest.')
    return pd.read_csv(path)


def audit(frame):
    business_columns = frame.drop(columns=['Unnamed: 0'], errors='ignore')
    price = frame[TARGET]
    quartiles = price.quantile([.25, .75])
    iqr = quartiles.iloc[1] - quartiles.iloc[0]
    return {
        'rows': len(frame), 'columns': len(frame.columns),
        'missing_by_field': frame.isna().sum().to_dict(),
        'distinct_by_field': business_columns.nunique().to_dict(),
        'duplicate_business_rows': int(business_columns.duplicated().sum()),
        'repeated_input_rows': int(frame.duplicated(list(FEATURES)).sum()),
        'repeated_input_groups': int(frame.groupby(list(FEATURES), dropna=False).size().gt(1).sum()),
        'price_outliers_1_5_iqr': int(((price < quartiles.iloc[0] - 1.5 * iqr) |
                                      (price > quartiles.iloc[1] + 1.5 * iqr)).sum()),
        'numeric': frame[[*NUMERIC, TARGET]].describe(percentiles=[.01, .25, .5, .75, .95, .99]).round(2).to_dict(),
        'categories': {field: frame[field].value_counts().to_dict()
                       for field in ('fuel_type', 'transmission_type', 'seller_type')},
    }


def prepare(frame):
    clean = frame.loc[:, [*FEATURES, TARGET]].copy()
    for name in CATEGORICAL:
        clean[name] = clean[name].str.strip().replace('', np.nan)
    for name in (*NUMERIC, TARGET):
        clean[name] = pd.to_numeric(clean[name], errors='coerce').replace([np.inf, -np.inf], np.nan)
    limits = {'vehicle_age': (0, 100), 'km_driven': (0, 10_000_000), 'mileage': (.001, 500),
              'engine': (.001, 20_000), 'max_power': (.001, 3000), 'seats': (1, 50)}
    for name, (lo, hi) in limits.items():
        clean[name] = clean[name].where(clean[name].between(lo, hi))
    valid = clean[TARGET].between(1, 1_000_000_000)
    valid &= ~frame['fuel_type'].astype(str).str.casefold().eq('electric')
    # Row identity and advertised target are deliberately excluded from group fingerprints.
    clean = clean.loc[valid].drop_duplicates().reset_index(drop=True)
    keys = clean.loc[:, FEATURES].copy()
    for field in CATEGORICAL:
        keys[field] = keys[field].str.casefold()
    keys[list(NUMERIC)] = keys[list(NUMERIC)].round(6)
    groups = pd.util.hash_pandas_object(keys, index=False).to_numpy()
    return clean, groups
