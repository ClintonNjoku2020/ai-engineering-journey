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

### Session 8 – Task D: API Failure-Path Testing

#### Objective

Extend the existing failure-mode testing to cover external API requests, network failures, authentication requirements and local cache reuse.

Unlike the automated tests that use simulated HTTP responses, the manual failure-path tests included actual API requests and an actual interruption of internet connectivity.

The tests were conducted on 2 December 2026.

#### API Failure Modes

| Test scenario | Cause | Observed error message or behaviour | Result |
|---|---|---|---|
| HTTP 404 | Request to a nonexistent GitHub repository | `404 Client Error: Not Found for url: https://api.github.com/repos/pandas-dev/session8-nonexistent-repository-2026` | Passed |
| No internet connection | Temporary disconnection from the internet | `Failed to fetch https://api.github.com/orgs/pandas-dev/repos after 3 attempts.` | Passed |
| DNS resolution failure | GitHub hostname could not be resolved while offline | `[Errno -3] Temporary failure in name resolution` | Passed |
| Missing API key | Public endpoint accessed without authentication | HTTP 200; no Authorization header supplied | Not applicable as a failure scenario |
| Existing valid cache | Matching cached JSON response available with refresh disabled | Pipeline completed successfully with zero HTTP requests | Passed |

#### D1 – Actual HTTP 404 Error

A live request was made to a deliberately nonexistent GitHub repository:

`https://api.github.com/repos/pandas-dev/session8-nonexistent-repository-2026`

The actual HTTP response status was 404.

Observed exception type:

`HTTPError`

Observed error message:

```text
404 Client Error: Not Found for url: https://api.github.com/repos/pandas-dev/session8-nonexistent-repository-2026
```

| Validation metric | Observed result |
|---|---:|
| HTTP status code | 404 |
| Request attempts | 1 |
| Retry delays | 0 |
| Remaining API rate limit | 59 |

The fetch function correctly classified HTTP 404 as a non-retryable error and raised an exception immediately.

No unnecessary retry attempts were made.

#### D2 – Actual Offline Network Failure

Internet connectivity was temporarily disabled on the development computer.

The fetch function was executed against the valid GitHub organisation repositories endpoint with three maximum attempts and a configured request timeout of five seconds.

The actual network failure occurred during DNS resolution.

Observed final exception type:

`RuntimeError`

Observed final error message:

```text
Failed to fetch https://api.github.com/orgs/pandas-dev/repos after 3 attempts.
```

Underlying exception type:

`ConnectionError`

Underlying error message:

```text
HTTPSConnectionPool(host='api.github.com', port=443): Max retries exceeded with url: /orgs/pandas-dev/repos (Caused by NameResolutionError("HTTPSConnection(host='api.github.com', port=443): Failed to resolve 'api.github.com' ([Errno -3] Temporary failure in name resolution)"))
```

The observed retry sequence was:

| Attempt | Outcome | Subsequent retry delay |
|---|---|---:|
| 1 | ConnectionError | 2 seconds |
| 2 | ConnectionError | 4 seconds |
| 3 | ConnectionError | No further retry |

The fetch function correctly exhausted its three permitted attempts and raised a descriptive RuntimeError while preserving the underlying ConnectionError through exception chaining.

The total observed execution time was approximately 36 seconds.

An important engineering observation was that each failed request attempt lasted approximately ten seconds despite the configured five-second timeout. This demonstrated that the request timeout is not necessarily a strict upper limit on total wall-clock execution time, particularly when DNS resolution is involved.

Internet connectivity was restored after the test and verified through a successful HTTP 200 response from the GitHub API.

#### D3 – Authentication Requirements

The selected GitHub REST API endpoint provides public repository information:

`https://api.github.com/orgs/pandas-dev/repos`

A separate live request was made without an API token or Authorization header.

Automatic environment-derived authentication was disabled during the verification.

| Validation metric | Observed result |
|---|---|
| HTTP status | 200 |
| Authorization header present | False |
| Reported API rate limit | 60 |
| Remaining API requests | 56 |
| Response type | List |
| Repository records returned | 1 |

The successful response confirmed that authentication was not required for the selected public endpoint.

Consequently, testing a missing or incorrect API key was not applicable to the current pipeline implementation.

The automated fetch tests nevertheless include simulated HTTP 401 and HTTP 403 permission errors, confirming that these non-retryable responses are handled appropriately.

#### D4 – Cache-Only Pipeline Execution

The complete GitHub pipeline was executed with the following configuration:

```bash
PIPELINE_PROFILE=github API_REFRESH=false
```

The existing cache was available at:

`cache/github_repos.json`

HTTP requests through the fetch module were intercepted using `unittest.mock.patch`. Any attempted HTTP request would have caused the integration test to fail.

The pipeline successfully reused the existing cached response, completed all analytical processing stages and generated the expected summary.

| Validation metric | Observed result |
|---|---:|
| Cache file size | 65,369 bytes |
| HTTP requests | 0 |
| Repository records processed | 10 |
| Analytical columns | 16 |
| Language groups | 3 |
| Cache content modified | No |
| Cache modification timestamp changed | No |
| Output CSV matches returned DataFrame | Yes |

#### Cache Integrity Verification

The SHA-256 checksum of the cached JSON file was calculated before and after execution.

Both calculations produced the following identical checksum:

```text
a0ac5ca9322f0c390e692ea54a7adb3114150cb6e093f0a981c30d8fd28f5508
```

The file modification timestamp also remained unchanged.

This confirmed that the cache was reused without rewriting or modifying its contents.

The generated summary retained all ten repositories:

| Language | Repository count | Mean stars in thousands | Mean stars per KB |
|---|---:|---:|---:|
| Jupyter Notebook | 1 | 0.01 | 0.06 |
| Python | 7 | 7.29 | 0.12 |
| Unknown | 2 | 0.02 | 0.72 |

