# Model comparison protocol

The hosted Colab CPU run completed using 8,356 training, 2,314 validation, 2,286 calibration and 2,284 final test rows. Selection used lowest validation MAE among models under 32 MiB and 75 ms p95 Colab single-row latency. The shortlist was locked before inspecting final test results. Final promotion requires independent validation and preview resource and input-compatibility checks.

| Model | Validation MAE (INR) | Test MAE (INR) | Test R-squared | Colab p95 latency |
| --- | --- | --- | --- | --- |
| Random Forest | 104,789 | 105,559 | 0.910 | 30.0 ms |
| Extra Trees | 105,271 | 97,921 | 0.935 | 21.0 ms |
| Histogram boosting | 106,871 | 101,158 | 0.921 | 15.7 ms |

The validation protocol picked the new Random Forest with 80 trees, depth 22, a minimum of three examples per leaf and feature fraction 0.8. Extra Trees led on the final test, demonstrating sensitivity to the holdout. Changing the choice using this observed test would invalidate its role as final evidence. The MLP's validation R-squared was -0.617 despite 0.932 in training, so its squared-error performance is poor on unseen listings. [Exact metrics CSV](MODEL_METRICS.csv) · [Parameters and segment metrics](MODEL_METRICS.json)

| Candidate | Algorithm and rationale | Bounded search |
| --- | --- | --- |
| Linear regression | Lowest-complexity additive baseline | Ordinary least squares |
| Ridge | Shrinks coefficients across correlated features | Alpha 1, 20, 100 |
| Lasso | Sparse coefficient baseline | Alpha 500, 2,500, 10,000 |
| Elastic Net | Blends L1 and L2 regularization | Alpha .01, .1, 1 with L1 ratio .65 |
| Decision tree | Nonlinear single-tree baseline | Depth 8, 15, unlimited with minimum 8 samples per leaf |
| Random Forest | Bagged trees with random feature subsets | 80 trees, depths 14 and 22, 3 or 8 minimum leaf samples |
| Extra Trees | Adds random split thresholds to a tree ensemble | 80 trees, depths 14 and 22, feature fractions .7 and 1 |
| Histogram boosting | Sequentially reduces residual error with efficient binned splits | 15 or 31 leaves, learning rate .06 or .12, 160 iterations |
| Multilayer perceptron | Tabular neural baseline with log price target | Two hidden-layer configurations, 140 epochs cap, batch 256 |
| Voting | Weighted mean of Ridge, Random Forest and histogram boosting | Two fixed weight configurations |

The first lab uses sklearn throughout to minimize new Vercel dependencies. XGBoost, LightGBM, CatBoost and stacked ensembles are possible later comparisons. The histogram booster and voting models cover the central nonlinearity and variance hypotheses with a smaller release footprint. Stacking would require a separate grouped out-of-fold scheme for meta-learner inputs.

The lab exports training and validation R-squared, MAE, MSE, RMSE, median absolute error, MAPE and SMAPE, grouped cross-validation mean and standard deviation, refit time, warm latency, process RSS and artifact size. The shortlist and a freshly trained group-safe forest are scored on the final test rows. The original forest requires the independent completed-sale experiment because the archive is entangled with its original training process. [Price experiment](https://colab.research.google.com/github/Divyansh-114/PRICE-PILOT/blob/main/notebooks/price_model_experiment.ipynb)
