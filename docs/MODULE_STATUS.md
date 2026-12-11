# Module availability

| Module | Local behavior |
| --- | --- |
| Landing, workspace, account, history and saved vehicles | Available. Private actions require a local account. |
| Original price prediction and Tree SHAP | Available from preserved artifacts. Invalid categories and out-of-range values return field feedback. |
| Valuation reports | Downloadable PDF with the estimate, vehicle specifications and verified explanation when available. |
| Fair deal | Available via configurable heuristic thresholds. Negotiation suggestions are based on the estimated value. |
| Comparison | Up to four manual, catalogue or account vehicles. Supports a fuel-cost comparison and saving. |
| Recommendations | Rules filter and rank historical CarDekho examples. Results are historical observations. |
| Market insights | Historical prices, age, distance, fuel, transmission, seller and model distributions. Listing dates and source update date are unavailable. |
| EMI and ownership | Available with zero-interest EMI, amortization, two-vehicle ownership comparison and configurable assumptions. |
| Depreciation | The built-in age-and-mileage scenario uses the original price model when configured. A time-dependent forecast requires dated sales data. |
| Damage detection | Photo upload, overlay, and a CPU ONNX adapter are implemented. Detection requires an approved, validated bundle. |
| Calibrated prediction intervals | A split-conformal adapter and a Colab calibration notebook are ready. Production intervals need independent calibration and evaluation sales. |
| Buying assistant | The signed-in assistant supports free hosted Gemma when configured. The app validates tool calls and shows the results separately. |
| Production rollout | Dockerfiles, Compose, migrations, GitHub Actions, Render and Vercel configuration are in the repository. The backend build includes the model and dataset. Hosted deployment requires the selected accounts and credentials. |

The API exposes model state and version at `/api/v1/models/status`. Forecast, damage and chat test fixtures are confined to tests. The market and recommendations are backed by the supplied data even when a future model is unavailable.

Car damage detection is deferred. Its adapters and upload contract are retained for future work. [Integration guide](../FUTURE_DAMAGE_DETECTION_INTEGRATION.md)
