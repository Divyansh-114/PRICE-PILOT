# Model comparison protocol

The comparison leaderboard is pending the hosted Colab run. Candidate selection uses lowest validation MAE among models within a 32 MiB artifact budget and a 75 ms p95 Colab single-row latency screen. Test results are released only after the shortlist and production candidate are written. Final promotion separately requires preview latency, memory, input support, behavior, and review of error by segment.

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
