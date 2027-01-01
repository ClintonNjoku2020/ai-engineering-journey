# AI Engineering Journey

## About This Repository

This repository documents my practical learning journey
through the Refonte Learning AI Engineering Training
and Internship Programme.

It contains Python programming exercises, data exploration
projects, reusable data pipelines, API integration,
feature engineering, supervised machine learning,
model evaluation and technical documentation.

The repository demonstrates my progressive development
of reproducible, maintainable and professionally
validated AI engineering capabilities.

## Learning Objectives

- Strengthen Python programming and software engineering skills.
- Develop practical experience in data analysis and machine learning.
- Build reliable, reusable and maintainable applications.
- Implement reproducible model development and evaluation workflows.
- Apply professional Git, testing and documentation practices.
- Explore prompt engineering, large language models and AI applications.
- Build a portfolio of practical AI engineering projects.

## Repository Structure

```text
ai-engineering/
├── README.md
├── SETUP.md
├── .gitignore
├── requirements.txt
├── data/
├── practice/
└── projects/
    ├── 01-data-exploration/
    ├── 02-pipeline/
    └── 03-first-model/
```

## Engineering Projects

### 01 — Palmer Penguins: Data Exploration and Cleaning

[View Project](projects/01-data-exploration/README.md)

This project demonstrates:

- Exploratory data analysis.
- Missing-value and duplicate-record handling.
- Reusable data cleaning functions.
- Date parsing and data quality experiments.
- Reference dataset integration.
- Statistical analysis and data visualisation.

Key findings include the higher average body mass and
longer average flipper length of Gentoo penguins.

### 02 — Reusable Data Pipeline and Feature Engineering

[View Project](projects/02-pipeline/README.md)

This project extends the data exploration workflow into
a reusable and validated data engineering pipeline.

Implemented capabilities include:

- Data ingestion, validation, cleaning and transformation.
- Reusable pipeline functions and structured logging.
- API integration, caching and retry handling.
- JSON data normalisation.
- Deterministic feature engineering.
- Numerical, binary and categorical feature representation.
- Feature provenance and data leakage analysis.
- Training-only preprocessing and feature scaling.
- Automated regression testing.

The engineered Palmer Penguins dataset provides the
input for the subsequent supervised learning project.

### 03 — Supervised Learning and Model Evaluation

[View Project](projects/03-first-model/README.md)

This project predicts penguin body mass using physical
measurements and selected eligible predictors.

Session 10 established the supervised regression workflow,
including baseline comparison, coefficient interpretation,
overfitting experiments and feature contribution analysis.

Session 11 extended the project with:

- Train-test split instability analysis.
- Leakage-safe five-fold cross-validation.
- Out-of-fold residual diagnostics.
- Controlled feature ablation and redundancy analysis.
- Ridge regularisation and hyperparameter comparison.
- Frozen model configuration and data provenance.
- Controlled held-out evaluation.
- Independent verification of archived evaluation artifacts.

#### Session 11 Final Model Results

The selected Ridge regression model uses alpha 1.0
and five raw predictors represented by eight encoded
feature columns.

| Evaluation metric | Result |
|---|---:|
| Training observations | 266 |
| Held-out observations | 67 |
| Mean cross-validation R² | 0.8467 |
| Mean cross-validation MAE | 237.68 g |
| Held-out R² | 0.8905 |
| Held-out MAE | 234.53 g |
| Held-out RMSE | 290.48 g |

Model selection was based on training-pool
cross-validation rather than final held-out performance.

The selected Ridge model offered a practically negligible
mean validation MAE improvement over ordinary linear
regression.

These results represent evaluation on a reserved partition
of the historical Palmer Penguins dataset, not independent
external or production validation.

## Automated Testing and Engineering Validation

The cumulative regression validation completed on
31 December 2026 produced the following results:

| Engineering component | Tests passed |
|---|---:|
| Data cleaning | 3 scenarios |
| Reusable data pipeline | 6 |
| API integration | 42 |
| Feature engineering | 30 |
| Supervised learning | 18 |
| Controlled final evaluation | 16 |
| Evaluation components | 32 |

Total validation coverage:

- 144 counted automated regression tests.
- Three additional data-cleaning test scenarios.
- Seven successfully executed test suites.
- 147 tests and scenarios in total.

Artifact integrity verification and experimental
reproducibility checks are recorded separately from
automated regression test counts.

## Programme Progress

### Sessions 1–6 — Engineering Foundations

- Python development environment configuration.
- Python programming and NumPy exercises.
- Data exploration, cleaning and visualisation.
- Reusable functions and data integration.
- Git branching, pull requests and repository documentation.

### Sessions 7–9 — Data Engineering

- Reusable data processing pipelines.
- API integration and robust data retrieval.
- Feature engineering and categorical encoding.
- Data leakage analysis and preprocessing validation.

### Session 10 — Supervised Learning

- Regression model training.
- Baseline evaluation.
- Overfitting investigation.
- Feature contribution analysis.
- Automated modelling tests.

### Session 11 — Model Evaluation and Generalisation

- Cross-validation and evaluation stability.
- Residual diagnostics and group-level error analysis.
- Feature ablation and regularisation.
- Configuration freezing and controlled final evaluation.
- Expanded automated regression coverage.

## Getting Started

Clone the repository:

```bash
git clone https://github.com/ClintonNjoku2020/ai-engineering-journey.git
cd ai-engineering-journey
```

Create and activate a Python virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Consult the relevant project README for its dependency
requirements, execution instructions and expected results.

For Project 03, install the pinned modelling dependencies:

```bash
python -m pip install -r projects/03-first-model/requirements.txt
```

The verified Project 03 development environment uses
Python 3.14.4.

For additional environment guidance, see [SETUP.md](SETUP.md).

## Professional Engineering Workflow

The repository follows a progressive development process:

1. Implement changes on a dedicated feature branch.
2. Conduct functional and regression validation.
3. Document implementation results and limitations.
4. Open a GitHub pull request for review.
5. Obtain supervisor approval before merging.
6. Synchronise and verify the approved main branch.
7. Progressively update the live engineering portfolio.

## Tools and Technologies

- Python
- Pandas
- NumPy
- Matplotlib
- Scikit-learn
- Jupyter Notebook
- Git and GitHub
- WSL Ubuntu
- Visual Studio Code

## Future Development

Future work will include:

- Evaluating model generalisation on independent datasets.
- Investigating prediction uncertainty and calibration.
- Exploring model persistence and serving architectures.
- Developing AI applications using large language models.
- Extending automated testing and deployment workflows.

## Author

**Clinton Njoku**

AI Engineering Training and Internship Programme

- Portfolio: https://www.clintonnjoku.com
- GitHub: https://github.com/ClintonNjoku2020

## Long-Term Objective

To develop a professional portfolio of AI engineering
projects demonstrating practical problem-solving,
reproducible workflows, maintainable code and reliable
AI application development.
