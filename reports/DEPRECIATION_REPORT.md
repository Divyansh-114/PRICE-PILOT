# Depreciation

The live scenario reruns the original Random Forest using increasing vehicle age and kilometres while keeping the other supplied specifications fixed. The baseline reproduces that model's estimate at the starting age and mileage. Year markers index scenario steps. The archive lacks dates and completed-sale identifiers, so calendar-year changes to the market cannot be inferred or backtested from this source.

A dedicated forecast would require an authorized dated ledger including actual sale date, INR outcome, stable vehicle or listing ID, current value and usable feature history. Keep vehicles disjoint where possible, use rolling origin backtests with a future holdout, and compare a static value or age-only baseline to a date-aware model. Report MAE, RMSE and MAPE by horizon, residuals and horizon-specific interval coverage. Forecast outputs remain pending until that evidence exists. The current scenario remains usable.
