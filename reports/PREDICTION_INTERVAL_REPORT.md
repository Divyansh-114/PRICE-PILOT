# Prediction interval methodology

For a fixed point predictor, compute absolute residuals on calibration rows and take the maximum within each repeated-specification group. For target coverage `c`, choose the residual at one-indexed rank `ceil((n + 1) * c)` among `n` group scores. This is the radius for the lower and upper bounds. Production clips bounds to the supported price domain. The 95% band must contain the 90% band, and the calibration digest must match the active model artifact.

The Colab experiment exports 90% and 95% target coverage, empirical test coverage by observation and complete group, mean and median interval widths, calibration and test counts, and coverage by fuel, transmission, model and price band. Those estimates describe the internal archived listing cohort. Exchangeability across groups supports marginal complete-group coverage. Thin segments and a shifted current market can have lower coverage. Transaction-price intervals require representative completed-sale evidence.

The hosted run calibrated on 2,099 groups covering 2,286 rows. The final test had 2,284 listings across 2,099 groups. The 90% band achieved 90.98% observed row coverage and 90.42% complete-group coverage. Its mean width was INR 410,091 and median width INR 412,296. The 95% band achieved 95.10% row coverage and 94.76% complete-group coverage. Its mean width was INR 675,578 and median width INR 691,993.

The 173 listings above INR 15 lakh achieved only 37.0% and 53.2% row coverage at the two nominal targets. This is insufficient for live interval publication across price segments. Any price-adaptive calibration should be specified before evaluating on fresh grouped data with enough expensive vehicles. [Exact results by segment](MODEL_METRICS.json)

The API keeps the legacy `interval` field and adds `intervals` for the supported levels. Both levels appear in the React valuation report and in PDF output when an approved bundle is configured. Without a matching calibration file the report shows the real point estimate and the unavailable state.
