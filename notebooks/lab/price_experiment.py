"""Bounded model comparison and split conformal evaluation on Google Colab."""
import gc
import hashlib
import json
import math
import os
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import psutil
import sklearn
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor, VotingRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit, learning_curve
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor
from threadpoolctl import threadpool_limits

from dataset import CATEGORICAL, DATASET_DIGEST, FEATURES, NUMERIC, SOURCE, TARGET, audit, digest, load_snapshot, prepare

SEED = 42
N_JOBS = 2
SIZE_BUDGET = 32 * 1024 * 1024
LATENCY_BUDGET_MS = 75
LABELS = {'MAE': 'INR', 'MSE': 'INR²', 'RMSE': 'INR', 'Median AE': 'INR', 'R²': 'score', 'MAPE': '%', 'SMAPE': '%'}
CSV_NAMES = {'R²':'r2','MAE':'mae_inr','MSE':'mse_inr_squared','RMSE':'rmse_inr','Median AE':'median_ae_inr',
             'MAPE':'mape_pct','SMAPE':'smape_pct','cv_mae_mean':'cv_mae_mean_inr','cv_mae_std':'cv_mae_std_inr',
             'size_bytes':'artifact_bytes'}


def require_colab():
    from google import colab  # noqa: F401
    if not os.environ.get('COLAB_RELEASE_TAG'):
        raise RuntimeError('Connect to a hosted Google Colab runtime to run experiments.')


def write_json(path, contents):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(contents, indent=2, allow_nan=False, default=lambda value: value.item()), encoding='utf-8')
    temporary.replace(path)


def grouped_split(groups):
    remaining = np.arange(len(groups))
    indices = {}
    for offset, (label, fraction) in enumerate((('test', .15), ('calibration', .15/.85), ('validation', .15/.70))):
        fit, held = next(GroupShuffleSplit(n_splits=1, test_size=fraction, random_state=SEED+offset)
                         .split(remaining, groups=groups[remaining]))
        indices[label], remaining = remaining[held], remaining[fit]
    indices['train'] = remaining
    group_sets = [set(groups[part]) for part in indices.values()]
    assert sum(map(len, group_sets)) == len(set.union(*group_sets)), 'A group crossed a split.'
    return indices


def preprocessing():
    def numeric(log=False):
        steps = [('median', SimpleImputer(strategy='median'))]
        if log:
            steps.append(('log', FunctionTransformer(np.log1p, feature_names_out='one-to-one')))
        return Pipeline([*steps, ('scale', StandardScaler())])

    return ColumnTransformer([
        ('numeric', numeric(), [name for name in NUMERIC if name != 'km_driven']),
        ('distance', numeric(log=True), ['km_driven']),
        ('category', Pipeline([('missing', SimpleImputer(strategy='most_frequent')),
                               ('encode', OneHotEncoder(handle_unknown='infrequent_if_exist', min_frequency=8,
                                                        sparse_output=False))]), list(CATEGORICAL)),
    ])


def candidates():
    forest = RandomForestRegressor(n_estimators=80, min_samples_leaf=3, max_features=.8, n_jobs=1, random_state=SEED)
    histogram = HistGradientBoostingRegressor(max_iter=160, early_stopping=False, random_state=SEED)
    return {
        'Linear regression': (LinearRegression(), {}),
        'Ridge': (Ridge(), {'alpha': [1, 20, 100]}),
        'Lasso': (Lasso(max_iter=2500), {'alpha': [500, 2500, 10000]}),
        'Elastic Net': (ElasticNet(max_iter=2500, l1_ratio=.65), {'alpha': [.01, .1, 1]}),
        'Decision tree': (DecisionTreeRegressor(min_samples_leaf=8, random_state=SEED), {'max_depth': [8, 15, None]}),
        'Random Forest': (forest, {'max_depth': [14, 22], 'min_samples_leaf': [3, 8]}),
        'Extra Trees': (ExtraTreesRegressor(n_estimators=80, min_samples_leaf=3, n_jobs=1, random_state=SEED),
                        {'max_depth': [14, 22], 'max_features': [.7, 1.0]}),
        'Histogram boosting': (histogram, {'max_leaf_nodes': [15, 31], 'learning_rate': [.06, .12]}),
        'Tabular MLP': (TransformedTargetRegressor(regressor=MLPRegressor(max_iter=140, batch_size=256,
                         random_state=SEED), func=np.log1p, inverse_func=np.expm1),
                        {'regressor__hidden_layer_sizes': [(48, 24), (64, 32, 16)]}),
        'Voting ensemble': (VotingRegressor([('ridge', Ridge(alpha=20)), ('forest', forest), ('boost', histogram)],
                          n_jobs=1), {'weights': [[1, 3, 3], [1, 2, 5]]}),
    }