This test demonstrates that the pipeline can process previously retrieved API data without network access when a valid matching cache is available.

If the cache is missing, corrupted or does not match the configured request, the pipeline attempts to retrieve fresh data instead.

#### Regression Testing

Following the manual failure-path tests, the permanent automated test suites were executed again.

| Test suite | Tests passed |
|---|---:|
| Fetch and data preparation tests | 42 |
| Original pipeline regression tests | 6 |
| Total | 48 |

All 42 fetch and preparation tests passed in 0.144 seconds on 2 December 2026.

All six original pipeline regression tests also passed.

No modifications to the existing Python implementation were necessary during Task D.

#### Task D Outcome

The fetch module successfully handled actual HTTP 404 errors, network connectivity failures, DNS resolution failures and exhausted retry attempts.

The selected public API was confirmed to be accessible without authentication.

Cache-only execution was verified through zero HTTP requests, an unchanged SHA-256 checksum and an unchanged cache modification timestamp.

All observed failure messages were documented, and all 48 automated tests continued to pass.

The results demonstrate reliable error handling, appropriate retry behaviour, cache integrity and backwards compatibility for the tested failure scenarios.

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

### Task C – Handle Nesting and Nulls

#### Objective

Transform nested and nullable API data into a structured analytical dataset with appropriate data types, explicit missing-value policies and a predictable analytical schema.

All transformations were implemented within the fetch module to preserve the existing reusable pipeline's validation, cleaning, feature engineering and summarisation functions.

#### JSON Normalisation

The GitHub REST API returns repository records containing nested dictionaries, lists, scalar values and explicit null values.

Nested dictionaries were flattened using:

```python
pd.json_normalize(data, sep=".")
```

The cached API response contained ten repository records. JSON normalisation produced a DataFrame containing ten rows and 109 columns.

Nested dictionary fields were converted into dotted column names, including `owner.login`, `license.spdx_id` and `permissions.admin`.

The `topics` column was identified as the only remaining column containing list or dictionary values in the sampled dataset.

#### Modular Data Preparation

Three dedicated preparation functions were implemented in `fetch.py`.

| Function | Responsibility |
|---|---|
| `prepare_topics()` | Convert repository topic lists into scalar text and numerical counts. |
| `prepare_nullable_metadata()` | Apply field-specific missing-value policies. |
| `prepare_analytical_dataset()` | Select analytical columns, enforce data types and validate numerical and datetime values. |

These functions are called sequentially by `fetch_dataset()` after JSON normalisation.

This modular design separates transformation responsibilities, improves maintainability and enables independent automated testing.

#### Handling Repository Topics

The original `topics` column contained lists of repository topic strings.

Two new columns were created:

- `topics_text`: A comma-separated string containing the repository topics.
- `topic_count`: An integer representing the number of recorded topics.

The original list column was removed after transformation.

Missing, null and empty topic lists were represented by an empty string and a topic count of zero. Malformed topic structures and lists containing non-string values were rejected with descriptive exceptions.

This approach preserves available topic information without creating multiple rows for the same repository.

| Repository | Topic count |
|---|---:|
| pandas | 6 |
| pandas-governance | 0 |
| pandas-msgpack | 3 |
| pandas-compat | 2 |
| pandas-release | 0 |
| pandas-blog | 0 |
| .github | 0 |
| pandas-user-surveys | 0 |
| pandas-dev-flaker | 5 |
| pandas-stubs | 0 |
| Total | 16 |

All ten repository records were preserved.

A count of zero represents the absence of recorded topics in the available response and does not necessarily establish that a repository has never had topics.

#### Handling Nullable Metadata

Missing values were handled according to the meaning and intended use of each field.

| Field | Transformation | Reason |
|---|---|---|
| `language` | Replace null and blank values with `Unknown`. | Preserve repositories in grouped summaries. |
| `description` | Replace missing values with an empty string. | Retain valid records without inventing descriptions. |
| `license.spdx_id` | Replace missing and blank values with `Unknown`. | Preserve uncertainty regarding licence information. |
| `homepage` | Preserve missing values and convert blank strings to missing values. | Avoid inventing website addresses. |
| Optional numerical fields | Preserve missing values using nullable integers. | Distinguish unknown numerical values from zero. |

The resulting missing-value counts were:

| Field | Before transformation | After transformation |
|---|---:|---:|
| language | 2 | 0 |
| description | 2 | 0 |
| license.spdx_id | 4 | 0 |
| homepage | 6 | 9 |

The number of missing homepage values increased from six to nine because three additional blank homepage strings were converted into explicit missing values.

This demonstrated that missing information may be represented by null values, empty strings or whitespace-only strings.

The transformation retained two repositories with unknown programming languages, two empty descriptions and four unknown licence identifiers.

#### Explicit Null Values

A key observation was that a dictionary's `get()` method with a default value does not replace an explicitly stored null value.

For example:

```python
record = {"language": None}

record.get("language", "Unknown")
```

The expression returns `None`, not `"Unknown"`.

Explicit missing-value handling was therefore implemented using Pandas operations such as `fillna()`, string trimming and replacement of blank strings.

#### Analytical Column Selection

The intermediate DataFrame contained 110 columns after the topics transformation.

A focused analytical schema containing 16 columns was defined. Redundant API URLs, permission flags, duplicate identifiers and unrelated metadata were excluded from the analytical dataset.

The original cached JSON response was preserved locally, allowing excluded information to be recovered while that cache remains available.

| Processing stage | Rows | Columns |
|---|---:|---:|
| JSON normalisation | 10 | 109 |
| Topics transformation | 10 | 110 |
| Final analytical dataset | 10 | 16 |

