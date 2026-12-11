# Technical interview preparation

| Question | Answer and follow-up |
| --- | --- |
| Why use group-aware splits? | Similar input rows can describe the same observation or vehicle configuration. Keeping a group in a single split reduces leakage. Ask how test independence could be demonstrated with stable IDs and dates. |
| Why choose the Random Forest when Extra Trees scored better on the final test? | The selection rule used validation MAE and serving constraints. Repeated ranking by final test results would repurpose the holdout for tuning. Run a fresh comparison when independent data become available. |
| What does R² 0.910 mean? | Roughly 91% of the source target's variance relative to a mean baseline was explained on this holdout. Review MAE and error tails before deciding whether the estimate is fit for use. The metric belongs to the Colab candidate. |
| Can a 90% band cover only 37% of luxury listings? | Yes. Marginal coverage aggregates all records. The price tail can have larger, differently distributed errors and a small share of the calibration population. Review coverage by actual and predicted price tier. |
| Can SHAP measure causal price effects? | It allocates contributions to this model output given the chosen reference assumptions. A causal effect needs evidence about what would happen if the feature changed in the real world. |
| How is the assistant kept grounded? | The host declares a fixed allowlist of typed tools, validates arguments and renders structured service output. Timeouts and quota responses preserve access to standalone calculators and valuation. |
| How would you ship a challenger? | Pin model and data checksums, benchmark CPU and memory, evaluate held-out subgroups, stage the artifact and compare its behavior. Keep the prior deployment for rollback and monitor post-release drift. |

Practical exercises. Explain a guest workflow in two minutes without conflating live and research metrics. Design a group-aware temporal split for repeatedly advertised cars. Calculate the width and finite-sample radius of an interval by hand. Draw the Vercel and Supabase request path and name where secrets are stored. [Learning guide](AI_ML_LEARNING_GUIDE.md)
