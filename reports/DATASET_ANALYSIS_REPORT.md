# Dataset analysis

## Selected price source

The archive is the checksum-matched CarDekho Used Car Dataset published by Manish Kumar. The database uses ODbL 1.0 and the contents use DbCL 1.0. It represents the Indian used-car listing market. Collection dates, listing geography below country level, sampling frame, active listing identifiers and confirmed transaction outcomes are unavailable in the archived file. Treat `selling_price` as an advertised-price proxy. [Publisher](https://www.kaggle.com/datasets/manishkr1754/cardekho-used-car-data) · [Attribution and digest](../original_ml/README.md) · [ODbL](https://opendatacommons.org/licenses/odbl/1-0/) · [DbCL](https://opendatacommons.org/licenses/dbcl/1-0/)

| Audit observation | Count or summary |
| --- | --- |
| Raw shape | 15,411 rows, 14 columns including the exported row index |
| Missing cells | 0 of 215,754 in the already-imputed snapshot. The amount originally imputed is unknown. |
| Exact duplicate records | 167 repeated business rows, ignoring the export index |
| Repeated features | 1,416 rows beyond the first matching input row, across 1,061 repeated input groups |
| Candidate cohort | 15,240 rows and 13,991 input groups after removing duplicate feature-and-target rows and four electric rows |
| Invalid seats | Two retained rows have zero seats and become missing before training-fold median imputation |
| Price distribution | Min INR 40,000, median INR 556,000, 95th percentile INR 2,050,000, max INR 39,500,000 |
| Price outliers | 1,386 beyond the 1.5 IQR fences. These observations remain in the experiment. |
| Age and distance | Median 6 years and 50,000 km. Maximum 29 years and 3,800,000 km. |
| Fuel distribution | Petrol 7,643, Diesel 7,419, CNG 301, LPG 44, Electric 4 |
| Transmission | Manual 12,225, Automatic 3,186 |
| Seller | Dealer 9,539, Individual 5,699, Trustmark Dealer 173 |

Observed extremes can be genuine luxury vehicles or data errors. Their influence is quantified by error and coverage bands rather than silently deleting them from evaluation. The four electric rows lack sufficient representation and use a different mileage convention. The experimental cohort excludes them. The active production estimator preserves its current input support.

## Complete snapshot dictionary

| Column | Definition | Candidate use |
| --- | --- | --- |
| `Unnamed: 0` | CSV export row number | Excluded to avoid order leakage |
| `car_name` | Listing name label | Excluded since it overlaps model and brand metadata |
| `brand` | Manufacturer label, 32 values | EDA only. Existing prediction requests lack a brand field. |
| `model` | Car model label, 120 values | Categorical input with infrequent-level grouping |
| `vehicle_age` | Years old in the original record | Numeric input |
| `km_driven` | Odometer kilometres | Numeric input with log transform |
| `seller_type` | Dealer, individual, or trustmark dealer | Categorical input |
| `fuel_type` | Original propulsion category | Categorical input. Candidate excludes electric. |
| `transmission_type` | Manual or automatic | Categorical input |
| `mileage` | Archive economy value, convention varies by fuel | Numeric input. A single unit across all fuels is inappropriate. |
| `engine` | Engine capacity as recorded, typically cubic centimetres | Numeric input |
| `max_power` | Maximum power as recorded, typically bhp | Numeric input |
| `seats` | Passenger seating capacity | Numeric input. Values below one become missing. |
| `selling_price` | Advertised price proxy in INR | Target |

## Alternative sources screened

| Source | Scope, size and features | License and selection decision |
| --- | --- | --- |
| [Nehal Birla CarDekho v3](https://www.kaggle.com/datasets/nehalbirla/vehicle-dataset-from-cardekho) | India, 8,128 rows and 13 fields in v3. Name, model year, distance, fuel, seller, transmission, owner, economy, engine, power, torque, seats and price. Capture period, missing rates and duplicates unverified here. | Kaggle database licensing is referenced by datasets from this collection. Rejected for the benchmark because it comes from the same marketplace and the available evidence does not establish disjoint vehicles or completed prices. |
| [Used Car Price Prediction Kaggle mirror](https://www.kaggle.com/datasets/nitishjolly/used-car-price-prediction) | Indian records. Published analysis describes 7,253 total records with price, model, location, manufacturing year, odometer, fuel, transmission, ownership, economy, capacity, power, seats, and new price. File-level missing rates, duplicates and collection period remain unverified. | No deployment-ready provenance or data rights established here. Seller type and actual transaction date were unavailable for validation. Excluded from training and independent scoring. |
| [Spinny analytical case study](https://assets.nextleap.app/submissions/SPINNY-ce0d42c1-6a64-4aa8-b1b8-035f7149b6fb.pdf#page=2) | Case study describes 24 fields, including price, odometer, condition and posting date. Underlying record count, missingness, duplicates and collection period were unverified. Posting date alone cannot establish the sale date. | Dataset redistribution terms and records were unverified. Excluded from training and temporal testing. |
| [Humans in the Loop damage data](https://humansintheloop.org/resources/datasets/car-parts-and-car-damages-dataset/) | 1,812 images with polygon labels, of which 814 are damage images. Labels include dents, cracks, scratches, flaking, broken and missing parts, paint chips and corrosion. Per-class distribution, duplicate counts, vehicle identities, geography and capture dates await archive inspection. | Publisher declares CC0 1.0 and provides access through its request form. Selected as a candidate input. Add authorized intact photos and verify IDs and original-image rights. |
| [CarDD](https://cardd-ustc.github.io/) | 4,000 images, over 9,000 labeled damage instances, six classes. Per-file audit, capture dates and vehicle metadata were unavailable. | [Publisher license](https://cardd-ustc.github.io/docs/CarDD_license.pdf) limits reuse and access. Excluded from the production training workflow until proper permission exists. |

The price and image sources are separate tasks with distinct targets. No datasets were combined. The notebooks write the cleaned-cohort counts and post-split class or feature distributions from the files they actually use.
