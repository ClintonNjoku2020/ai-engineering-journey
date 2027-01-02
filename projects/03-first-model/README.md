# First Model — Penguin Body Mass Regression

## Project Overview

This project implements a supervised machine learning
and model evaluation workflow for predicting penguin
body mass using the Palmer Penguins dataset.

Session 10 established the regression modelling workflow,
including leakage prevention, baseline comparison,
overfitting investigation and feature contribution analysis.

Session 11 extended the project with cross-validation,
residual diagnostics, feature ablation, Ridge regularisation,
configuration freezing and controlled held-out evaluation.

Both sessions build on the reusable data pipeline and
feature engineering capabilities implemented in Sessions 7–9.

### Current Evaluation Status

The Session 11 final held-out evaluation was completed
on 31 December 2026.

The selected Ridge regression model with alpha 1.0
achieved the following results:

| Metric | Result |
|---|---:|
| Training observations | 266 |
| Held-out observations | 67 |
| Mean cross-validation R² | 0.8467 |
| Mean cross-validation MAE | 237.68 g |
| Held-out R² | 0.8905 |
| Held-out MAE | 234.53 g |
| Held-out RMSE | 290.48 g |

The model was selected using training-pool cross-validation
before final held-out evaluation.

These results provide evidence of performance on the
reserved partition, not independent external validation.

### Documentation Scope

The sections before Session 11 preserve the original
Session 10 implementation, results, predictor eligibility
decisions and experimental limitations.

Session 11 introduces an extended predictor specification
and a separate evaluation methodology. Its results and
final model selection are documented in the subsequent
Session 11 section.

## Project Objectives

- Train and evaluate a linear regression model.
- Implement a reproducible train-test partition.
- Compare predictive performance against a naive baseline.
- Interpret regression coefficients.
- Demonstrate the consequences of overfitting.
- Evaluate incremental feature contribution.
- Validate modelling behaviour through automated tests.
- Document assumptions, limitations and future improvements.

## Dataset

The project uses the engineered Palmer Penguins dataset
produced during Session 9.

Dataset provenance:

[Session 9 Feature Engineering Pipeline](../02-pipeline/README.md)

[Engineered Dataset](../02-pipeline/output/penguins_engineered.csv)

| Property | Value |
|---|---:|
| Observations | 342 |
| Columns | 15 |
| Duplicate observations | 0 |
| Missing target values | 0 |
| Minimum body mass | 2,700 g |
| Maximum body mass | 6,300 g |
| Mean body mass | 4,201.75 g |

The dataset contains nine missing observations in both the
original sex column and its derived binary representation,
is_male.

These variables were excluded from the original Session 10
modelling experiments. Session 11 separately evaluates sex
and species under an extended predictor specification.

## Problem Definition

The supervised learning problem is regression.

The objective is to estimate penguin body mass in grams
from physical characteristics available before the actual
body mass is supplied to the model.

Target variable:

    body_mass_g

The target was selected because it represents a continuous
numerical quantity that can be predicted using linear
regression.

The initial predictor variables are:

- flipper_length_mm
- bill_length_mm
- bill_depth_mm

## Data Leakage Audit

The prediction target has changed from species classification
in Session 9 to body mass regression in Session 10.

Consequently, the eligibility of all predictors must be
reconsidered.

| Feature | Modelling decision |
|---|---|
| flipper_length_mm | Include |
| bill_length_mm | Include |
| bill_depth_mm | Include |
| bill_ratio | Include in extended model |
| body_mass_g | Target only |
| mass_kg | Exclude: directly derived from target |
| mass_per_flipper | Exclude: derived from target |
| mass_band | Exclude: derived from target |
| species | Exclude: not part of the intended input specification |
| sex | Exclude: independent availability unverified |
| is_male | Exclude: inherits sex availability limitations |
| island | Represent through eligible one-hot indicators |
| island_Biscoe | Conditionally include |
| island_Dream | Conditionally include |
| island_Torgersen | Reference category |

The mass-derived features would expose information about
the value the model is intended to predict.

Their inclusion would produce misleading performance
estimates through target leakage.

Island information is included in the extended model under
the explicit assumption that the observation location is
known before body mass prediction.

Torgersen is retained as the reference category, avoiding
redundant one-hot columns when fitting a regression model
with an intercept.

## Task A — Linear Regression

### Experimental Configuration

| Parameter | Value |
|---|---|
| Algorithm | LinearRegression |
| Test size | 0.2 |
| Random state | 42 |
| Training observations | 273 |
| Testing observations | 69 |
| Number of predictors | 3 |

All training and test observations are mutually exclusive.

The model is fitted exclusively on training data before
generating predictions for the test dataset.

### Evaluation Metrics

Mean Absolute Error (MAE) measures the average absolute
difference between the actual and predicted body mass.

MAE is reported in grams, making prediction errors directly
interpretable.

R-squared (R²) measures model performance relative to a
constant predictor using the mean of the evaluated target
values as its mathematical reference.

Higher R² and lower MAE generally indicate better
performance on the same evaluation dataset.

### Model Results

| Metric | Result |
|---|---:|
| Training R² | 0.7532 |
| Testing R² | 0.7878 |
| Testing MAE | 310.55 g |

The model accounts for approximately 78.78% of the
variation in body mass in the test dataset.

Its predictions differ from the actual body masses by
an average absolute error of approximately 311 grams.

### Regression Coefficients

| Predictor | Coefficient |
|---|---:|
| flipper_length_mm | 48.6737 |
| bill_length_mm | 4.0088 |
| bill_depth_mm | 10.9246 |
| Intercept | -5946.0374 |

The estimated regression equation is:

    Predicted mass =
        -5946.0374
        + 48.6737 × flipper_length_mm
        + 4.0088 × bill_length_mm
        + 10.9246 × bill_depth_mm

Holding bill length and bill depth constant, an additional
millimetre of flipper length is associated with an estimated
increase of approximately 48.67 grams in predicted body mass.

This coefficient represents a conditional statistical
association and should not be interpreted as a causal effect.

The intercept does not have a meaningful biological
interpretation because zero-valued physical measurements
fall outside the realistic measurement range.

## Task B — Baseline Evaluation

The baseline predicts the average body mass calculated
exclusively from the training dataset.

Training mean:

    4218.41 grams

Both the baseline and linear regression model are evaluated
using the same 69 test observations.

| Model | Test MAE (g) | Test R² |
|---|---:|---:|
| Training mean baseline | 693.15 | -0.0102 |
| Three-feature linear regression | 310.55 | 0.7878 |

### Performance Improvement

| Metric | Improvement |
|---|---:|
| Absolute MAE reduction | 382.60 g |
| Relative MAE reduction | 55.20% |
| R² improvement | 0.7980 |

The linear regression model outperformed the baseline on
both evaluation metrics.

This demonstrates that the selected physical measurements
contain useful predictive information about penguin body
mass on the evaluated dataset.

## Task C — Overfitting Experiment

A controlled polynomial regression experiment was conducted
using ten observations taken from the original training
partition.

The two models use:

- Flipper length as the sole predictor.
- Identical training observations.
- Identical held-out test observations.
- Polynomial degrees 1 and 9.
- MinMaxScaler fitted exclusively on the small training sample.

Scaling, polynomial expansion and linear regression are
combined within a scikit-learn pipeline.

### Experimental Results

| Degree | Train R² | Test R² | R² Gap | Test MAE (g) |
|---:|---:|---:|---:|---:|
| 1 | 0.9649 | 0.7795 | 0.1854 | 311.68 |
| 9 | 0.9986 | -7.0436 | 8.0422 | 1022.80 |

