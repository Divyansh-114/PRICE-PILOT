# Mathematical foundations

## Regression and model selection

Ordinary least squares minimizes the sum of squared errors. Ridge adds an L2 coefficient penalty. Lasso adds an L1 penalty. Elastic Net blends both. Standardization matters here because a coefficient's penalty would otherwise depend on the unit of its feature.

A regression tree greedily partitions data to reduce within-node variance. A forest averages its trees, reducing variance when individual tree errors are imperfectly correlated. Random Forest bootstraps examples and varies candidate features. Extra Trees additionally randomizes thresholds and can vary whether it bootstraps rows. Histogram boosting fits successive trees to negative loss gradients using binned features. See the candidate definitions and grids in `notebooks/lab/price_experiment.py`.

MAE is mean absolute deviation in INR. MSE averages squared deviations in INR², and RMSE is its square root. R² is one minus residual squared error divided by the total squared deviation around the held-out mean. MAPE divides each absolute error by its actual price. SMAPE divides by the mean magnitude of actual and predicted values. Median absolute error shows a typical residual without giving the tail the same influence as RMSE.

## Local explanations

For a feature j, its Shapley value averages the marginal prediction changes across subsets S that do not contain j. The weight of a subset of size s among p features is s!(p-s-1)!/p!. Tree SHAP uses path statistics to obtain an efficient attribution for tree models. The baseline plus the signed contributions must reproduce the active prediction within tolerance. Correlated features can share credit and prediction attribution does not establish causality.

## Coverage and heteroscedasticity

Split conformal uses absolute residual scores from an independent calibration sample. For n exchangeable groups and target coverage c, the finite-sample rank is ceil((n+1)c). Calibrating the maximum residual inside each vehicle group targets complete-group coverage. The ordinary width is two times the radius except where a nonnegative lower bound clips the band.

When residual dispersion increases with estimated price, a constant radius can over-cover the low end while failing on premium listings. Divide the residual by a fixed scale based only on inference-time information and multiply the radius by that scale at serving. An alternative is to fit lower and upper conditional quantiles with asymmetric pinball loss and calibrate violations of that range. Quantile regression is a future option. The current adaptive notebook preregisters widths, coverage tolerances, confidence bounds and separate periods.

Exercise. Calculate the 90% rank for 19 calibration groups. Recalculate after adding one group with a very large error. Explain what changes under distribution shift. [Conformal prediction tutorial](https://arxiv.org/abs/2107.07511) · [Tree SHAP](https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html)
