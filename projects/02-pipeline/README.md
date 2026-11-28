# Reusable Data Pipeline

## Project overview

This project implements a modular, reusable Python data pipeline using the Palmer Penguins dataset.

The pipeline loads, validates, cleans and transforms the data, generates summary statistics by species, and saves the results as a CSV file.

## Failure modes

The pipeline was deliberately tested against four failure scenarios to assess the clarity of its error handling.

| Test scenario | Expected behaviour | Observed error message | Result |
|---|---|---|---|
| Required column removed (`species`) | Identify the missing column | `Missing required columns: ['species']` | Passed |
| Empty CSV file | Report that the input file is empty | `Input file is empty: data/empty_test.csv` | Passed |
| Incorrect file path | Identify the missing input file | `Input file not found: data/nonexistent_penguins.csv` | Passed |
| Non-numeric value in `body_mass_g` | Identify the column containing invalid values | `Column 'body_mass_g' contains non-numeric values.` | Passed |

### Failure-mode test observations

All four tests produced clear and understandable error messages.

- Missing columns are detected during data validation.
- Empty files and missing files are handled during data loading.
- Invalid numeric values are rejected during data cleaning.
- Temporary test files were removed after testing, and the original dataset was preserved.

These tests demonstrate that the pipeline handles the tested failure scenarios without silently processing invalid input.

## Configuration and reusability

The pipeline uses `config.py` to manage input and output paths,
required columns, numeric and text columns, grouping columns,
feature names, conversion factors, and rounding precision.

### Second dataset demonstration

The pipeline was tested using a synthetic wildlife dataset
(`data/wildlife.csv`) containing nine records.

The wildlife dataset uses different column names from the
Palmer Penguins dataset:

| Penguins | Wildlife |
|---|---|
| species | animal |
| island | habitat |
| body_mass_g | weight_g |
| flipper_length_mm | body_length_cm |

After updating the configuration and correcting the feature
module to use configuration variables, the wildlife pipeline
ran successfully without further processing-code changes.

Results:

| Animal | Count | Mean mass (kg) | Mean mass/length |
|---|---:|---:|---:|
| Deer | 3 | 67.67 | 422.06 |
| Fox | 3 | 6.57 | 77.16 |
| Rabbit | 3 | 2.00 | 47.17 |

All automated verification assertions passed.

### Assumptions and limitations

- Input datasets must be CSV files with the configured columns.
- Mass measurements must be numeric and expressed in grams.
- Length measurements must be numeric and non-zero.
- Missing numeric measurements are removed during cleaning.
- The mass conversion factor is 1,000 grams per kilogram.
- The mass-to-length ratio uses the original mass values
  divided by the configured length measurements.
- The wildlife dataset is synthetic and used only to
  demonstrate pipeline reusability.
- The meaning and units of the ratio depend on the dataset.

## Automated testing

The project includes five automated tests in `test_pipeline.py`.

The tests verify:

1. `load_data()` loads the expected dataset.
2. `validate_data()` raises a `ValueError` when a required column is missing.
3. `clean_data()` removes rows with missing numeric measurements.
4. `add_features()` generates the correct derived features.
5. `summarise()` produces the expected species counts.

### Running the tests

From the `projects/02-pipeline` directory, run:

```bash
python test_pipeline.py

```

### Test results

All five automated tests passed successfully.

The tests use Python assertions and require no additional
testing framework.

### Reproducibility

To run the complete pipeline:

```bash
python pipeline.py
```

The pipeline uses the settings in `config.py` and saves
the results to `output/species_summary.csv`.

## Understanding `return` versus `print()`

In Python, `print()` displays information on the screen, while `return` sends a value back to the code that called a function. Printing is useful for checking results, but returning values allows other functions to use them.

In my Session 7 pipeline, `load_data()` returns the DataFrame loaded from the CSV file. The validation and cleaning stages can then work with that DataFrame. `clean_data()` returns the cleaned DataFrame, which is passed to `add_features()`. The `add_features()` function returns a DataFrame containing the new numerical features, including the NumPy-calculated mass-to-length ratio. Finally, `summarise()` returns the grouped summary DataFrame, which the pipeline saves as a CSV file.

If these functions only printed their results instead of returning them, their callers would receive `None`. The next stage would not receive the DataFrame it needs, and the pipeline would fail when trying to validate, clean, transform or save the data.

For example, `print(cleaned_df)` would display the cleaned data but would not pass it to the next function. In contrast, `return cleaned_df` makes that DataFrame available for further processing.

This helped me understand that `print()` is mainly for displaying information, whereas `return` is essential for connecting the stages of my reusable pipeline.

## Session 8 – APIs and JSON

### Task A – API Exploration

#### Objective

Explore a real-world public API before integrating it into the reusable data pipeline. The purpose is to understand HTTP responses, rate limits, JSON structures, nested dictionaries, lists and nullable fields before implementing automated data fetching.