The ten training observations contain nine unique flipper
length measurements.

The small training sample covers flipper lengths between
185 and 230 millimetres, while the test dataset covers
178 to 230 millimetres.

### Interpretation

The ninth-degree polynomial achieved an almost perfect
training fit, but its predictive performance deteriorated
substantially on unseen observations.

With only ten training examples, the model had sufficient
flexibility to capture sample-specific fluctuations rather
than a dependable relationship between flipper length and
body mass.

Its testing errors were also potentially affected by
extrapolation beyond the lower boundary of the small
training sample.

The degree 1 model generalised considerably better.

This experiment demonstrates that excellent training
performance does not establish reliable generalisation.

Model complexity must be appropriate for the available
training information.

## Task D — Feature Contribution

Three feature configurations were evaluated using
identical training and testing partitions.

### Model Configurations

#### Model 1 — One Feature

- flipper_length_mm

#### Model 2 — Three Features

- flipper_length_mm
- bill_length_mm
- bill_depth_mm

#### Model 3 — All Eligible Features

- flipper_length_mm
- bill_length_mm
- bill_depth_mm
- bill_ratio
- island_Biscoe
- island_Dream

All independently admissible numerical feature information
under the stated modelling assumptions is represented.

Target-derived features and predictors with unverified
availability remain excluded.

### Feature Comparison Results

| Model | Features | Train R² | Test R² | Test MAE (g) |
|---|---:|---:|---:|---:|
| One feature | 1 | 0.7520 | 0.7820 | 315.86 |
| Three features | 3 | 0.7532 | 0.7878 | 310.55 |
| All eligible features | 6 | 0.7843 | 0.8345 | 274.29 |

### Incremental Contribution

| Transition | Test R² Gain | MAE Reduction (g) |
|---|---:|---:|
| One to three features | 0.0057 | 5.31 |
| Three to six features | 0.0467 | 36.26 |
| One to six features | 0.0525 | 41.57 |

Small differences between displayed R² values and their
reported changes arise from rounding.

### Did More Features Help?

Yes. Both additional feature groups improved predictive
performance on the evaluated test dataset.

The largest incremental improvement occurred when bill
ratio and island indicators were added to the three-feature
model.

The six-feature configuration achieved the lowest observed
test MAE of 274.29 grams and the highest observed test
R² of 0.8345.

### Where Did the Gain Stop?

No performance plateau was established within the three
evaluated feature configurations.

The experiment does not isolate the individual contribution
of bill ratio or each island indicator because these
features were introduced together.

Further controlled feature ablation would be required to
estimate their separate contributions.

### Relationship to Session 9 Feature Engineering

Session 9 identified potential redundancy in mass_kg and
information loss through the discretisation of continuous
body mass into mass_band.

The predictive usefulness of mass_band was identified as
an engineering hypothesis requiring experimental evaluation.

However, the current regression problem predicts body mass,
whereas the original Session 9 problem considered species
classification.

Mass_band is therefore ineligible for the current regression
experiment because it is derived directly from the target.

The Session 10 results cannot independently confirm a
least-useful-feature ranking from the earlier classification
problem.

The strong standalone performance of flipper length is
consistent with its importance in previous experiments,
although the targets and models differ.

## Overall Model Performance

| Model | Test MAE (g) | Test R² |
|---|---:|---:|
| Training mean baseline | 693.15 | -0.0102 |
| One-feature regression | 315.86 | 0.7820 |
| Three-feature regression | 310.55 | 0.7878 |
| Six-feature regression | 274.29 | 0.8345 |

The six-feature configuration achieved the strongest observed
performance, reducing test MAE by approximately 60.43%
relative to the training-mean baseline.

These results represent controlled comparisons on one
reproducible test partition.

They do not establish independently validated performance
for a model subsequently selected using those comparisons.

## Model Limitations

### Limited Dataset Size and Representativeness

The dataset contains only 342 complete observations for
the selected predictors and target.

A single test partition cannot establish reliable
generalisation across different populations, environments
or measurement conditions.

### Model Assumptions

Linear regression models the target through a linear
combination of the selected predictors.

It may fail to capture more complex biological relationships,
interactions or non-linear variation.

### Geographical Shortcut Learning

The extended model uses observation island information.

Although this information may legitimately be available at
prediction time, it may also capture geographical or species
distribution patterns that do not generalise to new locations.

The model should not be assumed to perform equally well on
penguins from unseen geographical settings.

### Feature Redundancy

Bill ratio is derived from bill length and bill depth.

Although it may provide an additional useful representation,
these related predictors may introduce correlation and
complicate coefficient interpretation.

### Unverified Feature Availability

Recorded sex information has not been independently verified
as available under the intended prediction conditions.

It has therefore been excluded rather than imputed or
introduced without sufficient justification.

### Extrapolation Risk

Predictions outside the observed measurement ranges may be
unreliable.

The polynomial overfitting experiment demonstrates how
flexible models can produce severe errors when applied
outside their limited training range.

### Model Selection and Evaluation

The assignment compares several specified model
configurations using the same test dataset.

Consequently, the best observed configuration requires
further independent evaluation before being selected for
production use.

Cross-validation within training data and a fresh,
untouched evaluation dataset would provide stronger
evidence of generalisation.

### No Production Deployment

The project demonstrates a reproducible modelling workflow.

It does not yet provide a deployed prediction API, a
persisted model artefact, prediction uncertainty estimates
or production monitoring.

## Session 10 Automated Testing

The project includes 18 automated tests covering:

- Dataset integrity.
- Training and test partition sizes.
- Partition separation and alignment.
- Split reproducibility.
- Target leakage rejection.
- Missing predictor and column validation.
- Non-finite predictor validation.
- Training mean baseline construction.
- Regression prediction integrity.
- Reference regression metrics.
- Feature group validation.
- Island encoding validation.
- Feature comparison reproducibility.
- Polynomial overfitting behaviour.

Initial validation results:

    Ran 18 tests
    OK

All 18 tests passed in the verified development environment.

The reference metric tests are intended to detect regressions
in the fixed dataset, preprocessing and modelling workflow.

They do not represent universal guarantees of model
performance on future datasets.

## Project Structure

```text
03-first-model/
├── README.md
├── requirements.txt
├── .gitignore
├── train_model.py
├── baseline_evaluation.py
├── overfitting_experiment.py
├── feature_comparison.py
├── split_instability.py
├── evaluation_utils.py
├── prepare_evaluation_data.py
├── cross_validation.py
├── residual_diagnostics.py
├── feature_ablation.py
├── bill_measurement_diagnostics.py
├── regularization_experiment.py
├── freeze_model_configuration.py
├── final_evaluation.py
├── verify_final_evaluation.py
├── test_model.py
├── test_final_evaluation.py
├── test_evaluation_components.py
└── output/
```

The engineered dataset is reused directly from
the preceding pipeline project.

The output directory contains the experimental results,
diagnostic visualisations, partition manifest, frozen
configuration and final evaluation evidence.

The local `.evaluation_data/` directory is generated
during evaluation data preparation and excluded from Git.

## Development Environment

| Component | Version |
|---|---|
| Python | 3.14.4 |
| NumPy | 2.5.3 |
| Pandas | 3.0.6 |
| Scikit-learn | 1.9.1 |
| Matplotlib | 3.11.2 |

