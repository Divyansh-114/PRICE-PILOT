# Deployment and Colab handoff

## Run in free Google Colab

1. Open the [price experiment](https://colab.research.google.com/github/Divyansh-114/PRICE-PILOT/blob/main/notebooks/price_model_experiment.ipynb), connect a hosted CPU runtime and run all cells. The notebook clones the licensed snapshot and exports a ZIP with diagnostics, metrics and candidate artifacts. Optional Drive storage preserves completed model checkpoints.
2. If authorized completed-sale records become available, use the [independent calibration and comparison notebook](https://colab.research.google.com/github/Divyansh-114/PRICE-PILOT/blob/main/notebooks/price_interval_calibration.ipynb). Keep source records private. Send the aggregate outputs and reviewed model artifacts for integration.

The price experiment ran in a signed-in browser session on a hosted Colab CPU. The aggregate export was checksum-verified before publication. The full `price-pilot-listings-export.zip` in Colab contains the trained pipeline, calibration files and original experiment figures. Its SHA-256 is `4c8388c38e309ff8c026d03c19196a050b93716d5798d58df9313b52eba78685`. The owner’s private backup is pinned in MODEL_ARTIFACT_MANIFEST.json. The official Colab CLI currently supports Linux and macOS. [Colab CLI support](https://github.com/googlecolab/google-colab-cli) · [Google Colab MCP](https://github.com/googlecolab/colab-mcp) · [Colab free runtime FAQ](https://research.google.com/colaboratory/faq.html)

## Review and preview

- Archive reviewed model bytes privately. Keep the generated checksums, data provenance, train configuration, library versions, evaluation and any license notices with the bundle. Raw sales, damage photos and weights are ignored by Git by default.
- Stage a price candidate with `PILOT_PRICE_ADAPTER=backend.app.price_bundle:create` and an independently reviewed `PILOT_PRICE_MODEL_SHA256`. Supply `ml_models/price/model.joblib`, and `manifest.json`. Calibration remains a separate research artifact. The adapter checks the digest and serving schema before loading the trusted bundle. It requires sklearn 1.9.0 and a maximum 32 MiB model. Keep the original forest assets in the deploy bundle.
- Place approved dashboard reports in `ml_models/evaluation/price.json`, `interval.json` or `forecast.json`. The API verifies the active version and digest and accepts only schema-bound aggregate values. A report match validates association, so provenance and statistical review still happen before copying the report.
- Verify model compatibility, failures for unsupported inputs, end-to-end browser behavior, database persistence and cold and warm latency. The current experimental listing cohort excludes electric vehicles; a full model promotion requires an explicit fallback or validated EV support. Benchmark on Vercel itself. [Vercel limits](https://vercel.com/docs/functions/limitations)
- Roll back by promoting the prior verified Vercel deployment or clearing the price adapter and redeploying the original code path. The current production forest is available as the fallback.

The **Model intelligence** page and `/api/v1/models/intelligence` endpoint include the archived-listing study and separately matched production evidence. The research forest and its intervals are held back because transaction validation and EV compatibility remain open and the intervals under-cover expensive listings. The production scope excludes photo processing.
