# Machine-learning lifecycle

## Objective

AstraArena demonstrates two operationally different ML problems over the same versioned feature contract:

- **Churn risk:** supervised probability estimation for retention prioritization.
- **Behavioral anomaly:** unsupervised detection of unusual gameplay patterns for review.

The repository uses deterministic synthetic data. Its scores prove that the pipeline, registry, and serving path work; they do not establish business lift or fraud-detection accuracy.

## Feature contract

`gameplay-v1` contains:

1. sessions in 30 days;
2. average session minutes;
3. win rate;
4. actions per minute;
5. p95 latency;
6. purchase rate;
7. days since active;
8. headshot ratio;
9. economy volatility.

The ordered feature names are persisted with every model version. Training rejects missing, non-finite, or incorrectly shaped matrices.

## Training

### Churn model

The churn pipeline applies `StandardScaler` and class-balanced `LogisticRegression`. A stratified, fixed-seed train/test split makes evaluation reproducible. The model records ROC AUC, accuracy, precision, recall, and Brier score.

Logistic regression is deliberate: it provides a strong interpretable baseline, produces calibrated-style probabilities, trains quickly, and supports signed per-feature contributions. More complex models should only replace it after an offline comparison and operational review.

### Anomaly model

The anomaly pipeline applies `StandardScaler` and `IsolationForest`. A fixed random seed and a one-thread estimator make its reference output reproducible. The alert threshold is the 92nd percentile of training anomaly scores, aligned with the configured expected alert rate.

An anomaly is a review signal, not proof of abuse. Human review and additional evidence are required before enforcement.

## Registry and integrity

Each successful run records:

- model type and generated version;
- algorithm name and training row count;
- ordered feature schema;
- evaluation metrics;
- artifact location and SHA-256 checksum;
- lifecycle status and training timestamp.

Previous active versions are retained as history when a new model becomes active. Predictions keep a foreign key to their producing model version.

## Explanation

For churn, the standardized feature values are multiplied by the classifier coefficients. The largest absolute contributions are returned with their direction. This is a local linear explanation and should be described as contribution evidence—not causality.

## Production promotion policy

A real deployment should separate training from activation:

1. validate the input snapshot and feature schema;
2. train a candidate with reproducible configuration;
3. compare it with the current champion on untouched data;
4. run bias, calibration, latency, and robustness checks;
5. require an authorized approval;
6. deploy in shadow mode, then canary traffic;
7. monitor and automatically roll back on agreed thresholds.

## Monitoring

Recommended production signals include:

- missing-feature and schema-error rate;
- population and prediction drift by region/platform;
- score distribution and alert volume;
- calibration and delayed-label performance;
- inference latency and artifact-load failures;
- downstream action rate and measurable retention lift;
- fairness checks across reviewed, lawful segments.

Retraining should respond to evidence, not an arbitrary schedule alone. A candidate must never auto-promote solely because its training job completed.