Development environment: WSL Ubuntu, VS Code and a Python
virtual environment.

Direct project dependencies are pinned in requirements.txt.

## Reproducing the Session 10 Experiments

Run the following commands from the repository root.

### Activate the Virtual Environment

```bash
source venv/bin/activate
```

### Install Project Dependencies

```bash
python -m pip install -r projects/03-first-model/requirements.txt
```

### Execute the Experiments

```bash
python projects/03-first-model/train_model.py

python projects/03-first-model/baseline_evaluation.py

python projects/03-first-model/overfitting_experiment.py

python projects/03-first-model/feature_comparison.py
```

### Run the Automated Tests

```bash
python -m unittest discover \
-s projects/03-first-model \
-p "test_model.py" \
-v
```

### Verify Dependency Integrity

```bash
python -m pip check
```

## Session 10 Follow-Up — Historical Roadmap

The following improvements were identified at the end
of Session 10. Session 11 addresses several of these
objectives through the experiments documented below.

- Perform cross-validation on the training dataset.
- Investigate residual distributions.
- Assess individual feature contributions through ablation.
- Compare linear and regularised regression models.
- Evaluate performance without geographical predictors.
- Investigate generalisation to different geographical groups.
- Obtain independent evidence of predictor availability.
- Evaluate the final selected model on fresh, unseen data.

## Key Learning Outcomes

This project demonstrates that training a machine learning
model is only one part of developing a reliable predictive
system.

Baseline comparison, leakage prevention, reproducibility,
model complexity control, feature evaluation and honest
documentation are equally important.

The experiments provide evidence that additional eligible
features can improve predictive performance, while excessive
model complexity can substantially reduce generalisation.

## Author

**Clinton Njoku**

AI Engineering Training and Internship Programme

- Portfolio: https://www.clintonnjoku.com
- GitHub: https://github.com/ClintonNjoku2020

---

## Session 11 — Model Evaluation and Generalisation

Session 11 extends the Session 10 supervised learning project by
investigating model generalisation, evaluation stability, residual
behaviour, feature contribution and regularisation.

### Reproducing the Completed Session 11 Project

The following commands assume that the repository has
been cloned, the Python virtual environment is activated,
and the terminal is at the repository root.

The verified Python version is 3.14.4.

Install the pinned project dependencies:

```bash
python -m pip install -r projects/03-first-model/requirements.txt
python -m pip check
```

Regenerate the local evaluation partitions from the
committed engineered dataset:

```bash
python projects/03-first-model/prepare_evaluation_data.py
```

The preparation procedure recreates the local partitions
and verifies their integrity against the existing manifest.

Expected partition sizes:

- Training: 266 observations.
- Held-out test: 67 observations.

Partition preparation is not final model evaluation.

Verify the existing archived final evaluation:

```bash
python projects/03-first-model/verify_final_evaluation.py
```

The verifier checks the preserved evaluation artifacts
without fitting the final model, generating new predictions
or reopening the held-out test CSV.

Execute the Session 11 synthetic-data regression tests:

```bash
python projects/03-first-model/test_final_evaluation.py
python projects/03-first-model/test_evaluation_components.py
```

Expected results:

- 16 final evaluation tests passed.
- 32 evaluation component tests passed.
- 48 Session 11 automated tests passed in total.

The committed evaluation receipt records the completed
final evaluation.

Do not repeat final evaluation, modify the frozen model
configuration or remove the receipt for routine verification
of the archived results.

### Task A — Train-Test Split Instability

#### Objective

Investigate the sensitivity of the original Session 10 linear
regression model to different random train-test partitions.

#### Methodology

- Dataset: Session 9 engineered Palmer Penguins dataset (342 rows).
- Target: `body_mass_g`.
- Predictors: `flipper_length_mm`, `bill_length_mm` and `bill_depth_mm`.
- Algorithm: Linear Regression.
- Test proportion: 20%.
- Training observations: 273 per experiment.
- Testing observations: 69 per experiment.
- Random states: 0, 1, 42, 7 and 2024.
- Existing Session 10 data validation and leakage safeguards were reused.
- A fresh model was fitted exclusively on training data for each split.
- Only the random state changed between experiments.

#### Experimental Results

| Random State | Train R² | Test R² | Test MAE (g) |
|---:|---:|---:|---:|
| 0 | 0.7694 | 0.7211 | 309.73 |
| 1 | 0.7575 | 0.7627 | 350.50 |
| 42 | 0.7532 | 0.7878 | 310.55 |
| 7 | 0.7548 | 0.7772 | 345.40 |
| 2024 | 0.7617 | 0.7581 | 301.43 |

#### Summary Statistics

| Statistic | Test R² |
|---|---:|
| Minimum | 0.7211 |
| Maximum | 0.7878 |
| Spread | 0.0667 |
| Mean | 0.7614 |
| Median | 0.7627 |
| Population standard deviation | 0.0227 |

#### Interpretation

The original Session 10 random state of 42 reproduced a test R²
of 0.7878 and a test MAE of 310.55 grams.

Random state 42 produced the highest test R² among the five
experiments, exceeding the mean by 0.0264 and the median by
0.0251. Therefore, the original Session 10 result was relatively
favourable rather than typical in terms of R².

However, random state 2024 achieved the lowest MAE of
301.43 grams, demonstrating that different evaluation metrics
can produce different rankings.

The observed R² spread of 0.0667 demonstrates that a single
train-test split can produce an unstable estimate of model
performance, even when the dataset, predictors, algorithm and
test proportion remain unchanged.

#### Evaluation Limitations

The experiment uses five retrospective partitions of the same
historical dataset. The results are descriptive and do not
establish performance across all possible random states or on
an independent external dataset.

These results must not be used to select a favourable final
test partition. Subsequent feature selection and regularisation
decisions will use cross-validation within the training data.

#### Reproducibility

From the repository root, with the Python virtual environment
activated:

```bash
python projects/03-first-model/split_instability.py
```

The experiment exports its results to:

`output/split_instability.csv`

#### Engineering Outcome

Task A establishes empirical evidence of split instability and
justifies the transition from single-split evaluation to five-fold
cross-validation in Task B.

### Task B — Five-Fold Cross-Validation

#### Objective

Establish a more robust estimate of model predictive performance
using five-fold cross-validation while maintaining strict separation
between model development and final held-out evaluation.

#### Dataset Preparation

The original engineered dataset contains 342 observations.

Nine observations with missing sex values were excluded using
complete-case analysis, leaving a consistent cohort of 333
observations for Tasks B–E.

| Partition | Observations |
|---|---:|
| Original dataset | 342 |
| Excluded observations | 9 |
| Eligible observations | 333 |
| Training pool | 266 |
| Reserved test set | 67 |

Complete-case analysis ensures consistent observations across
feature ablation experiments. However, it may introduce selection
bias if the missing values are not random.

The held-out partition was established using random state 11,
which was not evaluated in the retrospective Task A experiments.

#### Dataset Provenance and Partition Integrity

The evaluation partition manifest records the source dataset,
source checksum, eligible row count, excluded row count, partition
configuration and SHA-256 checksums of both generated partitions.

Artifact:

`output/evaluation_partition_manifest.json`

The generated partitions are stored locally in `.evaluation_data/`
and excluded from Git because they can be regenerated deterministically.

Repeated preparation verifies existing artifacts rather than
overwriting a frozen evaluation partition.

Stable source row identifiers are retained for traceability and
verification of training-test separation.

#### Evaluation Configuration

