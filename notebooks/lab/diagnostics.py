"""Publication figures from observed data and actual Colab model outputs."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from dataset import FEATURES, NUMERIC, TARGET

sns.set_theme(style='whitegrid', palette='colorblind')


def save(path, name, figure):
    path.mkdir(parents=True, exist_ok=True)
    figure.savefig(path / f'{name}.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(figure)


def dataset_figures(raw, clean, path):
    figure, axes = plt.subplots(2, 4, figsize=(15, 7))
    for name, axis in zip((*NUMERIC,TARGET), axes.flat):
        axis.hist(clean[name].dropna(), bins=35, color='#6548c4')
        axis.set_title(name.replace('_',' ').title())
        if name == TARGET:
            axis.set_xlabel('Advertised price in INR')
    axes.flat[-1].axis('off')
    figure.tight_layout()
    save(path,'feature_and_target_distributions',figure)
    figure, axis = plt.subplots(figsize=(8,5))
    pd.DataFrame({'Archived':raw.isna().sum(), 'After checks':clean.isna().sum()}).dropna().plot.barh(ax=axis)
    axis.set_xlabel('Missing cells by field')
    save(path,'missing_values',figure)
    figure, axis=plt.subplots(figsize=(8,6))
    sns.heatmap(clean[[*NUMERIC,TARGET]].corr(method='spearman'),annot=True,fmt='.2f',center=0,cmap='vlag',ax=axis)
    axis.set_title('Spearman rank correlations')
    save(path,'correlation_heatmap',figure)


def experiment_figures(model, rows, train, test, y, pred, errors, importance, curve, intervals, path):
    figure, axes = plt.subplots(1,3,figsize=(15,4))
    axes[0].scatter(y,pred,s=7,alpha=.45); end=max(y.max(),pred.max())
    axes[0].plot([0,end],[0,end],color='#df535c'); axes[0].set(xlabel='Actual listing price (INR)',ylabel='Estimated (INR)')
    axes[1].scatter(pred,y-pred,s=7,alpha=.45); axes[1].axhline(0,color='#df535c')
    axes[1].set(xlabel='Estimated listing price (INR)',ylabel='Residual (INR)')
    axes[2].hist(y-pred,bins=38,color='#6548c4'); axes[2].set(xlabel='Residual (INR)',ylabel='Count')
    figure.tight_layout(); save(path,'heldout_predictions_and_residuals',figure)

    ordered=sorted(rows,key=lambda row:row['validation']['MAE'],reverse=True)
    figure, axes=plt.subplots(1,2,figsize=(14,6), layout='constrained')
    axes[0].barh([row['model'] for row in ordered],[row['validation']['MAE'] for row in ordered],color='#6548c4')
    axes[0].set_xlabel('Validation MAE (INR)')
    axes[1].boxplot([row['cv_mae_folds'] for row in ordered],orientation='horizontal',tick_labels=[row['model'] for row in ordered])
    axes[1].set_xlabel('Grouped CV MAE (INR)')
    save(path,'model_comparison_and_cv',figure)

    figure,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    counts,training,validation=curve
    for values,name in ((training,'Training'),(validation,'Grouped CV')):
        axes[0].plot(counts,-values.mean(axis=1),marker='o',label=name)
    axes[0].set(xlabel='Rows used for fold training',ylabel='MAE (INR)'); axes[0].legend()
    pd.Series(importance.importances_mean,index=FEATURES).sort_values().plot.barh(ax=axes[1],color='#6548c4')
    axes[1].set_xlabel('Validation MAE increase after permutation (INR)')
    save(path,'learning_curve_and_importance',figure)

    figure,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    sns.boxplot(data=errors,x='error',y='price_band',showfliers=False,ax=axes[0]); axes[0].set_xlabel('Absolute error (INR)')
    sns.boxplot(data=errors,x='error',y='fuel_type',showfliers=False,ax=axes[1]); axes[1].set_xlabel('Absolute error (INR)')
    save(path,'segment_error_distributions',figure)

    figure,axis=plt.subplots(figsize=(7,5))
    for interval in intervals:
        frame=pd.DataFrame(interval['segments']['price_band']).T
        axis.plot(frame.index,frame['empirical_coverage'],marker='o',label=f'{interval["target_coverage"]:.0%} target')
    axis.set(ylim=(0,1.02),ylabel='Empirical coverage',xlabel='Held-out advertised price')
    axis.tick_params(axis='x',rotation=20); axis.legend(); save(path,'coverage_by_price',figure)

    notes=[]
    try:
        import shap
        prep=model.named_steps['prepare']
        background=prep.transform(train.sample(min(30,len(train)),random_state=42))
        rows_encoded=prep.transform(test.iloc[:24])
        explainer=shap.Explainer(model.named_steps['model'].predict,background,
                                algorithm='permutation',feature_names=prep.get_feature_names_out(),seed=42)
        explanation=explainer(rows_encoded,max_evals=2*rows_encoded.shape[1]+1,silent=True)
        shap.plots.beeswarm(explanation,max_display=12,show=False)
        save(path,'shap_summary',plt.gcf())
        shap.plots.waterfall(explanation[0],max_display=12,show=False)
        save(path,'shap_waterfall',plt.gcf())
        notes.append('SHAP uses a 30-row training background and 24 held-out rows with encoded features.')
    except (ImportError, ValueError, TypeError, AttributeError, RuntimeError) as error:
        notes.append(f'SHAP plot unavailable ({type(error).__name__}); validation permutation importance is included.')
    return notes
