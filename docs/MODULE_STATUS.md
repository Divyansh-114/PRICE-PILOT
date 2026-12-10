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
| Depreciation | Provider contract, selection, chart and table are implemented. The production model is pending. |
| Damage detection | Photo preparation, upload, validation and overlay are implemented. Real detection awaits the user's production model. |
| Calibrated prediction intervals | Service contract and report display are implemented. Independent calibration data and a validated interval provider are pending. |
| Buying assistant | Chat UI, account history, controlled service calls and provider interface are implemented. A backend provider endpoint, model and credentials are required. |
| Production rollout | Dockerfiles, Compose, migrations, GitHub Actions, Render and Vercel configuration are in the repository. The backend build includes the model and dataset. Hosted deployment requires the selected accounts and credentials. |

The API exposes model state and version at `/api/v1/models/status`. Forecast, damage and chat test fixtures are confined to tests. The market and recommendations are backed by the supplied data even when a future model is unavailable.
