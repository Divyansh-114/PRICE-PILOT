"""Calibrate a fixed listing-price model against consented new data. Hosted Colab only."""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .dataset import CATEGORICAL, FEATURES, NUMERIC, load_snapshot, prepare
from .price_experiment import require_colab, write_json

LEVELS = (.90, .95)
PREMIUM = 1_500_000
SCALES = {
    'additive': lambda p: np.ones(len(p)),
    'sqrt_price': lambda p: np.sqrt(np.maximum(p, 250_000) / 500_000),
    'relative': lambda p: np.maximum(p, 250_000) / 500_000,
}


def lower_wilson(hits, n):
    if not n:
        return None
    z = 1.959963984540054
    q = hits / n
    return float((q + z*z/(2*n) - z*math.sqrt((q*(1-q)+z*z/(4*n))/n)) / (1+z*z/n))


def stats(rows):
    grouped = rows.groupby('vehicle_group').covered.all()
    return {'rows': len(rows), 'groups': len(grouped),
            'row_coverage': float(rows.covered.mean()) if len(rows) else None,
            'group_coverage': float(grouped.mean()) if len(grouped) else None,
            'group_wilson_95_low': lower_wilson(int(grouped.sum()),len(grouped)),
            'group_wilson_95_high': 1-lower_wilson(int((~grouped).sum()),len(grouped)) if len(grouped) else None,
            'mean_width_inr': float(rows.width.mean()) if len(rows) else None,
            'median_width_inr': float(rows.width.median()) if len(rows) else None}


def fit(calibration, method, level):
    score = calibration.assign(score=(calibration.actual-calibration.prediction).abs()/SCALES[method](calibration.prediction))
    group_scores = np.sort(score.groupby('vehicle_group').score.max().to_numpy())
    index = math.ceil((len(group_scores)+1)*level)-1
    if index >= len(group_scores):
        raise ValueError('The calibration period needs more independent vehicle groups.')
    return float(group_scores[index])


def review(frame, method, level, radius):
    margin = radius*SCALES[method](frame.prediction)
    lower, upper = np.maximum(0,frame.prediction-margin), frame.prediction+margin
    rows = frame.assign(covered=frame.actual.between(lower,upper), width=upper-lower)
    all_rows = stats(rows)
    premium = stats(rows.loc[rows.actual >= PREMIUM])
    predicted_premium = stats(rows.loc[rows.prediction >= PREMIUM])
    enough = min(premium['groups'],predicted_premium['groups']) >= 100 and all_rows['groups'] >= 400
    coverage = enough and all(group['group_coverage'] >= level-.03 and group['group_wilson_95_low'] >= level-.06
                              for group in (all_rows,premium,predicted_premium))
    width_limit = (0.80 if level==.90 else 1.05)*rows.prediction.median()
    categories = {field:{str(name):stats(group) for name,group in rows.groupby(field)}
                  for field in ('fuel_type','transmission_type','price_band')}
    return {'nominal':level,'radius':radius,'overall':all_rows,'actual_premium':premium,
            'predicted_premium':predicted_premium,'categories':categories,'median_width_limit_inr':float(width_limit),
            'passes':bool(coverage and all_rows['median_width_inr'] <= width_limit)}


def features_key(frame):
    keys=frame.loc[:,FEATURES].copy()
    for name in CATEGORICAL:
        keys[name]=keys[name].astype('string').str.strip().str.casefold()
    keys[list(NUMERIC)]=keys[list(NUMERIC)].apply(pd.to_numeric,errors='coerce').round(6)
    return pd.util.hash_pandas_object(keys,index=False)


def run(model, archive_path:Path, csv:Path, boundaries, output:Path, provenance):
    require_colab()
    if not all(provenance.get(k) for k in ('source','license','permission','target_definition','independence')):
        raise ValueError('Document the listing provenance, use rights, target, and sampling independence.')
    dates=pd.to_datetime(list(boundaries),utc=True,errors='raise').as_unit('ns')
    if len(dates)!=3 or not (dates[0]<dates[1]<dates[2]):
        raise ValueError('Set ordered design-fit, design-validation and final calibration dates in advance.')
    frame=pd.read_csv(csv, dtype={'vehicle_group':'string'})
    frame['actual']=pd.to_numeric(frame.pop('advertised_price_inr'),errors='raise')
    frame['date']=pd.to_datetime(frame.pop('listing_date'),utc=True,errors='raise')
    if frame[['vehicle_group','actual','date',*FEATURES]].isna().any().any():
        raise ValueError('The held-out data requires complete specifications, target, date and stable vehicle groups.')
    if (~frame.actual.between(1,1e9)).any() or frame.fuel_type.str.strip().str.casefold().eq('electric').any():
        raise ValueError('The fixed listing forest expects valid INR amounts and non-EV records.')
    known,_=prepare(load_snapshot(archive_path))
    frame['fingerprint']=features_key(frame).to_numpy()
    if frame.fingerprint.isin(features_key(known)).any():
        raise ValueError('Review potential archive overlap before proceeding.')
    frame=frame.drop_duplicates().copy()
    frame['period']=np.searchsorted(dates.asi8, frame.date.astype('datetime64[ns, UTC]').astype('int64').to_numpy(),side='right')
    if (frame.groupby('vehicle_group').period.nunique()>1).any() or (frame.groupby('fingerprint').period.nunique()>1).any():
        raise ValueError('Vehicles or identical inputs cross the preregistered calendar periods.')
    if frame.period.nunique()!=4:
        raise ValueError('Independent design fit, design validation, final calibration and final test periods are required.')
    frame['price_band']=pd.cut(frame.actual,[0,350_000,700_000,PREMIUM,1e9],labels=['<3.5L','3.5–7L','7–15L','15L+'])
    design=frame.loc[frame.period.lt(2)].copy()
    design['prediction']=model.predict(design[list(FEATURES)])
    fit_rows=design.loc[design.period.eq(0)]
    validation=design.loc[design.period.eq(1)]
    trials={method:[review(validation,method,c,fit(fit_rows,method,c)) for c in LEVELS] for method in SCALES}
    cleared=[name for name,levels in trials.items() if all(x['passes'] for x in levels)]
    study={'dataset':provenance,'split_rows':frame.period.value_counts().sort_index().to_dict(),
           'split_vehicle_groups':frame.groupby('period').vehicle_group.nunique().to_dict(),
           'boundaries':[str(date) for date in dates],'design':trials,'final':None,'eligible':False}
    output.mkdir(parents=True, exist_ok=True)
    if cleared:
        winner=min(cleared,key=lambda name:sum(x['overall']['median_width_inr'] for x in trials[name]))
        write_json(output/'locked_study.json',{**study,'selected':winner})
        late=frame.loc[frame.period.ge(2)].copy()
        late['prediction']=model.predict(late[list(FEATURES)])
        calibration=late.loc[late.period.eq(2)]
        test=late.loc[late.period.eq(3)]
        final=[review(test,winner,c,fit(calibration,winner,c)) for c in LEVELS]
        study.update(selected=winner,final=final,eligible=all(result['passes'] for result in final))
    write_json(output/'adaptive_interval_results.json',study)
    return study
