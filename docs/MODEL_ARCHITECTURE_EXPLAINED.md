# Model architecture explained

## The live estimator

The source archive holds the original Random Forest and its CarDekho features. The FastAPI adapter verifies its SHA-256 before opening it. It reconstructs the notebook's label encoding, one-hot encoding and standardization, with the preserved fixed internal row-index feature. These are compatibility steps tied to the exact archive. A new model must define a preprocessing pipeline and artifact identity together.

Workflow. Validate a `Vehicle` schema, map its ten fields to the expected input order, apply the original transformations, call the forest, verify positive INR output and return its version. Tree SHAP works on the transformed features and maps contributions back to the visible vehicle fields. Advantages are CPU inference and tabular nonlinearities. Limitations include weak extrapolation, an undated snapshot, a sparse EV cohort and unavailable independent metrics for this artifact.

## The offline comparison

The validation-selected forest preprocesses numeric data with median imputation and scaling, log-transforms distance, and one-hot encodes categories with a minimum frequency. It has 80 trees, maximum depth 22, minimum leaf size 3 and max_features 0.8. This pipeline is serialized as a unit. Early alternatives include regularized linear models, one tree, Extra Trees, histogram boosting, a voting regressor, and a tabular MLP with a log-target transform. Linear models offer simple coefficients. Tree ensembles trade storage or inference for nonlinear interactions. An MLP can fit complicated interactions, but needs careful scaling, regularization and validation.

The three-fold grouped search runs on training records. A separate validation split measures selection and p95, artifact size and process RSS. The test set compares the shortlisted frozen candidates. The attractive Extra Trees test MAE is retrospective and does not change the selection rule.

Exercise. In a toy project, create two pipelines with identical group splits and varied feature subsampling. Compare artifact size and explain which observed gain is robust. [Scikit-learn ensembles](https://scikit-learn.org/stable/modules/ensemble.html) · [Scikit-learn ColumnTransformer](https://scikit-learn.org/stable/modules/generated/sklearn.compose.ColumnTransformer.html)