def prediction(model, rows):
    values = np.asarray(model.predict(rows))
    if not np.isfinite(values).all():
        raise ValueError('Predictions include nonfinite values.')
    return np.clip(values, 1, 1_000_000_000)


def negative_mae(model, rows, target):
    return -mean_absolute_error(target, prediction(model, rows))


def indicators(target, predicted):
    target = np.asarray(target)
    mse = mean_squared_error(target, predicted)
    error = np.abs(target - predicted)
    return {'R²': r2_score(target, predicted), 'MAE': error.mean(), 'MSE': mse, 'RMSE': math.sqrt(mse),
            'Median AE': median_absolute_error(target, predicted), 'MAPE': 100*(error/target).mean(),
            'SMAPE': 200*(error/(np.abs(target)+np.abs(predicted))).mean()}


def benchmark(model, rows):
    subset = rows.iloc[:min(32, len(rows))]
    _ = prediction(model, subset)
    elapsed = []
    for i in range(48):
        index = i % len(subset)
        start = perf_counter()
        prediction(model, subset.iloc[index:index+1])
        elapsed.append((perf_counter() - start)*1000)
    return {'latency_p50_ms': float(np.median(elapsed)), 'latency_p95_ms': float(np.quantile(elapsed, .95)),
            'process_rss_mib': psutil.Process().memory_info().rss/(1024**2)}


def compare(train_x, train_y, validation_x, validation_y, groups, checkpoint):
    checkpoint.mkdir(parents=True, exist_ok=True)
    signature = hashlib.sha256(Path(__file__).read_bytes() + Path(__file__).with_name('dataset.py').read_bytes()
                               + f'{sklearn.__version__}:{DATASET_DIGEST}:{SEED}'.encode()).hexdigest()
    checkpoint = checkpoint / signature[:18]
    checkpoint.mkdir(exist_ok=True)
    cv = GroupKFold(n_splits=3, shuffle=True, random_state=SEED)
    results = []
    for index, (name, (estimator, grid)) in enumerate(candidates().items()):
        artifact = checkpoint / f'{index}.joblib'
        record_path = checkpoint / f'{index}.json'
        if artifact.is_file() and record_path.is_file():
            row = json.loads(record_path.read_text(encoding='utf-8'))
            if row.get('model_sha256') == digest(artifact):
                results.append(row)
                print(f'Resumed {name}', flush=True)
                continue
        print(f'Training {name}', flush=True)
        search = GridSearchCV(Pipeline([('prepare', preprocessing()), ('model', estimator)]),
                              {'model__'+key: value for key,value in grid.items()}, cv=cv, scoring=negative_mae,
                              n_jobs=N_JOBS, error_score='raise')
        with threadpool_limits(1):
            search.fit(train_x, train_y, groups=groups)
            model = search.best_estimator_
            joblib.dump(model, artifact, compress=3)
            row = {'model': name, 'artifact': str(artifact), 'model_sha256': digest(artifact),
                   'size_bytes': artifact.stat().st_size, 'hyperparameters': search.best_params_,
                   'cv_mae_mean': -search.best_score_,
                   'cv_mae_std': float(search.cv_results_['std_test_score'][search.best_index_]),
                   'cv_mae_folds': [-float(search.cv_results_[f'split{fold}_test_score'][search.best_index_]) for fold in range(3)],
                   'fit_seconds': search.refit_time_, 'training': indicators(train_y, prediction(model, train_x)),
                   'validation': indicators(validation_y, prediction(model, validation_x)), **benchmark(model, validation_x)}
        write_json(record_path, row)
        results.append(row)
        print(f'{name}: validation MAE INR {row["validation"]["MAE"]:,.0f}', flush=True)
        del search, model
        gc.collect()
    return results