- Algorithm: Linear Regression.
- Cross-validation method: five-fold KFold.
- Cross-validation random state: 42.
- Shuffle: enabled.
- Numerical predictors: flipper length, bill length and bill depth.
- Categorical predictors: species and sex.
- Raw predictor count: 5.
- Encoded predictor count: 8.
- Target: `body_mass_g`.
- Evaluation metrics: R² and Mean Absolute Error.

Categorical preprocessing uses ColumnTransformer, OneHotEncoder
and Pipeline. The encoder and model are fitted independently
within each training fold to prevent preprocessing leakage.

Full one-hot encoding is retained for consistency with the
assignment. Individual categorical coefficients are not uniquely
identified when all dummy columns and an intercept are included.

#### Cross-Validation Results

| Fold | Training Rows | Validation Rows | Encoded Features | R² | MAE (g) |
|---:|---:|---:|---:|---:|---:|
| 1 | 212 | 54 | 8 | 0.9150 | 183.07 |
| 2 | 213 | 53 | 8 | 0.8325 | 249.05 |
| 3 | 213 | 53 | 8 | 0.8684 | 241.31 |
| 4 | 213 | 53 | 8 | 0.7690 | 268.06 |
| 5 | 213 | 53 | 8 | 0.8469 | 247.00 |

#### Summary Statistics

| Metric | Mean | Population Standard Deviation |
|---|---:|---:|
| Validation R² | 0.8464 | 0.0477 |
| Validation MAE (g) | 237.70 | 28.76 |

The mean scores are unweighted averages of the five validation
folds rather than metrics calculated from pooled predictions.

#### Interpretation

The model achieved a mean cross-validated R² of 0.8464 and
a mean MAE of 237.70 grams.

Validation R² ranged from 0.7690 to 0.9150, producing a
spread of approximately 0.1460.

Fold 1 achieved the strongest performance, whereas Fold 4
produced the lowest R² and highest MAE.

The observed variation demonstrates that model performance
remains sensitive to the composition of the validation folds.
The standard deviations describe variation across these folds
and should not be interpreted as formal confidence intervals.

The results are encouraging compared with the original Session 10
single-split R² of 0.7878 and MAE of 310.55 grams. However, these
are not directly controlled comparisons because the feature set,
eligible observations and evaluation methodology have changed.

Task D will investigate feature contributions using identical
training data and cross-validation folds.

#### Reproducibility

From the repository root, with the Python virtual environment
activated:

```bash
python projects/03-first-model/prepare_evaluation_data.py
python projects/03-first-model/cross_validation.py
```

Cross-validation results are exported to:

`output/cross_validation_scores.csv`

#### Held-Out Test Discipline

All cross-validation experiments used only the frozen 266-row
training partition.

The reserved 67-row test partition has not been accessed for
model evaluation during Task B.

Final held-out evaluation will be performed only after feature
selection and regularisation experiments have been completed.

Because the historical dataset has been explored in earlier
sessions, this holdout does not constitute a completely new
independent external dataset.

#### Engineering Outcome

Task B establishes a reproducible cross-validation workflow,
fold-safe preprocessing and a frozen holdout evaluation
architecture for subsequent model development.

At the conclusion of Task B, final held-out evaluation
had not yet been performed. The completed evaluation
is documented later in this README.

### Task C — Residual Diagnostics

#### Objective

Investigate individual prediction errors, residual distributions
and group-level predictive performance beyond aggregate
regression metrics.

#### Evaluation Methodology

Residual diagnostics were initially developed using out-of-fold
predictions from the frozen 266-observation training partition.

The original five-fold cross-validation configuration and
Session 11 base predictor set were retained.

Each observation received exactly one prediction from a model
that was not trained on that observation.

Residuals were calculated as actual body mass minus predicted
body mass.

Positive residuals indicate underprediction, while negative
residuals indicate overprediction.

The reserved 67-observation test partition was not used
during this stage.

#### Residual Summary

| Metric | Result |
|---|---:|
| Observations | 266 |
| Mean residual (g) | -1.80 |
| Residual population standard deviation (g) | 299.66 |
| Minimum residual (g) | -924.28 |
| Maximum residual (g) | 937.28 |
| Out-of-fold MAE (g) | 237.49 |
| Out-of-fold RMSE (g) | 299.67 |

The mean residual is close to zero, suggesting limited overall
directional prediction bias.

However, the residual standard deviation of 299.66 grams
indicates considerable variation in individual prediction errors.

The pooled out-of-fold MAE differs slightly from the unweighted
mean fold MAE reported in Task B because the validation folds
have unequal observation counts.

#### Residual Diagnostic Charts

##### Residuals vs Predicted Body Mass

![Residuals vs predicted body mass](output/oof_residuals_vs_predicted.png)

Residuals are distributed on both sides of the zero-reference
line, with no obvious overall curved pattern.

The wider residual spread observed within some predicted mass
ranges suggests possible heteroscedasticity, although visual
inspection alone does not establish unequal error variance.

##### Residual Histogram

![Residual histogram](output/oof_residual_histogram.png)

The distribution is broadly centred around zero and approximately
bell-shaped.

Both positive and negative tails are present, demonstrating that
some individual observations experience substantial errors.

##### Actual vs Predicted Body Mass

![Actual vs predicted body mass](output/oof_actual_vs_predicted.png)

Most observations lie near the perfect-prediction diagonal,
indicating strong overall predictive agreement.

Several observations deviate substantially from the diagonal,
particularly those associated with the largest absolute errors.

#### Three Worst Predictions

| Source Row | Validation Fold | Species | Sex | Actual (g) | Predicted (g) | Residual (g) |
|---:|---:|---|---|---:|---:|---:|
| 236 | 5 | Gentoo | Male | 6300 | 5362.72 | 937.28 |
| 167 | 2 | Chinstrap | Male | 3300 | 4224.28 | -924.28 |
| 38 | 4 | Adelie | Male | 4650 | 3832.12 | 817.88 |

All three observations are male penguins, although they belong
to different species and validation folds.

Two observations were underpredicted and one was overpredicted.

This finding warrants further investigation but is insufficient
on its own to establish a systematic causal relationship.

#### Group-Level Residual Analysis

##### Species

| Species | Observations | Mean Residual (g) | MAE (g) |
|---|---:|---:|---:|
| Adelie | 123 | 2.40 | 240.36 |
| Chinstrap | 53 | -5.15 | 267.27 |
| Gentoo | 90 | -5.57 | 216.04 |

Gentoo observations achieved the lowest MAE, while Chinstrap
observations experienced the highest MAE.

The mean signed residuals are relatively small across all
three species.

##### Sex

| Sex | Observations | Mean Residual (g) | MAE (g) |
|---|---:|---:|---:|
| Female | 136 | -1.20 | 209.13 |
| Male | 130 | -2.43 | 267.17 |

Male observations experienced an MAE approximately 58.04 grams,
or 27.8%, higher than female observations.

Despite this difference, the mean signed residuals for both
groups remain close to zero.

This demonstrates that limited average directional bias does
not necessarily imply equal predictive accuracy across groups.

#### Overall Interpretation

The model captures the broad relationship between physical
measurements, categorical predictors and body mass.

However, large individual prediction errors, potential unequal
residual variance and differences in group-level MAE remain
important limitations.

These findings are descriptive and should not be interpreted
as statistically established causal or fairness conclusions.

#### Generated Artifacts

