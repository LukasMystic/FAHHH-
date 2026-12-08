# F1 experiments on the v1 dataset (7 Dec 2026)
Run before the v2 fix (8 Dec): in v1, `echo_ok` was the firmware's `valid` flag, so 8 rows with a real echo but a
missing IMU value counted as "no echo", and training skipped missing IMU values while the C code zero-filled them.
Kept for the record (they informed the choice of logistic regression and the label clean-up). Current numbers:
`../results/f1_v2_eval_result.txt`.
- `baseline_loso.py`: baseline and leaky random split (0.86, misleading).
- `processing_experiments.py`: label clean-up, holding-style removal, motion features, smoothing.
- `nested_advanced.py`: 10 model/feature options under nested evaluation (honest score 0.64).
They read the v1 CSV layout (`echo_ok` from `valid`, no `imu_ok`).
