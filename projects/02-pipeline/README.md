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

### Task B – Build a Reusable API Fetch Stage

#### Objective

Extend the existing reusable data pipeline to support external API data while preserving its existing validation, cleaning, feature engineering, summarisation and output-saving stages.

The pipeline now supports two data sources selected through configuration: a local CSV file and the GitHub REST API.

#### Fetch Module

A dedicated `fetch.py` module was implemented to separate data acquisition from downstream processing.

| Function | Responsibility |
|---|---|
| `fetch_json()` | Retrieve JSON data using HTTP requests, timeouts, retries, exponential backoff and rate-limit handling. |
| `calculate_retry_delay()` | Calculate appropriate retry delays using exponential backoff and server-provided headers. |
| `fetch_with_cache()` | Store and reuse local JSON responses, validate cache identity and support forced refresh. |
| `fetch_dataset()` | Validate the JSON response structure, flatten nested dictionaries and return a Pandas DataFrame. |

This modular design follows the principle of separation of concerns, allowing data acquisition to change independently of the downstream processing stages.

#### HTTP Requests and Error Handling

The fetch module uses the Python `requests` library to retrieve external API data.

Each request has a configurable timeout of 10 seconds and a maximum of three attempts by default.

The HTTP status code is checked before parsing the JSON response.

| Failure condition | Handling strategy |
|---|---|
| HTTP 401 | Raise immediately without retrying. |
| HTTP 403 – permission error | Raise immediately without retrying. |
| HTTP 403 – rate limited | Calculate an appropriate waiting period before retrying. |
| HTTP 404 | Raise immediately without retrying. |
| HTTP 429 | Respect rate-limit headers and retry when appropriate. |
| HTTP 5xx | Retry with exponential backoff. |
| Connection error | Retry with exponential backoff. |
| Timeout | Retry with exponential backoff. |
| Invalid JSON | Raise a descriptive ValueError. |
| Maximum attempts exhausted | Raise RuntimeError. |

#### Exponential Backoff and Rate Limits

Temporary failures are retried using exponential backoff:

`delay = 2 ** attempt`

With three maximum attempts, the standard waiting periods are two seconds and four seconds.

The function does not introduce an unnecessary waiting period after the final failed attempt.

GitHub rate-limit headers are also considered:

- `Retry-After`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

The retry-delay helper selects an appropriate waiting period based on the available headers. A conservative 60-second delay is used when a rate-limited response does not provide a usable waiting instruction.

A maximum automatic retry delay of 60 seconds was introduced to prevent excessive blocking. If the server requires a longer waiting period, the application stops with an informative error rather than retrying prematurely.

Numeric Retry-After values are supported. Unsupported header formats produce an informative error.

#### Local JSON Caching

The API response is cached locally at:

`cache/github_repos.json`

The cache contains both the request identity and the retrieved JSON data.

Request identity includes the API URL and query parameters. This prevents a cached response from being reused for a different request.

The caching implementation supports:

- Initial cache creation.
- Reuse of matching cached responses.
- Forced refresh using `refresh=True`.
- Automatic refresh when request parameters change.
- Recovery from corrupted cache files.
- Temporary-file writing before replacing the existing cache.

During validation, the cache contained ten repository records and occupied 65,369 bytes.

The cache reuse test confirmed that no additional API requests were made when a matching cache was available.

The cache directory is excluded from version control through `.gitignore`.

#### JSON-to-DataFrame Conversion

The `fetch_dataset()` function validates that the API response is a non-empty list containing dictionaries.

Nested JSON dictionaries are flattened using:

`pd.json_normalize(data, sep=".")`

The sampled GitHub response produced a DataFrame containing ten rows and 109 columns.

Essential data preparation includes replacing missing programming languages with `Unknown` and rejecting non-positive repository sizes before ratio-based feature calculations.

Further transformations of list fields and nullable metadata are addressed in Task C.

#### Configuration Profiles

Two configuration profiles are supported.

| Configuration | Penguins | GitHub |
|---|---|---|
| Profile | penguins | github |
| Data source | Local CSV | External API |
| Group column | species | language |
| First numerical column | body_mass_g | stargazers_count |
| Second numerical column | flipper_length_mm | size |
| First derived feature | mass_kg | stars_in_thousands |
| Second derived feature | mass_per_flipper | stars_per_kb |
| Output file | species_summary.csv | github_summary.csv |