- `output/oof_predictions.csv`
- `output/oof_residual_summary.csv`
- `output/oof_worst_predictions.csv`
- `output/oof_group_residuals.csv`
- `output/oof_residuals_vs_predicted.png`
- `output/oof_residual_histogram.png`
- `output/oof_actual_vs_predicted.png`

#### Reproducibility

From the repository root, with the Python virtual environment
activated:

```bash
python projects/03-first-model/residual_diagnostics.py
```

The diagnostic functions are reusable and will be applied to
the final model's held-out predictions after feature ablation
and regularisation experiments have been completed.

#### Engineering Outcome

Task C establishes a reproducible residual diagnostic workflow
that supports prediction-level traceability, outlier analysis,
group-level evaluation and visual assessment of model limitations.

At the conclusion of Task C, held-out residual diagnostics
had not yet been performed. The final diagnostics are
documented in the completed evaluation section.

### Task D — Feature Ablation and Redundancy Analysis

#### Objective

Investigate the incremental predictive contribution of feature
groups using identical training observations, cross-validation
folds and regression algorithms.

#### Evaluation Configuration

- Algorithm: Linear Regression.
- Training observations: 266.
- Cross-validation: five-fold KFold.
- CV random state: 42.
- Target: `body_mass_g`.
- Preprocessing: fold-safe one-hot categorical encoding.
- Reserved test observations: 67, excluded from experimentation.

Five cumulative feature configurations were evaluated.

#### Feature Ablation Results

| Model | Features Added | Encoded Columns | Mean R² | R² SD | Mean MAE (g) | MAE SD (g) |
|---|---|---:|---:|---:|---:|---:|
| M1 | Flipper length | 1 | 0.7422 | 0.0823 | 308.54 | 20.21 |
| M2 | Bill measurements | 3 | 0.7352 | 0.0748 | 311.39 | 15.35 |
| M3 | Species | 6 | 0.8161 | 0.0612 | 258.38 | 35.04 |
| M4 | Sex | 8 | 0.8464 | 0.0477 | 237.70 | 28.76 |
| M5 | Island | 11 | 0.8445 | 0.0506 | 238.03 | 30.49 |

Each model retains the predictors from the preceding model.

Model M4 reproduced the full fold-level results from Task B,
confirming consistency between the evaluation implementations.

#### Incremental Feature Contribution

| Added Feature Group | Change in R² | Change in MAE (g) |
|---|---:|---:|
| Bill measurements | -0.0070 | +2.84 |
| Species | +0.0809 | -53.01 |
| Sex | +0.0303 | -20.68 |
| Island | -0.0019 | +0.33 |

Species provided the strongest incremental predictive
contribution, improving mean R² by 0.0809 and reducing
mean MAE by 53.01 grams.

Sex provided an additional improvement, reducing mean MAE
by 20.68 grams.

Adding bill measurements to flipper length alone reduced
mean validation performance slightly.

Adding island after species and sex also produced marginally
worse mean validation performance.

These effects are conditional on the feature groups already
included in each model.

#### Island-Species Redundancy

The following cross-tabulation was calculated exclusively
from the frozen training partition.

| Island | Adelie | Chinstrap | Gentoo |
|---|---:|---:|---:|
| Biscoe | 33 | 0 | 90 |
| Dream | 47 | 53 | 0 |
| Torgersen | 43 | 0 | 0 |
| Total | 123 | 53 | 90 |

All Gentoo observations originated from Biscoe, while all
Chinstrap observations originated from Dream.

Torgersen contained only Adelie observations. However,
Adelie observations were distributed across all three islands.

This demonstrates a strong association between species and
island, although island is not completely redundant.

Adding island increased the encoded feature count from
eight to eleven without improving mean validation performance.

The improvement was not established, and the small observed
deterioration should not be interpreted as statistically
significant.

#### Supplementary Bill Measurement Investigation

A supplementary controlled experiment investigated whether
bill measurements remained useful after including species
and sex.

| Metric | M4 With Bill | Reduced M4 Without Bill |
|---|---:|---:|
| Raw predictors | 5 | 3 |
| Encoded columns | 8 | 6 |
| Mean R² | 0.8464 | 0.8408 |
| R² standard deviation | 0.0477 | 0.0519 |
| Mean MAE (g) | 237.70 | 244.07 |
| MAE standard deviation (g) | 28.76 | 22.42 |

Removing bill measurements reduced mean R² by 0.0056 and
increased mean MAE by approximately 6.38 grams, calculated
from the unrounded fold-level results.

The reduced model performed better in three validation
folds, but retaining bill measurements generated larger
improvements in Folds 1 and 4.

Consequently, the full model achieved better mean
validation performance.

#### Numerical Feature Redundancy

Training-only Pearson correlation analysis produced the
following results.

| Feature Pair | Correlation |
|---|---:|
| Flipper length and body mass | 0.8709 |
| Bill length and body mass | 0.5892 |
| Bill depth and body mass | -0.4586 |
| Flipper length and bill length | 0.6490 |
| Flipper length and bill depth | -0.5744 |
| Bill length and bill depth | -0.2291 |

Flipper length exhibited the strongest correlation with
body mass among the physical measurements.

The relationships between flipper length and bill
measurements indicate overlapping statistical information.

However, correlation does not establish predictive
redundancy, and the supplementary experiment supports
retaining bill measurements in Model M4.

#### Comparison with Session 9 Hypotheses

Session 9 documented potential geographical shortcut
learning arising from island information and hypothesised
that sexual dimorphism could explain physical size variation
within species.

The observed results support these earlier engineering
considerations.

Island contributed little additional predictive information
once species was included, while sex improved mean validation
performance.

Session 9 did not explicitly identify one eligible predictor
as the least useful feature.

Furthermore, its leakage audit considered species
classification rather than the current body mass regression
problem.

Consequently, target-derived features such as `mass_kg`,
`mass_per_flipper` and `mass_band` were excluded rather than
evaluated as legitimate body mass predictors.

#### Feature Selection Decision

Model M4 was selected as the preferred feature configuration
for the regularisation experiments.

Selected predictors:

- `flipper_length_mm`
- `bill_length_mm`
- `bill_depth_mm`
- `species`
- `sex`

Island was excluded because it increased feature complexity
without improving mean cross-validation performance.

Bill measurements were retained because their removal from
M4 reduced mean R² and increased mean MAE.

This selection is based exclusively on observed training-pool
cross-validation results.

The differences between some model configurations are small
and do not establish statistically significant superiority.

The extended predictor specification assumes that species
and sex are independently known before body mass prediction.

Their availability under real deployment conditions has not
been independently established and must be verified before
production use.

#### Generated Artifacts

- `output/feature_ablation.csv`
- `output/feature_ablation_fold_scores.csv`
- `output/island_species_crosstab.csv`
- `output/bill_measurement_comparison.csv`
- `output/bill_measurement_correlations.csv`

#### Reproducibility

From the repository root, with the Python virtual
environment activated:

```bash
python projects/03-first-model/feature_ablation.py
python projects/03-first-model/bill_measurement_diagnostics.py
```

The reserved test partition was not accessed during
feature ablation or supplementary feature investigations.

#### Engineering Outcome

Task D demonstrates evidence-based feature selection,
conditional feature contribution analysis and investigation
of potentially redundant predictors.

The selected feature configuration will be used for
Ridge regularisation experiments in Task E.

### Task E — Ridge Regularisation

#### Objective

Investigate whether L2 regularisation improves regression
generalisation and predictive stability relative to
Ordinary Least Squares (OLS).

#### Experimental Configuration