def calibrate(y_cal, p_cal, cal_groups, y_test, p_test, test_groups, segments):
    # Repeated specifications are dependent. A group maximum provides a conservative
    # split-conformal score for the complete group under group exchangeability.
    residuals = (pd.DataFrame({'group': cal_groups, 'error': np.abs(np.asarray(y_cal)-p_cal)})
                 .groupby('group').error.max().to_numpy())
    y_test = np.asarray(y_test)
    results = []
    for target in (.90, .95):
        rank = math.ceil((len(residuals)+1)*target)
        if rank > len(residuals):
            raise ValueError('Insufficient independent calibration rows.')
        radius = float(np.partition(residuals, rank-1)[rank-1])
        lower, upper = np.maximum(0, p_test-radius), np.minimum(1_000_000_000, p_test+radius)
        covered = (y_test>=lower)&(y_test<=upper)
        group_covered = pd.DataFrame({'group':test_groups, 'covered':covered}).groupby('group').covered.all()
        rows = segments.assign(covered=covered, width=upper-lower)
        by_segment = {
            field: rows.groupby(field, observed=True).agg(samples=('covered','size'),
                empirical_coverage=('covered','mean'), mean_width_inr=('width','mean')).to_dict(orient='index')
            for field in segments.columns
        }
        results.append({'target_coverage': target, 'empirical_coverage': float(covered.mean()),
                        'mean_width_inr': float((upper-lower).mean()), 'median_width_inr': float(np.median(upper-lower)),
                        'radius_inr': radius, 'calibration_n': len(residuals), 'calibration_rows':len(y_cal),
                        'test_n': len(covered), 'test_groups':len(group_covered),
                        'test_complete_group_coverage':float(group_covered.mean()), 'segments': by_segment})
    return results


def measure(label, value, unit):
    return {'label': label, 'value': float(value), 'unit': unit}


def run(repo, output, checkpoint):
    require_colab()
    from diagnostics import dataset_figures, experiment_figures

    output.mkdir(parents=True, exist_ok=True)
    raw = load_snapshot(repo / 'original_ml/cardekho_imputated.csv')
    clean, groups = prepare(raw)
    dataset_figures(raw, clean, output / 'figures')
    splits = grouped_split(groups)
    x = clean.loc[:, list(FEATURES)]
    y = clean[TARGET]
    write_json(output / 'dataset_audit.json', {**audit(raw), 'clean_rows':len(clean), 'clean_groups':len(set(groups)),
               'split_sizes':{key:len(value) for key,value in splits.items()}, 'source':SOURCE, 'sha256':DATASET_DIGEST})
    train, validation = (splits[key] for key in ('train', 'validation'))
    rows = compare(x.iloc[train], y.iloc[train], x.iloc[validation], y.iloc[validation], groups[train], checkpoint)
    eligible = [row for row in rows if row['size_bytes'] <= SIZE_BUDGET and row['latency_p95_ms'] <= LATENCY_BUDGET_MS]
    if not eligible:
        write_json(output / 'comparison.json', rows)
        raise ValueError('No candidate fits the preview size and latency budgets.')
    rank = lambda row: (row['validation']['MAE'], row['latency_p95_ms'], row['size_bytes'])
    eligible.sort(key=rank)
    winner = eligible[0]
    shortlist = [row['model'] for row in eligible[:3]]
    if 'Random Forest' not in shortlist:
        shortlist.append('Random Forest')
    write_json(output / 'selection.json', {'selected':winner['model'], 'criterion':'validation MAE under resource gates',
                                          'shortlisted':shortlist, 'test_selected':False})
    model = joblib.load(winner['artifact'])
    calibration, test = (splits[key] for key in ('calibration', 'test'))
    y_test = y.iloc[test].to_numpy()
    with threadpool_limits(1):
        for row in rows:
            if row['model'] in shortlist:
                candidate = model if row is winner else joblib.load(row['artifact'])
                row['test'] = indicators(y_test, prediction(candidate, x.iloc[test]))
        pred = prediction(model, x.iloc[test])
        importance = permutation_importance(model, x.iloc[validation], y.iloc[validation], scoring=negative_mae,
                                            n_repeats=4, random_state=SEED, n_jobs=1)
        cv = GroupKFold(n_splits=3, shuffle=True, random_state=SEED)
        curve = learning_curve(model, x.iloc[train], y.iloc[train], groups=groups[train], cv=cv,
                               scoring=negative_mae, train_sizes=[.35,.65,1.0], n_jobs=N_JOBS)
    bands = pd.cut(y.iloc[test], bins=[0,350000,700000,1500000,float('inf')],
                   labels=['Under 3.5 lakh','3.5 to 7 lakh','7 to 15 lakh','Above 15 lakh'])
    segments = x.iloc[test][['fuel_type','transmission_type','model']].copy().fillna('Unknown')
    segments['model'] = segments['model'].where(segments['model'].isin(segments['model'].value_counts().head(12).index), 'Other')
    segments['price_band'] = bands.astype(str)
    intervals = calibrate(y.iloc[calibration], prediction(model, x.iloc[calibration]), groups[calibration],
                          y_test, pred, groups[test], segments)
    error_table = segments.assign(error=np.abs(y_test-pred))
    error_by_segment = {name:error_table.groupby(name, observed=True).error.agg(['size','mean','median']).to_dict(orient='index')
                        for name in segments.columns}
    figure_notes = experiment_figures(model, rows, x.iloc[train], x.iloc[test], y_test, pred, error_table,
                                     importance, curve, intervals, output / 'figures')
    public_rows = [{key:value for key,value in row.items() if key != 'artifact'} for row in rows]
    results = {'selected':winner['model'], 'models':public_rows, 'interval_evaluation':intervals,
               'segment_errors':error_by_segment, 'seed':SEED, 'sklearn':sklearn.__version__,
               'library_versions':{'pandas':pd.__version__,'numpy':np.__version__,'joblib':joblib.__version__},
               'notes':figure_notes}
    write_json(output / 'comparison.json', results)
    flattened = []
    for row in public_rows:
        for split in ('training','validation','test'):
            if split in row:
                flattened.append({'model':row['model'], 'split':split, **row[split],
                    **{key:row[key] for key in ('cv_mae_mean','cv_mae_std','fit_seconds','latency_p95_ms','size_bytes','process_rss_mib')}})
    pd.DataFrame(flattened).rename(columns=CSV_NAMES).to_csv(output / 'MODEL_METRICS.csv', index=False)
    write_json(output / 'MODEL_METRICS.json', results)
    bundle(output, winner, rows, x.iloc[train], test, intervals, importance)
    print(pd.DataFrame(flattened).round(3).to_string(index=False), flush=True)