The active profile is controlled by the `PIPELINE_PROFILE` environment variable.

The default profile remains `penguins` to preserve backwards compatibility with Session 7.

Legacy measurement-related configuration variable names were retained to avoid modifying the existing feature engineering implementation.

#### Running the Pipeline

From the repository root, activate the virtual environment and navigate to the project:

```bash
source venv/bin/activate
cd projects/02-pipeline
```

Run the default penguins pipeline:

```bash
python pipeline.py
```

Run the GitHub pipeline, reusing cached data when available:

```bash
PIPELINE_PROFILE=github API_REFRESH=false python pipeline.py
```

Force a fresh API request:

```bash
PIPELINE_PROFILE=github API_REFRESH=true python pipeline.py
```

#### GitHub Feature Engineering

The existing feature engineering functions were reused through configuration.

The two calculated features are:

- Stars in thousands: repository star count divided by 1,000.
- Stars per KB: repository star count divided by repository size in kilobytes.

These features demonstrate the reusability of the existing mathematical transformations.

Stars per KB is an experimental popularity-to-size measure and should not be interpreted as a measure of software quality.

The inherited two-decimal rounding also limits precision for repositories with small star counts.

#### GitHub Pipeline Results

The cached dataset contained ten repositories distributed across three programming language groups.

| Language | Count | Mean stars in thousands | Mean stars per KB |
|---|---:|---:|---:|
| Jupyter Notebook | 1 | 0.01 | 0.06 |
| Python | 7 | 7.29 | 0.12 |
| Unknown | 2 | 0.02 | 0.72 |

All ten repositories were accounted for in the summary.

The resulting CSV was saved to:

`output/github_summary.csv`

These results represent the cached API snapshot and may change when fresh data is retrieved.

#### Backwards Compatibility

The original penguins pipeline continued to operate successfully.

| Metric | Result |
|---|---:|
| Original records | 344 |
| Cleaned records | 342 |
| Records removed | 2 |
| Species groups | 3 |
| Original regression tests passed | 6 |

No changes were made to `cleaning.py` or `features.py`.

The existing validation, cleaning, feature engineering, summarisation and output-saving logic was reused for both data sources.

#### Automated Fetch Testing

A permanent automated test suite was implemented in `test_fetch.py` using Python's built-in `unittest` and `unittest.mock` modules.

The tests use simulated HTTP responses and temporary cache files, eliminating the need for live API requests during automated testing.

| Test category | Tests passed |
|---|---:|
| HTTP requests and error handling | 12 |
| Cache management | 5 |
| DataFrame preparation | 7 |
| Total fetch tests | 24 |
| Existing pipeline regression tests | 6 |
| Combined automated tests | 30 |

All 24 fetch tests passed successfully on 30 November 2026.

The existing six pipeline regression tests also passed.

Run the fetch test suite using:

```bash
python test_fetch.py
```

Run the original pipeline regression tests using:

```bash
PIPELINE_PROFILE=penguins python test_pipeline.py
```

#### Integration Testing

End-to-end testing confirmed that:

- Both configuration profiles execute successfully.
- All ten GitHub repository records are accounted for.
- A valid matching cache prevents additional HTTP requests.
- The generated output CSV matches the returned summary DataFrame.
- Each profile writes to a separate output file.

#### Engineering Observation: CSV Data Types

During integration testing, a DataFrame equality assertion initially failed because the returned DataFrame and the reloaded CSV used different Pandas string index data types.

Although their values were equivalent, CSV serialisation does not preserve all Pandas dtype metadata.

The test was corrected using `check_dtype=False` and `check_index_type=False` while continuing to compare the actual data values and labels.

This demonstrated the importance of distinguishing data corruption from differences in data representation during serialisation and deserialisation.

#### Task B Outcome

The reusable pipeline was successfully extended to support external API data through a dedicated fetch module.

HTTP error handling, retries, exponential backoff, rate-limit handling, caching, JSON normalisation, configuration-driven source selection and automated testing were implemented and validated.

Both the original CSV-based pipeline and the new API-based pipeline execute successfully without modifications to the existing cleaning and feature engineering modules.