- Training observations: 266.
- Reserved test observations: 67.
- Cross-validation: five-fold KFold.
- CV random state: 42.
- Target: `body_mass_g`.
- Selected raw predictors: 5.
- Encoded predictor columns: 8.
- Ridge alpha values: 0.1, 1.0, 10.0 and 100.0.

The M4 feature configuration selected in Task D was
retained throughout the regularisation experiments.

Categorical encoding and standardisation were fitted
exclusively within each cross-validation training fold.

Six model configurations were evaluated, generating
30 fold-level evaluation records.

#### Regularisation Results

| Model | Algorithm | Alpha | Scaled | Mean R² | R² SD | Mean MAE (g) | MAE SD (g) |
|---|---|---:|---|---:|---:|---:|---:|
| OLS | Linear Regression | N/A | No | 0.8464 | 0.0477 | 237.70 | 28.76 |
| OLS-S | Linear Regression | N/A | Yes | 0.8464 | 0.0477 | 237.70 | 28.76 |
| R1 | Ridge | 0.1 | Yes | 0.8464 | 0.0477 | 237.70 | 28.69 |
| R2 | Ridge | 1.0 | Yes | 0.8467 | 0.0474 | 237.68 | 28.15 |
| R3 | Ridge | 10.0 | Yes | 0.8468 | 0.0461 | 238.28 | 24.97 |
| R4 | Ridge | 100.0 | Yes | 0.8256 | 0.0398 | 256.35 | 14.14 |

The original OLS configuration reproduced the Task B
fold-level reference results.

All configurations used identical cross-validation
partitions and the same predictor configuration.

#### Effect of Feature Scaling

The scaled OLS configuration served as an experimental
control to distinguish the effect of standardisation
from the effect of Ridge regularisation.

Both OLS configurations produced equivalent mean and
fold-level metrics to the reported numerical precision.

Standardisation alone did not improve validation
performance in this experiment.

#### Changes Relative to Original OLS

| Model | Change in Mean R² | Change in Mean MAE (g) |
|---|---:|---:|
| OLS-S | 0.0000 | 0.00 |
| R1 | +0.0000 | -0.00 |
| R2 | +0.0003 | -0.02 |
| R3 | +0.0005 | +0.58 |
| R4 | -0.0208 | +18.65 |

Positive changes in R² and negative changes in MAE
indicate improvements.

Ridge with alpha 1.0 achieved the lowest mean validation
MAE of approximately 237.68 grams.

Ridge with alpha 10.0 achieved the highest mean
validation R² but produced a slightly higher MAE.

The exact mean MAE improvement for alpha 1.0 relative
to OLS was approximately 0.02066 grams, representing
a relative improvement of approximately 0.0087%.

This difference is practically negligible and does not
establish statistically significant superiority.

#### Fold-Level Performance

Ridge with alpha 1.0 improved MAE in validation
Folds 2 and 5 but produced slightly higher MAE
in Folds 1, 3 and 4.

Consequently, the improvement in overall mean MAE
was not consistent across all validation folds.

Ridge with alpha 100.0 produced higher MAE than
ordinary linear regression in every validation fold.

This result is consistent with excessive regularisation.

However, training performance was not separately
evaluated in this experiment, so underfitting was
not conclusively established.

#### Regularisation and Predictive Stability

Increasing alpha reduced the standard deviation of
validation MAE across the evaluated configurations.

However, lower variability did not necessarily
correspond to better predictive accuracy.

Alpha 100.0 produced the lowest MAE standard deviation
of 14.14 grams but the highest mean MAE of 256.35 grams.

Model selection must therefore consider both expected
prediction error and variability.

#### Feature Count and Regularisation Requirements

The training pool contains 266 observations and eight
encoded predictor columns.

Each cross-validation training fold contains
212 or 213 observations, corresponding to approximately
26.5 training observations per encoded predictor.

The relatively modest dimensionality limits the need
for aggressive regularisation, although sample count
alone cannot establish the absence of overfitting.

Moderate correlations between physical measurements
and linear dependencies introduced by full one-hot
encoding provide reasonable motivations for evaluating
Ridge regularisation.

Ridge applies an L2 penalty to regression coefficients,
which can improve coefficient stability and control
model complexity.

Coefficient shrinkage was not measured separately
in this experiment.

The observed cross-validation results indicate that
strong regularisation is not beneficial for the
selected feature configuration.

#### Model Selection Decision

Mean cross-validation MAE was established as the
primary model selection criterion before evaluating
the regularisation results.

Mean R² served as a secondary criterion, with simpler
models preferred when performance was numerically
equivalent.

Ridge Regression with alpha 1.0 was selected as the
candidate for final held-out evaluation.

Selected configuration:

- Model identifier: R2.
- Algorithm: Ridge Regression.
- Alpha: 1.0.
- Numerical predictors:
  - `flipper_length_mm`
  - `bill_length_mm`
  - `bill_depth_mm`
- Categorical predictors:
  - `species`
  - `sex`
- Categorical preprocessing: OneHotEncoder.
- Feature scaling: StandardScaler.
- Total encoded predictor columns: 8.
- Mean validation R²: 0.8467.
- Mean validation MAE: 237.68 grams.

The selection reflects the predefined evaluation
criterion rather than a practically meaningful
advantage over ordinary linear regression.

All model selection decisions were based on the
training partition and its cross-validation results.

#### Generated Artifacts

- `output/ridge_comparison.csv`
- `output/ridge_fold_scores.csv`

#### Reproducibility

From the repository root, with the Python virtual
environment activated:

```bash
python projects/03-first-model/regularization_experiment.py
```

#### Engineering Outcome

Task E demonstrates controlled hyperparameter
comparison, leakage-safe feature scaling,
regularisation analysis and evidence-based model
selection.

The experiment establishes that weak regularisation
provides negligible predictive improvement, while
strong regularisation reduces predictive performance
for this dataset.

The reserved test partition was not accessed during
the regularisation experiments.

At the conclusion of Task E, final held-out evaluation
had not yet been performed. Configuration freezing
and final evaluation are documented below.

### Final Model Configuration Freeze

#### Objective

Record and verify the selected model configuration
before accessing the reserved test partition.

This ensures that final held-out performance cannot
influence the feature selection or regularisation
decisions made during model development.

#### Frozen Model Configuration

| Parameter | Selected Value |
|---|---|
| Model identifier | R2 |
| Algorithm | Ridge Regression |
| Alpha | 1.0 |
| Target | body_mass_g |
| Raw predictors | 5 |
| Encoded predictor columns | 8 |
| Categorical encoding | OneHotEncoder |
| Feature scaling | StandardScaler |
| Training observations | 266 |
| Reserved test observations | 67 |
| Cross-validation folds | 5 |
| CV random state | 42 |
| Holdout random state | 11 |

The selected predictors are flipper length,
bill length, bill depth, species and sex.

#### Selection Evidence

The model was selected using training-pool
cross-validation results.

| Evaluation Metric | Value |
|---|---:|
| Mean validation R² | 0.8466699111 |
| R² standard deviation | 0.0474276268 |
| Mean validation MAE (g) | 237.6775936315 |
| MAE standard deviation (g) | 28.1488969462 |

The selection follows the predefined mean MAE
criterion rather than a practically meaningful
predictive advantage over ordinary linear regression.

#### Configuration Artifact

The machine-readable model specification is stored in:

`output/final_model_config.json`

The artifact records:

- Model parameters and selected predictors.
- Required preprocessing configuration.
- Cross-validation settings and evaluation metrics.
- Model selection justification.
- Source dataset and partition fingerprints.
- Supporting experimental artifact checksums.

The configuration was frozen before final held-out
evaluation.

#### Integrity and Reproducibility

The SHA-256 fingerprint of the frozen configuration is:

`54f6da63da610d217ae2823c48cf0b8fcaac211de7298c0ae7e3cd3851ad8c8d`

The configuration-freezing script verifies the training
partition, checks the supporting selection evidence
and refuses to overwrite a conflicting configuration.

Repeated execution verified the existing configuration
with an identical SHA-256 checksum.

#### Execution

From the repository root, with the Python virtual
environment activated:

```bash
python projects/03-first-model/freeze_model_configuration.py
```

#### Evaluation Boundary

The reserved test CSV was not accessed during
configuration freezing.

Its fingerprint was obtained from the existing
partition manifest.

The reserved partition provides a held-out evaluation
within the Session 11 experimental methodology.
However, the original dataset has been explored
during earlier coursework and does not constitute
an independent external validation dataset.

At this development stage, final held-out evaluation
had not yet been performed. The completed evaluation
is documented in the subsequent section.

### Controlled Final Evaluation Pipeline

#### Objective

Implement a controlled and reproducible evaluation
pipeline for the frozen Ridge regression model.

The final evaluator separates configuration and
training-data validation from actual held-out
test evaluation.

#### Implementation

The evaluation pipeline is implemented in:

`final_evaluation.py`

The implementation provides two explicit modes:

- `--preflight`: verify configuration, selection
  evidence and training partition integrity without
  accessing the held-out test CSV.
- `--evaluate`: execute the controlled final
  held-out evaluation.

The evaluator fits the frozen preprocessing
pipeline and Ridge model exclusively on the
training partition.

The held-out partition is subsequently verified
against its recorded SHA-256 fingerprint.

Training and testing row identifiers are checked
for overlap before prediction.

A single held-out prediction operation supplies
the final performance metrics and residual
diagnostic artifacts.

#### Evaluation Receipt

An evaluation receipt is created immediately
before opening the reserved test partition.

The receipt records the model configuration
fingerprint, partition information, evaluation
status and generated artifact fingerprints.

An existing evaluation receipt or final result
artifact prevents automatic repeated evaluation.

An interrupted evaluation retains its started
receipt for investigation.

This mechanism is an application-level safeguard
against accidental repetition rather than an
absolute restriction on deliberate dataset access.

#### Automated Synthetic-Data Validation

The automated test suite is implemented in:

`test_final_evaluation.py`

Synthetic training and testing partitions contain
24 and 6 observations respectively.

Temporary directories isolate synthetic evaluation
artifacts from the actual project outputs.

The test suite verifies:

- Regression metric calculations.
- Prediction dimensions and finite-value validation.
- Partition fingerprint validation.
- Training and testing row separation.
- Partition size validation.
- Training-only model fitting.
- Single prediction-pass behaviour.
- Diagnostic artifact generation.
- Evaluation receipt and checksum integrity.
- Prevention of repeated evaluation.
- Retention of incomplete evaluation receipts.
- Frozen configuration integrity.
- Conflicting configuration overwrite protection.
- Preflight isolation from final evaluation.

#### Automated Test Results

| Metric | Result |
|---|---:|
| Automated tests executed | 16 |
| Tests passed | 16 |
| Failures | 0 |
| Errors | 0 |
| Pass rate | 100% |
| Observed execution time | 0.886 seconds |

All tests completed successfully before the
actual held-out test evaluation.

The original frozen configuration checksum
remained unchanged.

No actual final evaluation metrics or prediction
artifacts were generated during synthetic testing.

#### Reproducibility

From the repository root, with the Python virtual
environment activated:

```bash
python projects/03-first-model/test_final_evaluation.py
```

The automated tests use synthetic data and do not
require access to the reserved test CSV.

Before the first final evaluation, preflight checks
can be executed using:

```bash
python projects/03-first-model/final_evaluation.py --preflight
```

Final held-out evaluation is a separate operation
performed only after the frozen configuration
and evaluator have been reviewed and validated.

#### Engineering Outcome

The implementation demonstrates controlled model
evaluation, integrity verification, failure
handling, reproducible testing and protection
against accidental repeated test evaluation.

At this development stage, final held-out evaluation
had not yet been performed. The completed evaluation
is documented in the subsequent section.

### Final Held-Out Model Evaluation

#### Evaluation Status

The controlled final held-out evaluation was completed
successfully on 31 December 2026.

The model configuration was frozen in commit
`f5c8cf2` before final evaluation.

The evaluation implementation and its synthetic-data
test suite were committed in `c2419dd` before the
reserved test partition was accessed for prediction.

The frozen Ridge regression model was fitted on
all 266 training observations and evaluated on
67 reserved test observations.

No model selection decisions were made using
the final held-out results.

#### Final Model Performance

| Metric | Cross-Validation Mean | Held-Out Result |
|---|---:|---:|
| R² | 0.8467 | 0.8905 |
| MAE (g) | 237.68 | 234.53 |
| RMSE (g) | Not measured in Task E | 290.48 |

The final held-out R² was approximately 0.0438
higher than the mean cross-validation R².

The held-out MAE was approximately 3.15 grams
lower than the mean cross-validation MAE,
representing an improvement of approximately 1.32%.

These results indicate that the model maintained
its predictive performance on the reserved partition.

However, differences between cross-validation
and held-out performance may reflect sampling
variability.

They do not establish superior performance on
independent external datasets.

#### Final Residual Statistics

Residuals were defined as actual body mass minus
predicted body mass.

| Statistic | Result |
|---|---:|
| Observations | 67 |
| Mean residual (g) | -73.20 |
| Residual standard deviation (g) | 281.11 |
| Minimum residual (g) | -675.75 |
| Maximum residual (g) | 547.72 |
| MAE (g) | 234.53 |
| RMSE (g) | 290.48 |

The negative mean residual indicates an average
overprediction of approximately 73.20 grams
within the held-out sample.

Individual prediction errors remain substantially
larger than the mean signed error.

#### Actual Versus Predicted Body Mass

![Final actual versus predicted body mass](output/final_actual_vs_predicted.png)

The observations generally follow the diagonal
perfect-prediction line, consistent with the
relatively high held-out R².

Several lower- and middle-mass observations
fall below the diagonal, indicating overprediction.

Some higher-mass observations fall above the
diagonal, indicating underprediction.

The plot demonstrates strong overall predictive
agreement while revealing individual prediction errors.

#### Residuals Versus Predicted Body Mass

![Final residuals versus predicted body mass](output/final_residuals_vs_predicted.png)

Residuals are distributed on both sides of zero,
although negative residuals are prominent in
the lower and middle predicted-mass ranges.

Substantial positive and negative residuals are
also present at higher predicted masses.

These patterns suggest possible variation in
prediction error across the predicted-mass range.

Visual inspection alone does not establish
heteroscedasticity or a definitive nonlinear
relationship.

#### Residual Distribution

![Final prediction residual distribution](output/final_residual_histogram.png)

The residual histogram extends in both positive
and negative directions.

Its highest-frequency interval is located on
the negative side of zero, consistent with the
observed negative mean residual.

The distribution therefore reflects a tendency
towards overprediction in the held-out sample.

Normality was not formally established.

#### Three Worst Predictions