def bundle(output, winner, rows, train_x, test, intervals, importance):
    import shutil

    deployed = output / 'ml_models' / 'price'
    reports = output / 'ml_models' / 'evaluation'
    deployed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    model_file = deployed / 'model.joblib'
    shutil.copyfile(winner['artifact'], model_file)
    sha = digest(model_file)
    version = f'listings-{sha[:12]}'
    reference = {name:train_x[name].mode().iloc[0] for name in CATEGORICAL}
    reference.update({name:float(train_x[name].median()) for name in NUMERIC})
    for name in ('vehicle_age','km_driven','seats'):
        reference[name] = int(round(reference[name]))
    write_json(deployed / 'manifest.json', {'schema_version':1,'version':version,'model_sha256':sha,
               'sklearn_version':sklearn.__version__,'algorithm':winner['model'],'target':'advertised_price_inr',
               'features':list(FEATURES),'reference':reference})
    write_json(deployed / 'calibration.json', {'model_sha256':sha, 'calibration_size':intervals[0]['calibration_n'],
               'radius_90':intervals[0]['radius_inr'],'radius_95':intervals[1]['radius_inr']})
    context = {'schema_version':1,'model_sha256':sha,'protocol':'internal_grouped_holdout',
               'dataset':'CarDekho listing snapshot','target':'Advertised used-car prices in INR','training_samples':len(train_x),
               'evaluation_samples':len(test),'limitations':['Internal grouped holdout of archived listings.',
                           'Completed-transaction accuracy is unverified.', 'Electric vehicles excluded from this candidate.']}
    write_json(reports / 'price.json', {**context, 'model_version':version,
               'metrics':[measure(key, value, LABELS[key]) for key,value in winner['test'].items()],
               'charts':[{'title':'Validation MAE by candidate','points':[measure(row['model'], row['validation']['MAE'],'INR') for row in rows]},
                         {'title':'Validation permutation importance (change in MAE)','points':[
                             measure(field,value,'INR') for field,value in zip(FEATURES,importance.importances_mean)]}]})
    write_json(reports / 'interval.json', {**context,'model_version':version+'-conformal',
               'metrics':[metric for row in intervals for metric in (
                   measure(f'{row["target_coverage"]:.0%} interval empirical coverage',100*row['empirical_coverage'],'%'),
                   measure(f'{row["target_coverage"]:.0%} interval complete group coverage',100*row['test_complete_group_coverage'],'%'),
                   measure(f'{row["target_coverage"]:.0%} interval mean width',row['mean_width_inr'],'INR'),
                   measure(f'{row["target_coverage"]:.0%} interval median width',row['median_width_inr'],'INR'),
               )], 'charts':[]})
    write_json(output / 'feature_schema.json', {'inputs':list(FEATURES), 'prediction':'advertised_price_inr',
               'dataset_source':SOURCE,'dataset_license':'ODbL-1.0 / DbCL-1.0','dataset_sha256':DATASET_DIGEST})
