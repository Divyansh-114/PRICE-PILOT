# PRICE-PILOT AI and ML learning guide

Start with the released prediction path and reproduce a single request. Then read the Colab experiment as a separate investigation. The production Random Forest is the preserved archive. The validation-selected Colab Random Forest is a different trained artifact and has its own data partition and results.

| Topic | Implemented example | Independent exercise |
| --- | --- | --- |
| Regression trees and ensembles | Comparison in `notebooks/lab/price_experiment.py`; archived inference in `backend/app/pricing.py` | On public toy data, tune tree depth with grouped cross-validation. Explain why increasing the number of trees need not fix bias. |
| Validation and leakage | `notebooks/lab/dataset.py` and the grouped split in `price_experiment.py` | Add repeat observations for several input groups. Measure how naive and grouped splits differ. Keep both imputers inside a pipeline. |
| Explainable AI | Tree SHAP in `backend/app/pricing.py`; result verification in `backend/app/providers.py` | Hand-compute a two-feature Shapley game. Reconstruct the output from the baseline and signed contributions. |
| Split conformal | `notebooks/lab/price_experiment.py` and `notebooks/lab/adaptive_intervals.py` | Simulate asymmetric residuals, then compare group coverage and width before proposing a release. |
| Deployment and provenance | `api/index.py`, `vercel.json`, `MODEL_ARTIFACT_MANIFEST.json` | Modify an artifact copy in a sandbox and check that the verifier detects the change. |
| LLM tools | `backend/app/gemma.py` and `backend/app/providers.py` | Build a stub that invokes one JSON-schema tool. Try malformed arguments and an unknown tool name. |

Read [Mathematical foundations](MATHEMATICAL_FOUNDATIONS.md), [model architectures](MODEL_ARCHITECTURE_EXPLAINED.md), [code walkthrough](ML_CODE_WALKTHROUGH.md), [MLOps](MLOPS_GUIDE.md), [interview prep](INTERVIEW_PREPARATION.md), and the [concepts checklist](AI_ML_CONCEPTS_CHECKLIST.md). The [technical report](../reports/PRICE_PILOT_COMPLETE_ML_REPORT.md) links the actual figures and metrics.

Keep quantile regression, dedicated temporal forecasting and object detection in the future-learning list. The price study included a tabular MLP as a challenger. It did not select the MLP for serving. [Scikit-learn model selection](https://scikit-learn.org/stable/model_selection.html) · [SHAP documentation](https://shap.readthedocs.io/) · [Gemini function calling](https://ai.google.dev/gemini-api/docs/function-calling)