Analytical column selection removed 94 columns from the intermediate dataset, representing approximately an 85.45% reduction, without removing any repository records.

#### Final Analytical Schema

| Column | Data type | Purpose |
|---|---|---|
| name | string | Repository name |
| full_name | string | Complete repository identifier |
| description | string | Repository description |
| language | string | Programming language |
| owner.login | string | Repository owner |
| license.spdx_id | string | Licence identifier |
| homepage | string | Optional website address |
| stargazers_count | Int64 | Repository star count |
| forks_count | Int64 | Repository fork count |
| size | Int64 | Repository size in KB |
| open_issues_count | Int64 | Number of open issues |
| topics_text | string | Recorded repository topics |
| topic_count | int64 | Number of recorded topics |
| created_at | UTC datetime | Repository creation timestamp |
| updated_at | UTC datetime | Repository update timestamp |
| pushed_at | UTC datetime | Latest push timestamp |

The final analytical dataset contains eight string columns, four nullable integer columns, one standard integer column and three timezone-aware datetime columns.

No retained columns contained lists or dictionaries in the validated dataset.

#### Numerical Data-Type Conversion

Repository count and size columns were converted using `pd.to_numeric()` with `errors="raise"` and subsequently converted to Pandas nullable `Int64` data types.

Nullable integers were selected because they preserve missing numerical information without replacing it with zero.

Automated tests confirmed that numerical strings such as `"250"`, `"15"` and `"500"` were converted into the corresponding integer values.

Invalid numerical strings, fractional repository counts and negative values were rejected in the tested scenarios.

Repository size was validated separately because it is used as a denominator when calculating stars per KB. Zero and negative repository sizes were rejected using a consistent descriptive error message.

#### Datetime Conversion

Repository timestamps were converted from strings into timezone-aware datetime values using:

```python
pd.to_datetime(
    values,
    errors="raise",
    utc=True,
)
```

Standardising timestamps to UTC provides a consistent foundation for future temporal analysis.

In the development environment, the resulting timestamp data type was `datetime64[us, UTC]`.

Malformed datetime strings were rejected rather than silently converted into missing values.

#### Regression Testing Observation

During analytical dataset preparation, an existing automated test initially failed because negative repository sizes triggered the general negative-value validation before the dedicated repository size validation.

The invalid value was correctly rejected, but the resulting error message differed from the expected message.

The validation logic was corrected by handling repository size separately from other numerical counts.

Both zero and negative repository sizes now trigger the dedicated non-positive-size exception.

The existing automated test was retained without weakening its assertions.

#### Automated Testing

The permanent `test_fetch.py` test suite was extended with 18 additional automated tests.

| Test category | Tests passed |
|---|---:|
| HTTP requests and error handling | 12 |
| Cache management | 5 |
| JSON-to-DataFrame conversion | 7 |
| Topics transformation | 6 |
| Nullable metadata handling | 4 |
| Analytical dataset preparation | 8 |
| Total fetch and preparation tests | 42 |
| Original pipeline regression tests | 6 |
| Combined automated tests | 48 |

All 18 new Task C tests passed independently on 1 December 2026.

On 2 December 2026, all 42 fetch and preparation tests were successfully revalidated in 0.128 seconds using Python 3.14.4. All six original pipeline regression tests also passed.

The tests use simulated records, mocked HTTP responses and temporary cache files to support repeatable validation without requiring live API requests.

Run the complete fetch and preparation test suite using:

```bash
python -m unittest -v test_fetch
```

Run only the Task C preparation tests using:

```bash
python -m unittest -v \
test_fetch.TestPrepareTopics \
test_fetch.TestPrepareNullableMetadata \
test_fetch.TestPrepareAnalyticalDataset
```

Run the original pipeline regression tests using:

```bash
PIPELINE_PROFILE=penguins python test_pipeline.py
```

#### End-to-End Pipeline Validation

Both configuration profiles were executed successfully after the Task C transformations.

The GitHub pipeline retained all ten repository records, produced two derived features and generated summaries for three programming language groups.

| Language | Count | Mean stars in thousands | Mean stars per KB |
|---|---:|---:|---:|
| Jupyter Notebook | 1 | 0.01 | 0.06 |
| Python | 7 | 7.29 | 0.12 |
| Unknown | 2 | 0.02 | 0.72 |

The original penguins pipeline continued to process 344 input records, retain 342 cleaned records and produce three species groups.

Neither output summary changed as a result of the additional data preparation transformations.

No changes were required in `cleaning.py` or `features.py`.

#### Task C Outcome

The nested GitHub API response was successfully transformed into a focused analytical dataset containing ten rows and 16 columns.

Nested lists, nullable metadata, numerical data types and datetime values were handled explicitly, with comments explaining the transformation decisions.

All 48 automated tests passed, both pipeline profiles executed successfully, and backwards compatibility with the existing processing modules was preserved.
### Task E – Secure Configuration and Reproducibility

#### Objective

Prepare the reusable data pipeline for secure and reproducible execution by another developer without exposing credentials, private configuration files or raw cached API responses.

#### Environment Configuration

The pipeline supports configuration through environment variables using Python's `os.getenv()` function.

A safe `.env.example` template is provided in the repository root.

| Environment variable | Default value | Purpose |
|---|---|---|
| `PIPELINE_PROFILE` | `penguins` | Select the CSV-based or GitHub API-based pipeline profile. |
| `API_REFRESH` | `false` | Control whether the GitHub API response should be refreshed. |
| `GITHUB_TOKEN` | Empty | Reserved for future authenticated API support; not currently consumed by the pipeline. |

The application does not automatically load `.env` files.

Environment variables can be supplied directly through the terminal or loaded manually from a trusted local configuration file.

#### API Authentication Requirements

The selected GitHub REST API endpoint is:

`https://api.github.com/orgs/pandas-dev/repos`

This endpoint provides public repository information and does not require an API token for the current implementation.

On 2 December 2026, unauthenticated access was explicitly verified using a live HTTP request.

The request returned HTTP 200 without an Authorization header and reported an unauthenticated rate limit of 60 requests.

No personal access token is required to execute this project.

If authenticated API support is introduced in the future, a GitHub personal access token can be created through:

GitHub → Settings → Developer settings → Personal access tokens

Official documentation:

https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens

Any future authentication implementation should use appropriately restricted token permissions and retrieve credentials from protected environment variables rather than hard-coded values.

The current pipeline does not read or transmit the reserved `GITHUB_TOKEN` variable.

#### Environment-File Security

The repository's `.gitignore` excludes private environment files, virtual environments, private keys, Python cache files and raw API response caches.

The environment-file rules are:

```gitignore
.env
.env.*
!.env.example
```

The exception permits the safe configuration template to be committed while excluding private environment configuration.

The raw GitHub API cache remains excluded through:

```gitignore
projects/02-pipeline/cache/
```

Real credentials must never be inserted into `.env.example` or committed to source control.

#### Security Validation

Eleven automated Git exclusion checks were executed successfully.

The checks verified the exclusion of private environment files, virtual environment files, private keys, certificates and cached API responses.

The safe `.env.example` template was confirmed to be permitted by Git.

A manual tracked-file inventory and supplementary automated filename audit were conducted using `git ls-files`.

| Security check | Observed result |
|---|---|
| Git exclusion checks | 11 passed |
| Existing tracked files examined | 42 |
| Suspicious tracked filenames detected | 0 |
| Files considered for credential-pattern scanning | 43 |
| Text files scanned | 40 |
| Binary PNG files excluded from text scanning | 3 |
| Potential credential-pattern findings | 0 |
| Historically tracked sensitive filenames detected | 0 |

The content-based audit searched for common GitHub tokens, OpenAI API keys, AWS access keys, Google API keys, private-key headers and potentially hard-coded credentials.

Potential credential values were not displayed.

These supplementary security checks reduce the risk of accidental credential exposure but do not constitute an exhaustive security audit.

#### Dependency Management

The project dependencies are recorded in the root `requirements.txt`.

The following package versions were verified against the active development environment on 2 December 2026.

| Package | Verified version |
|---|---|
| Pandas | 3.0.6 |
| NumPy | 2.5.3 |
| Requests | 2.34.2 |
| Matplotlib | 3.11.2 |

Pandas, NumPy and Requests are directly used by the Session 8 pipeline.

Matplotlib is retained for the earlier data exploration project.

The development environment uses Python 3.14.4.

All four installed package versions matched their recorded requirements.

Running `python -m pip check` reported no broken requirements.

No additional dependencies were required for Task E.

#### Running the Project from a Clean Clone

The following instructions are intended for Linux, Ubuntu and Windows Subsystem for Linux using Bash.

Prerequisites:

- Git
- Python 3.14.4, or a compatible Python version supporting the recorded dependencies
- Python virtual environment support
- Internet connectivity for dependency installation and initial API retrieval

Clone the Session 8 feature branch:

```bash
git clone --branch feature/session8-api-fetch https://github.com/ClintonNjoku2020/ai-engineering-journey.git

cd ai-engineering-journey
```

Create and activate a virtual environment:

```bash
python3 -m venv venv

source venv/bin/activate
```

Install the recorded project dependencies:

```bash
python -m pip install --upgrade pip

python -m pip install -r requirements.txt

python -m pip check
```

#### Optional Local Environment Configuration

From the repository root, create a private local configuration file:

```bash
cp .env.example .env
```

Review the local configuration and load it into the current Bash session:

```bash
set -a
source .env
set +a
```

Only source environment files from trusted sources because Bash executes their contents.

The default configuration selects the penguins pipeline and disables forced API refresh.

The local `.env` file is ignored by Git.

No GitHub token is required.

#### Run the CSV Pipeline

Navigate to the reusable pipeline project:

```bash
cd projects/02-pipeline
```

Execute the penguins pipeline:

```bash
PIPELINE_PROFILE=penguins python pipeline.py
```

Inspect the output:

```bash
cat output/species_summary.csv
```

The validated penguins dataset contains 344 input records, of which 342 remain after cleaning.

The pipeline generates summary statistics for three penguin species.

#### Run the GitHub API Pipeline

Execute:

```bash
PIPELINE_PROFILE=github API_REFRESH=false python pipeline.py
```

On a clean clone, the local API cache does not exist. The pipeline therefore retrieves the configured public API response and creates a local cache automatically.

Inspect the generated summary:

```bash
cat output/github_summary.csv
```

The API response is cached locally at:

`cache/github_repos.json`

Because GitHub repository metadata can change over time, a newly retrieved dataset may produce different numerical summaries from those recorded during development.

#### Reuse the Existing API Cache

After a successful initial API retrieval, execute:

```bash
PIPELINE_PROFILE=github API_REFRESH=false python pipeline.py
```

A valid matching cache is reused without requiring another HTTP request.

If the cache is missing, corrupted or associated with different request parameters, the pipeline attempts to retrieve fresh data.

#### Force an API Refresh

To deliberately retrieve current repository information, execute:

```bash
PIPELINE_PROFILE=github API_REFRESH=true python pipeline.py
```

This bypasses the existing cache and retrieves a fresh API response.

Forced refresh should be used only when current API data is required.

#### Execute the Automated Tests

From `projects/02-pipeline`, run:

```bash
python -m unittest -v test_fetch
```

Run the original CSV pipeline regression tests:

```bash
PIPELINE_PROFILE=penguins python test_pipeline.py
```

The validated test suites contain:

| Test suite | Number of tests |
|---|---:|
| Fetch and data preparation | 42 |
| Original pipeline regression | 6 |
| Total | 48 |

The fetch tests use mocked HTTP responses, simulated records and temporary cache files. They do not depend on live GitHub API availability.

#### Environment Template Validation

The environment template was loaded in an isolated Bash subshell.

The observed configuration was:

| Configuration | Observed value |
|---|---|
| PIPELINE_PROFILE | penguins |
| API_REFRESH | false |
| GITHUB_TOKEN placeholder | Empty |
| Configured pipeline profile | penguins |
| Configured refresh flag | False |

The application correctly recognised the supplied environment variables without requiring automatic `.env` loading or an API token.

#### Key Learning Observation

One unexpected observation during this assignment was that an API field containing an explicit JSON null value does not behave like a missing dictionary key.

For example:

```python
record = {"language": None}

record.get("language", "Unknown")
```

The expression returns `None` rather than `"Unknown"`.

This demonstrated why API data preparation requires explicit null-handling policies instead of relying solely on dictionary default values.

The assignment also demonstrated the importance of distinguishing temporary network failures from permanent HTTP errors, respecting API rate limits and preserving cached responses for reproducible analytical processing.

#### Clean-Clone Reproducibility Validation

On 2 December 2026, the committed Session 8 application was cloned into an isolated temporary directory to verify reproducibility independently of the original development environment.

The tested Git commit was `0f86aa5`.

The temporary clone initially contained no private environment file, virtual environment or cached GitHub API response.

A fresh Python 3.14.4 virtual environment was created, and all dependencies recorded in the root `requirements.txt` were installed successfully.

Running `python -m pip check` reported no broken requirements.

| Validation activity | Observed result |
|---|---|
| Isolated Git clone | Successful |
| Fresh virtual environment | Successful |
| Installation of recorded dependencies | Successful |
| Dependency integrity check | No broken requirements |
| Fetch and preparation tests | 42/42 passed |
| Original pipeline regression tests | 6/6 passed |
| CSV pipeline execution | Successful |
| Initial API retrieval | HTTP 200 |
| Automatic cache creation | Successful |
| Subsequent cache reuse | Successful |

All 48 automated tests passed in the fresh environment.

The penguins pipeline successfully loaded 344 records, retained 342 records after cleaning and produced the same three species summaries as the original development environment.

The GitHub pipeline successfully retrieved ten repository records, transformed the response into a 16-column analytical dataset and generated summaries for three programming language groups.

#### Fresh API Data Observation

The newly retrieved API response produced the following summary:

| Language | Repository count | Mean stars in thousands | Mean stars per KB |
|---|---:|---:|---:|
| Jupyter Notebook | 1 | 0.01 | 0.06 |
| Python | 7 | 7.30 | 0.12 |
| Unknown | 2 | 0.02 | 0.72 |

The Python repository group's mean star count increased from 7.29 thousand in the original cached dataset to 7.30 thousand in the fresh response.

The difference is consistent with the dynamic nature of external API data.

This observation illustrates that reproducible processing does not necessarily produce identical numerical results when the external input data changes.

Reusing an unchanged cached response supports repeatable analysis, whereas retrieving fresh API data enables analysis of more current repository information.

The clean-clone test demonstrated that the application could be installed and executed successfully without relying on the original development environment or previously cached API data.

#### Virtual Environment Path Verification

During the clean-clone reproducibility test, Python 3.14.4 initially reported runtime warnings concerning unexpected values in `sys.prefix` and `sys.exec_prefix` when the virtual environment interpreter was invoked using a relative path containing parent-directory references.

The interpreter was subsequently invoked using its absolute path.

This resolved the virtual environment path warnings without requiring changes to the application or installed dependencies.

The fresh virtual environment was successfully verified, and all 42 fetch and preparation tests passed in 0.128 seconds. All six original pipeline regression tests also passed.

The final combined result was 48 successful automated tests with no virtual environment path warnings.


---

## Session 9 – Feature Engineering

Session 9 extends the reusable data pipeline with
deterministic feature engineering, categorical encoding,
data leakage assessment and numerical feature scaling
in preparation for supervised machine learning.

### Task B – The Encoding Mistake

#### Objective

The objective of this experiment is to demonstrate why
assigning arbitrary numerical values to nominal
categorical variables can introduce artificial
relationships that may mislead machine learning
algorithms.

#### Selected Nominal Variable

The `island` column in the Palmer Penguins dataset was
selected because its three categories have no inherent
numerical ordering.

The validated engineered dataset contains 342
observations and 15 columns.

| Island | Observations |
|---|---:|
| Biscoe | 167 |
| Dream | 124 |
| Torgersen | 51 |
| Total | 342 |

No missing island values were present in the dataset.

#### Experimental Implementation

The standalone `encoding_experiment.py` script compares
three representations of the same nominal variable:

- Incorrect numerical encoding using arbitrary values
  of 0, 1 and 2.
- An alternative numerical mapping to demonstrate the
  effect of arbitrary category reassignment.
- Correct full one-hot encoding using three independent
  binary indicator columns.

The deliberately incorrect numerical encoding is
isolated from the validated data pipeline and is used
exclusively for educational experimentation.

#### Side-by-Side Encoding Comparison

| Island | Incorrect numeric | Alternative numeric | island_Biscoe | island_Dream | island_Torgersen |
|---|---:|---:|---:|---:|---:|
| Biscoe | 0 | 1 | 1 | 0 | 0 |
| Dream | 1 | 2 | 0 | 1 | 0 |
| Torgersen | 2 | 0 | 0 | 0 | 1 |

All 342 observations were preserved in the comparison
dataset, which contains six columns and no missing
encoded values.

The one-hot representation exactly matches the
corresponding features generated by the validated
Session 9 feature engineering function.

