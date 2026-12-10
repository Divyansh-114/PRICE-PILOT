# Original model preservation

## Repository audit

The initial local checkout contained one README at commit `e4cc184`. Its contents are backed up in the local `legacy-backup/` directory. The supplied training CSV ships byte-for-byte in `original_ml/`. The published gzip archive decompresses to the exact original model pickle. The owner’s local backup also includes the raw pickle and training notebook. Their SHA-256 digests are in `original_ml/SHA256SUMS`.

The notebook metadata records CPython 3.11.15. The pickle identifies scikit-learn 1.9.0 and a 100-tree RandomForestRegressor. The dedicated Windows environment uses those versions. The app verifies the original forest and CSV SHA-256 values before loading the pickle, and checks the feature count after loading. See [scikit-learn model persistence](https://scikit-learn.org/stable/model_persistence.html).

## Preprocessing

The original notebook drops `car_name`, `brand` and target `selling_price`. It fits `LabelEncoder` to `model` across the supplied CSV. A column transformer first one-hot encodes seller type, fuel type and transmission with `drop='first'`, then scales all numeric columns in the training frame's order. The order is `Unnamed: 0`, encoded `model`, `vehicle_age`, `km_driven`, `mileage`, `engine`, `max_power`, `seats`. The notebook uses internal `Unnamed: 0 = 0` for manual inference. PRICE-PILOT applies the same fixed value for every entered car. A different index would change its inputs.

The input adapter checks allowed categories, legitimate seat counts and range bounds from the dataset. It reconstructs the missing fitted preprocessors from the CSV. The archived notebook and weights were never written by the application. User-supplied features stop at the eleven columns the notebook uses, including the fixed internal column.

The notebook's last example references the generic `model` variable, which at that point refers to KNN. Its last printed Baleno value therefore belongs to a different estimand path. The verification reference loads the provided forest directly and reproduces the notebook's preprocessing. The notebook also reports Random Forest test metrics for separately trained, unseeded fits. The app does not attribute those metrics to the preserved pickle.

## Individual explanations and intervals

Tree SHAP runs on the exact transformed feature vector. One-hot contributions are summed back to their public feature, and the legacy index contribution stays visible. The app requires SHAP baseline plus all contributions to match the forest to within five paise or a relative tolerance of one part per million. Explanations that do not meet this check are marked unavailable.

The notebook fitted preprocessing across the supplied CSV and its final forest comes from a non-seeded model fit. The pickle has no independent calibration record. Reusing the training collection as calibration would not establish independent coverage. The interval provider returns unavailable until a separately validated artifact is configured.

## Regression procedure

The test in `backend/tests/test_original_model.py` independently reconstructs the notebook preprocessing, compares transformed values at absolute tolerance `1e-12`, compares forest output at `1e-6` INR, and checks the source files against the backup manifest. The tight price tolerance permits floating-point summation order differences from multithreaded forest inference.

| Vehicle case | Direct forest | Through application adapter |
| --- | ---: | ---: |
| Creta, four years | ₹9,30,180 | ₹9,30,180 |
| Baleno, eight years | ₹3,58,510 | ₹3,58,510 |
| Thar, three years | ₹8,60,510 | ₹8,60,510 |