| Source Row ID | Species | Sex | Actual (g) | Predicted (g) | Residual (g) |
|---:|---|---|---:|---:|---:|
| 189 | Chinstrap | Female | 2700.00 | 3375.75 | -675.75 |
| 103 | Adelie | Female | 2925.00 | 3565.12 | -640.12 |
| 262 | Gentoo | Male | 4750.00 | 5300.76 | -550.76 |

All three worst predictions were overpredictions.

The observations represent three different
penguin species, demonstrating that large
individual prediction errors were not restricted
to a single species.

#### Group-Level Residual Analysis

##### Performance by Species

| Species | Observations | Mean Residual (g) | MAE (g) |
|---|---:|---:|---:|
| Adelie | 23 | -94.26 | 222.37 |
| Chinstrap | 15 | -214.93 | 284.02 |
| Gentoo | 29 | 16.81 | 218.58 |

Chinstrap observations exhibited the highest
species-level MAE and the largest average
overprediction.

Gentoo observations exhibited the lowest
species-level MAE and relatively small
mean signed error.

##### Performance by Sex

| Sex | Observations | Mean Residual (g) | MAE (g) |
|---|---:|---:|---:|
| Female | 29 | -84.19 | 203.58 |
| Male | 38 | -64.81 | 258.15 |

The observed MAE for male penguins was
approximately 26.8% higher than for female
penguins.

These group-level findings are descriptive
and do not establish statistically significant
differences or causal relationships.

The relatively small group sizes limit broader
conclusions.

#### Final Evaluation Artifacts

The controlled evaluator generated:

- `output/final_evaluation_metrics.json`
- `output/final_evaluation_receipt.json`
- `output/final_predictions.csv`
- `output/final_residual_summary.csv`
- `output/final_worst_predictions.csv`
- `output/final_group_residuals.csv`
- `output/final_actual_vs_predicted.png`
- `output/final_residuals_vs_predicted.png`
- `output/final_residual_histogram.png`

The previously frozen configuration is retained in:

`output/final_model_config.json`

#### Independent Artifact Verification

The saved evaluation evidence can be verified using:

`verify_final_evaluation.py`

The verification procedure checks:

- Frozen configuration and evaluation receipt consistency.
- SHA-256 checksums of all eight recorded result artifacts.
- Prediction count and row identifier uniqueness.
- Separation of prediction row IDs from training row IDs.
- Residual and absolute error calculations.
- Independently recalculated R², MAE and RMSE.
- Residual summary statistics.
- Identification of the three worst predictions.
- Group-level residual statistics.

All artifact verification checks passed.

The verifier does not fit a model, generate new
predictions or reopen the reserved test CSV.

The original test partition fingerprint is
verified against the recorded manifest and receipt,
rather than recalculated from the reserved CSV
during artifact verification.

From the repository root, with the Python virtual
environment activated:

```bash
python projects/03-first-model/verify_final_evaluation.py
```

The final evaluation should not be automatically
repeated for routine verification.

#### Model Limitations

The final evaluation identifies the following
limitations:

- Average overprediction within the held-out sample.
- Substantial individual prediction errors.
- Descriptive differences in group-level accuracy.
- Possible variation in residual behaviour across
  predicted body mass ranges.
- A relatively small dataset and test partition.
- Exclusion of nine observations with missing sex values.
- Previous exploratory use of the original dataset
  during earlier coursework.
- No independent external validation dataset.
- Independent availability of species and sex at prediction
  time has not been established for production use.

Future investigations could explore model calibration,
nonlinear relationships, alternative estimators and
group-specific prediction performance.

Such investigations would require an appropriately
separated evaluation protocol and should not be
used to retrospectively optimise the frozen model
against these held-out results.

#### Final Engineering Conclusion

Session 11 demonstrates a complete model evaluation
workflow covering split instability, leakage-safe
cross-validation, residual diagnostics, feature
ablation, regularisation, configuration freezing,
synthetic-data testing and controlled final evaluation.

The selected Ridge regression model achieved a
held-out R² of 0.8905 and MAE of 234.53 grams.

The final model and its limitations have been
documented without adjusting the selected
configuration in response to held-out performance.

### Full Regression Validation

#### Objective

Verify that Session 11 evaluation capabilities
operate correctly without introducing regressions
into previously validated engineering projects.

#### Additional Session 11 Component Tests

The component regression suite is implemented in:

`test_evaluation_components.py`

The suite contains 32 automated tests covering:

- Evaluation partition schema and row validation.
- Training partition and manifest integrity.
- Predictor allowlist enforcement.
- Target leakage prevention.
- Deterministic cross-validation.
- Fold overlap and coverage protection.
- Training-only feature scaling.
- Unknown categorical value handling.
- Independent fold metric comparisons.
- Residual calculations and prediction ranking.
- Out-of-fold prediction alignment.
- Group-level residual statistics.
- Feature ablation consistency.
- Ridge estimator configurations.
- Regularisation comparison consistency.
- Random-split experiment reproducibility.

Synthetic fixtures and temporary directories are
used to isolate the additional component tests
from the actual evaluation partitions.

All 32 tests passed during initial execution and
subsequent regression validation.

#### Session 11 Automated Test Coverage

| Test Suite | Tests Passed |
|---|---:|
| Final evaluation pipeline | 16 |
| Evaluation components | 32 |
| Total Session 11 automated tests | 48 |

#### Cumulative Project Regression Results

The full regression validation was completed
successfully on 31 December 2026.

| Project | Test File | Tests Passed |
|---|---|---:|
| 01 - Data exploration | test_clean.py | 3 scenarios |
| 02 - Data pipeline | test_pipeline.py | 6 |
| 02 - API integration | test_fetch.py | 42 |
| 02 - Feature engineering | test_features.py | 30 |
| 03 - Supervised learning | test_model.py | 18 |
| 03 - Final evaluation | test_final_evaluation.py | 16 |
| 03 - Evaluation components | test_evaluation_components.py | 32 |

The cumulative validation comprises:

- 144 counted automated regression tests.
- Three additional data-cleaning test scenarios.
- Seven successfully executed test suites.
- A combined total of 147 tests and scenarios.

Repeated executions of the same tests are not
counted as additional distinct tests.

All seven test scripts returned exit status 0.

#### Regression Reproducibility

With the repository Python virtual environment
activated, execute the test files from their
respective project directories.

Project 01:

```bash
cd ~/ai-engineering/projects/01-data-exploration
python test_clean.py
```

Project 02:

```bash
cd ~/ai-engineering/projects/02-pipeline
python test_pipeline.py
python test_fetch.py
python test_features.py
```

Project 03:

```bash
cd ~/ai-engineering/projects/03-first-model
python test_model.py
python test_final_evaluation.py
python test_evaluation_components.py
```

#### Post-Regression Evaluation Integrity

Following regression execution, the final
evaluation evidence was verified using:

```bash
cd ~/ai-engineering
python projects/03-first-model/verify_final_evaluation.py
```

All final evaluation artifact checks passed.

The frozen configuration fingerprint remained
unchanged, and no unintended tracked-file
modifications were detected.

The final held-out evaluation was not repeated.

Artifact verification, experimental reproducibility,
visual inspection and Git quality checks are recorded
separately from the automated regression test count.

#### Engineering Outcome

Session 11 adds 48 automated tests to the
existing project regression coverage.

The cumulative validation provides evidence of
functional correctness, reproducibility, leakage
protection, controlled evaluation and compatibility
with previously implemented project capabilities.

Successful regression testing does not establish
the absence of all possible implementation defects
or guarantee generalisation to external datasets.