#### Euclidean Distance Comparison

Pairwise Euclidean distances were calculated for each
encoding representation.

| Island pair | Original numeric | Alternative numeric | Full one-hot |
|---|---:|---:|---:|
| Biscoe – Dream | 1.0000 | 1.0000 | 1.4142 |
| Biscoe – Torgersen | 2.0000 | 1.0000 | 1.4142 |
| Dream – Torgersen | 1.0000 | 2.0000 | 1.4142 |

The original numerical mapping makes Biscoe and
Torgersen appear twice as distant as Biscoe and Dream.

Changing the numerical assignments alters two of the
three pairwise distances without changing the underlying
island observations.

In contrast, full, unweighted one-hot encoding produces
an equal Euclidean distance of approximately 1.4142
(square root of two) between every pair of distinct
categories.

#### Why Incorrect Numerical Encoding Is Problematic

The island column is a nominal categorical variable with
no inherent numerical ordering. Assigning Biscoe, Dream
and Torgersen the values 0, 1 and 2 introduces an
artificial ranking and unequal distances between
categories. The experiment demonstrated that these
relationships change when the arbitrary numerical
assignments are changed, despite the underlying data
remaining identical. Full one-hot encoding avoids
imposing these unsupported ordinal relationships by
representing each category independently. This is
particularly important for distance-based algorithms
such as K-Nearest Neighbours and K-Means clustering,
which use numerical distances to determine similarity
between observations.

#### Potential Impact on Machine Learning Algorithms

| Algorithm | Potential effect of incorrect numerical encoding |
|---|---|
| K-Nearest Neighbours | Artificial category distances may influence neighbour selection. |
| K-Means clustering | Arbitrary numerical distances may distort cluster assignments. |
| Linear regression | Numerical category codes may impose an unsupported linear trend. |
| Logistic regression | Numerical category codes may impose an artificial relationship in the linear predictor. |
| Decision trees | Numerical thresholds may impose arbitrary category groupings. |

The experiment demonstrates mathematical distortion
rather than a measured change in predictive accuracy.
No predictive model was trained as part of this task.

Numerical ordinal encoding remains appropriate for
variables with a genuine and meaningful ordering.

#### Running the Encoding Experiment

From the repository root, execute:

```bash
cd projects/02-pipeline

python encoding_experiment.py
```

The experiment uses the existing validated dataset:

```text
output/penguins_engineered.csv
```

If the engineered dataset needs to be regenerated,
execute:

```bash
PIPELINE_PROFILE=penguins python pipeline.py

python encoding_experiment.py
```

#### Experimental Validation

Eight assertions embedded within the experiment passed
successfully.

Ten additional independent validation checks also
confirmed the following:

| Validation activity | Observed result |
|---|---|
| Original DataFrame immutability | Passed |
| Deterministic encoding | Passed |
| Original numerical mapping | Passed |
| Alternative numerical mapping | Passed |
| One-hot schema consistency | Passed |
| Missing column rejection | Passed |
| Unsupported category rejection | Passed |
| Missing island value rejection | Passed |
| Numerical distance calculation | Passed |
| One-hot distance calculation | Passed |

All 18 experimental checks passed successfully.

These experimental checks are separate from the
existing 78 automated regression tests.

#### Dataset Integrity Verification

SHA-256 checksum verification confirmed that the
original engineered dataset remained unchanged
throughout the independent validation.

The experiment did not modify the existing pipeline
source files or introduce incorrectly encoded features
into the main analytical dataset.

#### Task B Outcome

Task B demonstrated that arbitrary numerical encoding
of nominal categories can introduce misleading
mathematical relationships.

The experiment confirmed that full one-hot encoding
preserves an equal-distance representation of distinct
island categories without imposing an artificial order.

The standalone experiment provides a reproducible
demonstration of the importance of selecting encoding
techniques that reflect the semantic meaning of the
underlying data.


### Task C – Data Leakage Audit

#### Objective

The objective of this audit is to assess whether each
dataset column contains information that would
legitimately be available before a prediction is made.

The audit distinguishes target leakage, temporal
leakage, preprocessing leakage, geographical shortcut
learning and feature redundancy.

#### Selected Prediction Problem

The proposed supervised machine learning problem is
multiclass penguin species classification.

The target variable is `species`, with three possible
outcomes: Adelie, Chinstrap and Gentoo.

The proposed application predicts a penguin's species
using information available before classification.

The following operational assumptions apply:

- Physical measurements are collected before prediction.
- Measurement collection does not require prior
  knowledge of the species classification.
- The island of observation is known before prediction.
- Recorded sex is suitable for prediction only if it
  is obtained independently of species identification.
- The actual species label is unavailable to the model
  when making a prediction.

The original data collection chronology cannot be
established from the CSV alone. These assumptions must
therefore be verified before real-world deployment.

#### Dataset Inventory

| Dataset characteristic | Observed value |
|---|---:|
| Original observations | 344 |
| Cleaned observations | 342 |
| Original columns | 7 |
| Engineered columns | 8 |
| Total audited columns | 15 |
| Target columns | 1 |
| Candidate predictor columns | 14 |
| Explicit identifier columns | 0 |
| Missing target values | 0 |

#### Formal Column-Level Leakage Audit