#### Selected API

The GitHub REST API was selected because it provides real-world repository metadata, supports unauthenticated public requests and contains nested JSON structures suitable for practising data extraction and transformation.

- API provider: GitHub
- Endpoint: `https://api.github.com/orgs/pandas-dev/repos`
- HTTP method: GET
- Authentication: Not required for the initial public API request
- Request timeout: 10 seconds
- Query parameters: `per_page=10`, `page=1`
- Exploration script: `explore_api.py`
- Exploration date: 28 November 2026

#### HTTP Response and Rate Limits

The initial API request completed successfully.

| Metric | Observed value |
|---|---|
| HTTP status code | 200 |
| Rate limit | 60 |
| Remaining requests | 59 |
| Requests used | 1 |
| Records retrieved | 10 |
| Top-level response type | List |

The script checks the HTTP status using `response.raise_for_status()` before parsing the JSON response. This prevents unsuccessful HTTP responses from being incorrectly processed as valid repository data.

#### JSON Response Structure

The API returns a top-level list containing repository dictionaries. Each dictionary represents a public repository belonging to the pandas-dev organisation.

The first repository returned was `pandas-dev/pandas`.

The response contains several Python data types after JSON parsing:

| Data type | Example fields |
|---|---|
| String | name, full_name, visibility |
| Integer | id, size, stargazers_count, forks_count |
| Boolean | private, archived, disabled |
| Dictionary | owner, license, permissions, custom_properties |
| List | topics |
| NoneType | mirror_url and nullable metadata fields |

Because the response is a list rather than a dictionary, top-level dictionary keys were inspected at the individual repository-record level.

#### Nested Dictionary Fields

Four top-level fields containing dictionaries were identified across the ten repository records.

| Field | Description |
|---|---|
| owner | Information about the repository owner |
| license | Software licence information; may be null |
| permissions | Repository access permissions |
| custom_properties | Additional repository metadata |

During data preparation, nested dictionaries will be flattened using `pandas.json_normalize()`. Relevant fields such as `owner.login` and `license.spdx_id` will be retained where appropriate, while unnecessary metadata will be excluded.

#### List Fields

The `topics` field was the only top-level list field identified across the sampled repository records.

The pandas repository contained six topics:

- alignment
- data-analysis
- data-science
- flexible
- pandas
- python

The proposed approach is to convert the topics list into a comma-separated string and create a numerical `topic_count` column.

This preserves repository-level information without introducing duplicate repository rows.

#### Nullable Fields

All ten repository records were inspected to identify explicit null values.

| Field | Null count | Total records | Null percentage |
|---|---:|---:|---:|
| description | 2 | 10 | 20% |
| homepage | 6 | 10 | 60% |
| language | 2 | 10 | 20% |
| license | 4 | 10 | 40% |
| mirror_url | 10 | 10 | 100% |

No missing top-level dictionary keys were detected across the ten sampled records.

However, the presence of a dictionary key does not guarantee that its value is usable. For example, the `language` key exists in every sampled record, but two repositories have an explicit null language value.

Using `record.get("language", "Unknown")` does not replace an explicit null value. Therefore, `record.get("language") or "Unknown"` can be used to handle missing or null language values.

#### Repository Summary

| Repository | Language | Stars | Forks | Topic count |
|---|---|---:|---:|---:|
| pandas | Python | 50645 | 20727 | 6 |
| pandas-governance | Unknown | 36 | 6 | 0 |
| pandas-msgpack | Python | 25 | 19 | 3 |
| pandas-compat | Python | 7 | 4 | 2 |
| pandas-release | Python | 8 | 9 | 0 |
| pandas-blog | Python | 8 | 0 | 0 |
| .github | Unknown | 3 | 5 | 0 |
| pandas-user-surveys | Jupyter Notebook | 9 | 4 | 0 |
| pandas-dev-flaker | Python | 10 | 6 | 5 |
| pandas-stubs | Python | 330 | 215 | 0 |

These values represent a snapshot of the API response at the time of exploration and may change over time.

#### Key Findings

1. The API returns a list of repository dictionaries rather than a single top-level dictionary.
2. Repository records contain nested dictionaries that require flattening before tabular analysis.
3. Lists such as repository topics require an explicit transformation decision.
4. Fields can be present in every record while still containing null values.
5. Rate limit headers provide information that can help prevent excessive API requests.
6. Repository statistics and metadata can change over time, making caching valuable during development.

#### Running the Exploration Script

From the repository root:

```bash
source venv/bin/activate
cd projects/02-pipeline
python explore_api.py
```

#### Task A Outcome

The public GitHub API was successfully explored before implementing pipeline integration. The response structure, nested dictionaries, list fields, nullable fields and rate limit information were identified and documented.

These findings provide the basis for implementing a reliable API fetch stage in Task B.