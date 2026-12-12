# PRICE-PILOT 2.0 release verification

[Production application](https://price-pilot-2.vercel.app/app) · [Model Intelligence](https://price-pilot-2.vercel.app/app/models) · [GitHub](https://github.com/Divyansh-114/PRICE-PILOT) · [Technical PDF](reports/PRICE_PILOT_COMPLETE_ML_REPORT.pdf)

## Production decision

The active estimator remains the checksum-verified Random Forest `rf-974b04dbcc49`, trained on archived CarDekho records with advertised Indian used-car prices in INR. Tree SHAP explains active-model estimates. Independent completed-sale errors for the original pickle are unavailable. The research candidate is a separate model version and has no activation in the new frontend or production configuration. The deployed source is `a29cb8615521ca58debcb3c83c02c754ab157b19` and the Vercel deployment ID is `dpl_CsqwEekoGfPzqw5EgJDz9W55YgjV`. The previous verified rollback deployment ID is `dpl_3rigBLrWxJeCUb62Yvi4mVd92dKh`.

| Item | Status | Evidence |
| --- | --- | --- |
| Candidate archive and pipeline | Completed and verified | Exact Colab ZIP and model hashes, manifest, features and version; compatibility and EV rejection checked in an isolated venv. |
| New model release | Completed with documented limitations | Original forest kept as champion; candidate only covers advertised listings, lacks independent comparison and excludes EVs. |
| Uncertainty | Deferred intentionally | 90%/95% row coverage fell to 37.0%/53.2% above INR 15 lakh. No unreviewed bands appear on normal valuations or PDFs. |
| Additional interval evaluation | Blocked by an external dependency | Fresh authorized dated listings with independent vehicle groups are required. The Colab protocol has predefined thresholds. |
| Damage detection | Deferred intentionally | Public page and claims removed. The production status API marks the provider deferred. Future code and contract documented separately. |
| Dated market and resale forecasts | Blocked by an external dependency | Public data reviewed lack verified dated completed sales. The existing age-and-mileage scenario remains available. |
| Paid services | Not applicable | The release uses existing free hosting and the hosted free-tier assistant. |

## Research results

The Colab study evaluated ten candidates with grouped training folds and separate validation, calibration and test groups. Random Forest was selected on validation MAE. Three shortlisted candidates were measured on an internal holdout of 2,284 listings. The reported values apply to that archived study only.

| Candidate | Validation MAE (INR) | Test MAE (INR) | p95 one-row CPU (ms) | Artifact (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Random Forest | 104,789 | 105,559 | 30.02 | 4.44 |
| Extra Trees | 105,271 | 97,921 | 20.98 | 5.74 |
| Histogram boosting | 106,871 | 101,158 | 15.74 | 0.22 |

Validation-selected forest R² was 0.9096, RMSE INR 258,161 and median AE INR 54,140. The observed Colab process RSS was 376.3 MiB after model evaluation. The isolated compatibility check used Python 3.11 and Scikit-learn 1.9.0, with median one-row adapter latency about 12.8 ms on this machine. Neither measurement represents Vercel memory or cold-start latency. [Full metrics](reports/MODEL_METRICS.csv) · [Dataset audit and alternatives](reports/DATASET_ANALYSIS_REPORT.md) · [Interval analysis](reports/PREDICTION_INTERVAL_REPORT.md)

## Security and operations

The review covers request sizes, strict write origins, cookie settings, Argon2id, user-scoped account queries, RLS migrations, database connection handling, and assistant schema validation. A targeted history scan found no matches for the seven common credential patterns checked. npm and Python advisory audits reported zero known vulnerabilities in the scanned frontend and Python installation. Rate limits are per worker and hosted LLM failures remain possible. The Vercel staging build reported 146.64 MiB of uploaded deployment assets and an 87.52 MB Python function. These packaging figures are separate from function execution memory. In a clean isolated local process, the active model startup took 3.0 seconds, request median was 83 ms for prediction and 459 ms for an explanation after lazy initialization. Observed peak process memory was 481 MiB including SHAP. The platform memory high-water mark and a measured provider cold start are unavailable. The database URL and provider key are sensitive backend variables.

## Verification on 12 December 2026

| Check | Result |
| --- | --- |
| Backend | 15 passed in the clean CPython 3.12 restoration and the PostgreSQL CI job. |
| Frontend | Vite and TypeScript build passed. Three unit tests passed. |
| Local browser | Eight passed. Two skip locally and exercise the hosted assistant and depreciation during production tests. |
| Protected preview | Database health, original-model checksum, real ₹9,30,180 guest sample, Tree SHAP, PDF, zero-interest EMI, input error, historical charts and removal of the old route. The corrected preview fit widths of 320px, 768px and 1280px. |
| Public production browser | All ten scenarios passed across the initial run and targeted reruns. Eight passed initially. One duplicate-text selector was corrected and rerun. The hosted assistant market call initially timed out, then its targeted test passed with guidance, EMI and market output. |
| Live assistant tools | All nine passed across browser and supplemental API checks. Hosted Gemma returned actual tool results for valuation, Tree SHAP, fair deal, comparison, recommendations, age-and-mileage scenario, EMI, ownership cost and historical market data. One upstream 502 on ownership succeeded on retry. |
| Public isolation | A second account could neither read the first account's prediction or PDF nor save the first account's prediction. History, saved vehicles and comparisons persisted across login sessions; profile changes persisted after reload. Cookies were HTTP-only, Secure and SameSite Lax. |
| Independent HTTP smoke | Health, status and intelligence succeeded. Both model checksums matched. An unauthorized origin write returned 403. The technical PDF returned 200 and 2,797,827 bytes. |
| Cloud response timing | Three public sample prediction requests took 455–498 ms. Two explanation requests took 790–887 ms. These are network round trips and have no isolated cold-start claim. |
| Security and dependency checks | Targeted secret patterns matched zero paths in the inspected Git history. npm and pip advisory checks reported zero known vulnerabilities. The production session and record isolation behaviors passed. |
| Restoration | Separate source and private asset clones installed pinned tools, verified both forests and the original notebook checksums, passed tests and built without retraining. The encrypted production-data restore remains outstanding. |

[Passing candidate CI](https://github.com/Divyansh-114/PRICE-PILOT/actions/runs/48860534554) · [Passing publication CI](https://github.com/Divyansh-114/PRICE-PILOT/actions/runs/48863161617) · [Deployment runbook](docs/DEPLOYMENT.md)

## Portfolio and résumé

Completed and verified. The portfolio case study uses four genuine production captures, includes the live demo, architecture, Colab notebook and technical report, and attributes the held-out results to the research candidate. The deployed portfolio passed desktop and mobile navigation, seven project case routes, image loading and project-link checks. The résumé passed visual review, selectable-text and link validation, and a checksum match on its public one-page A4 download.

Portfolio commit `04b64ec66869cfc021506377cb15743903bc51bb` was promoted as `dpl_DmowdAWHiFvc9MNuwiJEhpBCkXpx`. The prior verified rollback is `dpl_5cYtV29npXd9Qvtp65HgfvVnuTG2`. Both projects use Vercel Hobby and the application uses the existing Supabase Free database. No paid service was activated. [Live case study](https://divyansh-saini-portfolio.vercel.app/projects/price-pilot) · [Download résumé](https://divyansh-saini-portfolio.vercel.app/resume/Divyansh_Saini_Resume.pdf)

## Remaining operator action

The owner needs to export the production Supabase data, encrypt it, and test restoring it into an isolated database. The project source, original model and research artifacts have already passed a fresh-clone recovery. Some synthetic QA accounts and histories remain in production. Review only the disposable test records during authorized database maintenance. Keep the local project until the production-data restore has passed. [Recovery steps](RESTORE_PROJECT.md) · [Supabase Free backup guidance](https://supabase.com/docs/guides/platform/backups)

## Handoff

[Learning guide](docs/AI_ML_LEARNING_GUIDE.md) · [Interview preparation](docs/INTERVIEW_PREPARATION.md) · [Hosted Colab notebooks](notebooks/) · [Future detector integration](FUTURE_DAMAGE_DETECTION_INTEGRATION.md) · [Restoration](RESTORE_PROJECT.md) · [Backup verification](BACKUP_VERIFICATION.md)