| Column | Availability classification | Justification | Modelling decision |
|---|---|---|---|
| species | Outcome; leakage if used as input | Actual species classification is the prediction target. | Target only. |
| island | Conditionally safe before outcome | Observation location may be known before prediction but is strongly associated with species. | Evaluate geographical shortcut risk. |
| bill_length_mm | Safe before outcome under stated assumptions | Direct physical measurement. | Include in baseline. |
| bill_depth_mm | Safe before outcome under stated assumptions | Direct physical measurement. | Include in baseline. |
| flipper_length_mm | Safe before outcome under stated assumptions | Direct physical measurement. | Include in baseline. |
| body_mass_g | Safe before outcome under stated assumptions | Direct physical measurement. | Include in baseline. |
| sex | Availability unverified; potential leakage | Independent availability before species identification has not been established. | Initially exclude. |
| mass_kg | Safe before outcome under stated assumptions | Deterministic conversion of body_mass_g. | Exclude redundant conversion. |
| mass_per_flipper | Safe before outcome under stated assumptions | Derived from body mass and flipper length. | Evaluate experimentally. |
| bill_ratio | Safe before outcome under stated assumptions | Derived from bill length and bill depth. | Evaluate experimentally. |
| is_male | Availability unverified; potential leakage | Inherits the availability limitations of the original sex column. | Initially exclude. |
| island_Biscoe | Conditionally safe before outcome | Deterministic indicator derived from island. | Evaluate geographical shortcut risk. |
| island_Dream | Conditionally safe before outcome | Deterministic indicator derived from island. | Evaluate geographical shortcut risk. |
| island_Torgersen | Conditionally safe before outcome | Deterministic indicator derived from island. | Evaluate geographical shortcut risk. |
| mass_band | Safe before outcome under stated assumptions | Derived from predefined body mass boundaries. | Evaluate experimentally. |

All 15 dataset columns were classified.

No explicit identifier-only columns were present.

The `species` column must never be included in the
predictor matrix. It is retained exclusively as the
supervised learning target.

#### Audit Classification Summary

| Classification | Column count |
|---|---:|
| Safe under stated assumptions | 8 |
| Conditionally safe location features | 4 |
| Availability unverified | 2 |
| Outcome; prohibited as predictor | 1 |
| Identifier only | 0 |
| Total | 15 |

No columns were omitted or classified more than once.

#### Geographical Shortcut Learning

The relationship between island and species was
investigated using a cross-tabulation.

| Island | Adelie | Chinstrap | Gentoo | Total |
|---|---:|---:|---:|---:|
| Biscoe | 44 | 0 | 123 | 167 |
| Dream | 56 | 68 | 0 | 124 |
| Torgersen | 51 | 0 | 0 | 51 |
| Total | 151 | 68 | 123 | 342 |

All Gentoo observations occurred on Biscoe.

All Chinstrap observations occurred on Dream.

All Torgersen observations belonged to the Adelie
species.

A descriptive classification rule that predicts the
majority species on each island would correctly
classify 242 of the 342 observations, corresponding
to an apparent accuracy of 70.76%.

Always predicting the overall majority class, Adelie,
would produce an apparent accuracy of 44.15%.

These figures were calculated from the complete
dataset and do not represent independently evaluated
model performance.

The findings demonstrate a substantial potential
geographical shortcut.

Island information is not automatically target
leakage if the location is legitimately known before
prediction. However, excessive reliance on location
may reduce generalisation to other geographical
settings or changing species distributions.

Future models should therefore be compared with and
without island-related features.

#### Sex Availability and Missingness

The relationship between recorded sex and species was
also investigated.

| Species | Female | Male | Unknown | Missing percentage |
|---|---:|---:|---:|---:|
| Adelie | 73 | 73 | 5 | 3.31% |
| Chinstrap | 34 | 34 | 0 | 0.00% |
| Gentoo | 58 | 61 | 4 | 3.25% |
| Total | 165 | 168 | 9 | 2.63% |

The binary `is_male` feature correctly preserves the
original sex information and all nine missing values.

The absence of missing sex values among Chinstrap
observations may reflect differences in the data
collection process.

This observation does not establish leakage by itself.

Because the independent availability of recorded sex
before species prediction has not been established,
both `sex` and `is_male` are initially excluded from
the proposed modelling feature sets.

#### Engineered Feature Provenance

Independent calculations verified all eight engineered
features against their original source columns.

| Engineered feature | Source columns | Transformation |
|---|---|---|
| mass_kg | body_mass_g | Divide by 1000 and round to two decimal places. |
| mass_per_flipper | body_mass_g, flipper_length_mm | Calculate mass-to-flipper ratio. |
| bill_ratio | bill_length_mm, bill_depth_mm | Calculate bill length-to-depth ratio. |
| is_male | sex | Fixed binary encoding with missing values preserved. |
| island_Biscoe | island | One-hot indicator for Biscoe. |
| island_Dream | island | One-hot indicator for Dream. |
| island_Torgersen | island | One-hot indicator for Torgersen. |
| mass_band | body_mass_g | Apply predefined body mass boundaries. |

None of the engineered feature calculations directly
uses the target variable.

This establishes computational independence from the
target column but does not establish the original
data collection chronology.

#### Feature Redundancy

Pearson correlation analysis identified several strong
relationships between numerical features.

| Feature pair | Pearson correlation |
|---|---:|
| body_mass_g and mass_kg | 0.999997 |
| body_mass_g and mass_per_flipper | 0.9616 |
| body_mass_g and flipper_length_mm | 0.8712 |
| flipper_length_mm and bill_ratio | 0.8050 |
| bill_length_mm and bill_ratio | 0.7803 |
| bill_depth_mm and bill_ratio | -0.7842 |

The body mass columns are almost perfectly correlated
because mass_kg is derived directly from body_mass_g.

Rounding the converted values explains the small
departure from a correlation of exactly 1.0.

Feature redundancy is not itself data leakage.

However, redundant features may contribute to
multicollinearity, unnecessary model complexity or
disproportionate weighting of related measurements.

The analytical dataset retains both mass
representations, but the proposed baseline model
uses only body_mass_g.

#### Proposed Future Modelling Feature Sets

Three progressively expanded feature sets were
constructed and structurally validated.

Model A – Conservative baseline:

- bill_length_mm
- bill_depth_mm
- flipper_length_mm
- body_mass_g

Model B – Engineered physical features:

- All Model A features.
- mass_per_flipper
- bill_ratio

Model C – Location-enhanced features:

- All Model B features.
- island_Biscoe
- island_Dream
- island_Torgersen

| Model | Predictor dimensions | Target dimensions | Missing predictors |
|---|---|---|---:|
| Model A | 342 x 4 | 342 | 0 |
| Model B | 342 x 6 | 342 | 0 |
| Model C | 342 x 9 | 342 | 0 |

The target variable was excluded from all three
predictor matrices.

These are proposed future experiments rather than
trained or evaluated predictive models.

#### Preprocessing Leakage Experiment

A controlled StandardScaler experiment was conducted
using body_mass_g and flipper_length_mm.

The dataset was partitioned using a stratified
80:20 train-test split with random_state=42.

| Species | Training | Test |
|---|---:|---:|
| Adelie | 121 | 30 |
| Chinstrap | 54 | 14 |
| Gentoo | 98 | 25 |
| Total | 273 | 69 |

Two preprocessing approaches were compared:

1. Incorrect: fit StandardScaler on all 342 observations.
2. Correct: fit StandardScaler exclusively on the
   273 training observations and transform both
   partitions using the learned parameters.

The following scaler parameters were observed.

| Feature | Full-data mean | Training mean | Full-data standard deviation | Training standard deviation |
|---|---:|---:|---:|---:|
| body_mass_g | 4201.754386 | 4209.798535 | 800.781229 | 798.618115 |
| flipper_length_mm | 200.915205 | 200.948718 | 14.041141 | 13.882458 |

The effect on identical transformed training
observations was measured.

| Feature | Mean absolute difference | Maximum absolute difference |
|---|---:|---:|
| body_mass_g | 0.010045 | 0.015152 |
| flipper_length_mm | 0.010293 | 0.025953 |

Training-only standardisation produced approximately
zero means and unit population standard deviations
for both training features.

The transformed test dataset did not have exactly
zero means or unit standard deviations, which is
expected when using training-derived parameters.

All nine preprocessing leakage checks passed.

#### Test-Data Contamination Experiment

A second controlled experiment modified a copy of the
test dataset in memory.

The copied body mass values were increased by
10000 grams, and copied flipper lengths were increased
by 100 millimetres.

The original training observations remained unchanged.

| Feature | Safe mean before | Safe mean after | Leaked mean before | Leaked mean after |
|---|---:|---:|---:|---:|
| body_mass_g | 4209.7985 | 4209.7985 | 4201.7544 | 6219.2982 |
| flipper_length_mm | 200.9487 | 200.9487 | 200.9152 | 221.0906 |

The training-only scaler retained identical means,
standard deviations and training transformations.

The full-data scaler was influenced by the artificial
changes to test observations.

All five contamination experiment checks passed.

This demonstrates that incorrectly fitted
preprocessing allows held-out observations to
influence the training representation.

The experiment demonstrates preprocessing contamination,
not a measured change in predictive accuracy.

No predictive model was trained.

#### Leakage Mitigation Policies

| Risk | Mitigation |
|---|---|
| Target leakage | Separate species into y and exclude it from X. |
| Temporal leakage | Use only information independently available before prediction. |
| Scaling leakage | Fit statistical scalers exclusively on training data. |
| Imputation leakage | Learn replacement values exclusively from training data. |
| Encoding leakage | Learn data-dependent category mappings from training data only. |
| Feature selection leakage | Perform data-driven feature selection within training or cross-validation folds. |
| Geographical shortcuts | Compare models with and without island features. |
| Unverified sex availability | Initially exclude sex and is_male. |
| Group leakage | Apply group-aware splitting if repeated individuals can be identified. |
| Evaluation leakage | Reserve independent held-out data for final evaluation. |
| Feature redundancy | Avoid unnecessary duplication of equivalent measurements. |

Future fitted preprocessing and model training should
be combined using Scikit-learn Pipeline and, where
appropriate, ColumnTransformer.

Deterministic row-level transformations do not require
statistical fitting, provided their definitions are
established independently of held-out evaluation data.

The fixed feature definitions should remain unchanged
during model evaluation.

#### Data-Type Restoration

Reloading the engineered CSV changes certain
pandas-specific data types.

The nullable Int64 representation of is_male is
inferred as float64 when the CSV is reloaded.

The ordered categorical mass_band feature is
inferred as a string.

This is expected because CSV files do not preserve
pandas-specific data-type metadata.

Explicit type restoration will be required when
preparing these features for future machine learning.

#### Audit Limitations

The original data collection chronology and the
availability of individual-level identifiers have
not been independently established.

The absence of overlapping row indices does not
prove the absence of repeated individual observations.

The complete dataset has already been explored
during feature engineering and leakage analysis.
Consequently, the illustrative test split used here
should not be treated as a pristine independent
evaluation dataset.

Future model assessment should use an appropriate
validation strategy and, where possible, genuinely
unseen observations.

#### Dataset and Project Integrity

SHA-256 checksum verification confirmed that the
engineered dataset remained unchanged throughout
the audit experiments.

The dependency integrity check reported no broken
requirements.

All 14 preprocessing and contamination experiment
checks passed successfully.

No pipeline source files or stored datasets were
modified during the analytical experiments.

#### Task C Outcome

The leakage audit classified all 15 dataset columns
and identified the information-availability conditions
required for safe model development.

The audit distinguished target leakage from
geographical shortcut learning, uncertain feature
availability and feature redundancy.

The controlled experiments demonstrated why statistical
preprocessing must be fitted exclusively on training
data.

These findings establish a documented foundation for
leakage-aware supervised machine learning in subsequent
sessions.
