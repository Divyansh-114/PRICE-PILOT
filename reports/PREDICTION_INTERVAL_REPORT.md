# Prediction interval methodology

For a fixed point predictor, compute absolute residuals on calibration rows and take the maximum within each repeated-specification group. For target coverage `c`, choose the residual at one-indexed rank `ceil((n + 1) * c)` among `n` group scores. This is the radius for the lower and upper bounds. Production clips bounds to the supported price domain. The 95% band must contain the 90% band, and the calibration digest must match the active model artifact.

The Colab experiment exports 90% and 95% target coverage, empirical test coverage by observation and complete group, mean and median interval widths, calibration and test counts, and coverage by fuel, transmission, model and price band. Those estimates describe the internal archived listing cohort. Exchangeability across groups supports marginal complete-group coverage. Thin segments and a shifted current market can have lower coverage. Transaction-price intervals require representative completed-sale evidence.

The API keeps the legacy `interval` field and adds `intervals` for the supported levels. Both levels appear in the React valuation report and in PDF output when an approved bundle is configured. Without a matching calibration file the report shows the real point estimate and the unavailable state.
