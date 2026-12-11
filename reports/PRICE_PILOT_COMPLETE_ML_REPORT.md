# PRICE-PILOT 2.0

## Machine learning and deployment report

The production estimator is the archived Random Forest `rf-974b04dbcc49`. It estimates advertised used-car prices in INR. The completed Colab CPU study evaluated ten regressors and calculated 90% and 95% intervals for the research candidate. Model Intelligence displays research results separately from metrics associated with active providers.

### Evidence available today

| Area | Evidence |
| --- | --- |
| Dataset audit | 15,411 observations, 32 brands, 120 model labels. 15,240 rows remain after deduplication and excluding four electric listings from the candidate cohort. |
| Price model | The original checksum-verified Random Forest and its serving pipeline are available as the production model. |
| Candidate model comparison | Random Forest won on validation MAE, INR 104,789. Held-out MAE was INR 105,559 and R-squared was 0.910 on 2,284 listings. |
| Intervals | Candidate overall observed coverage was 90.98% and 95.10%. Coverage above INR 15 lakh was 37.0% and 53.2%. The bands remain research evidence. |
| Damage | COCO preparation, grouped training, metrics and ONNX export are ready. Production detection awaits evaluated weights. |
| Depreciation | Age-and-mileage scenario remains available. Temporal forecasting awaits dated completed sales. |

Release verification passed 15 backend tests, 3 frontend unit tests, and all 10 production browser tests. The live health and dashboard endpoints confirmed database availability and the original price-model checksum. [Production dashboard](https://price-pilot-2.vercel.app/app/models)

The new forest lacks independent completed-sale validation and excludes electric vehicles. The intervals under-cover expensive listings. These are material release blockers. The original forest remains the production estimator.

### Scientific safeguards

The candidate price workflow separates training, validation, calibration and final test groups. Every search fold fits its own imputers, encoders and scaler. Archived test evidence has gaps. The notebook fitted preprocessing before the random split, 420 of its test rows shared all ten app inputs with training rows, and the serialized forest came from a separate fit. The current data lack verified transaction dates and vehicle IDs. External completed sales are necessary to compare the old and new artifacts fairly and measure transaction-price error.

The detector workflow groups images by a pseudonymous vehicle ID, rejects conflicting duplicate bytes, selects checkpoints and confidence thresholds on validation data, and evaluates shortlisted architectures on a held-out split. A CPU ONNX round trip checks the serving tensor and detection coordinates.

### Interview notes

- Explain why repeated specifications are grouped even when transaction IDs are missing. Grouping reduces observable overlap and cannot establish distinct physical vehicles.
- Describe the difference between the training-fold score, model-selection validation MAE, the final held-out score, and external validation on completed sales.
- Explain that split conformal uses a calibration residual order statistic. Equal target coverage in two markets requires evidence about their distributions.
- Explain the detector’s one-to-one IoU matching and why an intact-car false alarm rate matters alongside mAP.
- Describe how a digest ties evaluation to an exact artifact, and how Vercel promotion and the archived forest provide rollback options.

### Companion documents

- [Dataset audit and complete data dictionary](DATASET_ANALYSIS_REPORT.md)
- [Model comparison protocol](MODEL_COMPARISON_REPORT.md)
- [Price prediction](PRICE_PREDICTION_REPORT.md) and [prediction intervals](PREDICTION_INTERVAL_REPORT.md)
- [Damage detection](DAMAGE_DETECTION_REPORT.md) and [depreciation](DEPRECIATION_REPORT.md)
- [Colab run instructions, integration and deployment](MODEL_DEPLOYMENT_REPORT.md)
- [Metrics status JSON](MODEL_METRICS.json) and [CSV schema](MODEL_METRICS.csv)
