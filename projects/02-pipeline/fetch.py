
"""Fetch data from external APIs for the reusable pipeline."""

import json
import logging
import time
from pathlib import Path
import pandas as pd

import requests



logger = logging.getLogger(__name__)

MAX_RETRY_WAIT = 60

# Columns retained for GitHub repository analysis.
GITHUB_ANALYTICAL_COLUMNS = [
    "name",
    "full_name",
    "description",
    "language",
    "owner.login",
    "license.spdx_id",
    "homepage",
    "stargazers_count",
    "forks_count",
    "size",
    "open_issues_count",
    "topics_text",
    "topic_count",
    "created_at",
    "updated_at",
    "pushed_at",
]


# Essential columns required by the existing pipeline.
GITHUB_REQUIRED_COLUMNS = [
    "name",
    "language",
    "stargazers_count",
    "size",
]


# Repository metrics that must contain integer values.
GITHUB_NUMERIC_COLUMNS = [
    "stargazers_count",
    "forks_count",
    "size",
    "open_issues_count",
]


# Repository timestamps returned as strings by the API.
GITHUB_DATETIME_COLUMNS = [
    "created_at",
    "updated_at",
    "pushed_at",
]


def calculate_retry_delay(
    response: requests.Response | None,
    attempt: int,
) -> float:
    """Calculate a retry delay using backoff and API headers."""

    # Default exponential backoff.
    delay = float(2 ** attempt)

    if response is None:
        return delay

    # Respect a server-provided Retry-After delay.
    retry_after = response.headers.get("Retry-After")

    if retry_after is not None:
        try:
            delay = max(delay, float(retry_after))
        except ValueError:
            logger.warning(
                "Unsupported Retry-After value: %s",
                retry_after,
            )

            # Stop rather than risk retrying too early.
            raise RuntimeError(
                "Unsupported Retry-After header. Retry later."
            ) from None

    # Respect GitHub's primary rate-limit reset time.
    remaining = response.headers.get(
        "X-RateLimit-Remaining"
    )

    reset = response.headers.get(
        "X-RateLimit-Reset"
    )

    if remaining == "0" and reset:
        try:
            reset_delay = float(reset) - time.time() + 1
            delay = max(delay, reset_delay)

        except ValueError:
            logger.warning(
                "Invalid rate-limit reset header: %s",
                reset,
            )
            raise RuntimeError(
                "Invalid rate-limit reset time. Retry later."
            ) from None

    # If no usable waiting instruction is provided,
    # apply a conservative minimum rate-limit delay.
    if response.status_code in (403, 429):
        if retry_after is None:
            if remaining != "0" or not reset:
                delay = max(delay, 60.0)

    return delay

def fetch_json(
    url: str,
    params: dict | None = None,
    retries: int = 3,
    timeout: int = 10,
) -> dict | list:
    """Fetch JSON with timeout, retries and rate-limit handling."""

    if retries < 1:
        raise ValueError("retries must be at least 1.")

    if timeout <= 0:
        raise ValueError("timeout must be greater than zero.")

    last_error = None

    for attempt in range(1, retries + 1):

        response = None

        logger.info(
            "Fetching data: attempt %d of %d",
            attempt,
            retries,
        )

        try:
            response = requests.get(
                url,
                params=params,
                timeout=timeout,
            )

            logger.info(
                "HTTP status code: %d",
                response.status_code,
            )

            logger.info(
                "Rate limit remaining: %s",
                response.headers.get(
                    "X-RateLimit-Remaining", "unknown"
                ),
            )

            response.raise_for_status()

        except requests.exceptions.Timeout as error:
            last_error = error

            logger.warning(
                "Request timed out on attempt %d of %d",
                attempt,
                retries,
            )

        except requests.exceptions.ConnectionError as error:
            last_error = error

            logger.warning(
                "Connection error on attempt %d of %d",
                attempt,
                retries,
            )

        except requests.exceptions.HTTPError as error:
            last_error = error

            response = error.response

            if response is None:
                raise

            status = response.status_code

            # Distinguish rate limiting from permission errors.
            rate_limited = (
                status == 429
                or (
                    status == 403
                    and (
                        response.headers.get(
                            "X-RateLimit-Remaining"
                        ) == "0"
                        or "Retry-After" in response.headers
                        or "rate limit" in response.text.lower()
                    )
                )
            )

            if rate_limited:
                logger.warning(
                    "API rate limit encountered: HTTP %d",
                    status,
                )

            elif 500 <= status < 600:
                logger.warning(
                    "Server error %d on attempt %d of %d",
                    status,
                    attempt,
                    retries,
                )

            else:
                logger.error(
                    "Non-retryable HTTP error: %d",
                    status,
                )

                raise

        else:
            try:
                data = response.json()

            except ValueError as error:
                raise ValueError(
                    "API response contains invalid JSON."
                ) from error

            if not isinstance(data, (dict, list)):
                raise ValueError(
                    "Expected a JSON dictionary or list."
                )

            logger.info(
                "JSON response fetched successfully"
            )

            return data

        # Retry only if another attempt remains.
        if attempt < retries:

            wait = calculate_retry_delay(
                response,
                attempt,
            )

            # Do not retry prematurely when the required
            # waiting period exceeds the configured maximum.
            if wait > MAX_RETRY_WAIT:
                raise RuntimeError(
                    f"API requires a retry delay of "
                    f"{wait:.0f} seconds, exceeding the "
                    f"maximum of {MAX_RETRY_WAIT} seconds. "
                    "Try again later."
                ) from last_error

            logger.warning(
                "Waiting %.1f seconds before retrying",
                wait,
            )

            time.sleep(wait)

    raise RuntimeError(
        f"Failed to fetch {url} after {retries} attempts."
    ) from last_error


def fetch_with_cache(
    url: str,
    cache_path: str | Path,
    params: dict | None = None,
    refresh: bool = False,
    retries: int = 3,
    timeout: int = 10,
) -> dict | list:
    """Fetch JSON and reuse a matching local cached response.

    Args:
        url: API endpoint.
        cache_path: Location of the cached JSON file.
        params: Optional HTTP query parameters.
        refresh: If True, fetch fresh data from the API.
        retries: Maximum number of request attempts.
        timeout: Request timeout in seconds.

    Returns:
        Parsed JSON from the cache or the API.
    """
    cache = Path(cache_path)

    # Record the request identity to prevent reusing data
    # cached for a different URL or query parameters.
    request_identity = {
        "url": url,
        "params": params or {},
    }

    # Step 1: Reuse a valid matching cache.
    if cache.exists() and not refresh:
        try:
            cached = json.loads(
                cache.read_text(encoding="utf-8")
            )

            if (
                isinstance(cached, dict)
                and cached.get("request") == request_identity
                and isinstance(cached.get("data"), (dict, list))
            ):
                logger.info(
                    "Using cached response from %s",
                    cache,
                )

                return cached["data"]

            logger.warning(
                "Cache does not match the current request."
            )

        except (OSError, ValueError):
            logger.warning(
                "Cache could not be read. Fetching fresh data."
            )

    # Step 2: Fetch fresh data when needed.
    logger.info("Fetching fresh data from the API")

    data = fetch_json(
        url,
        params=params,
        retries=retries,
        timeout=timeout,
    )

    # Step 3: Create the cache directory if necessary.
    cache.parent.mkdir(parents=True, exist_ok=True)

    # Step 4: Store the response and request metadata.
    payload = {
        "request": request_identity,
        "data": data,
    }

    # Write to a temporary file before replacing the cache.
    # This protects an existing cache from incomplete writes.
    temporary_cache = cache.with_suffix(
        cache.suffix + ".tmp"
    )

    temporary_cache.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )

    temporary_cache.replace(cache)

    logger.info("Cached response to %s", cache)

    return data

def prepare_topics(df: pd.DataFrame) -> pd.DataFrame:
    """Convert repository topic lists into scalar columns."""

    result = df.copy()

    # Some API responses may omit the topics field.
    # Treat missing topic metadata as an empty topic list.
    if "topics" not in result.columns:
        result["topics"] = [[] for _ in range(len(result))]

    def normalise_topics(value):
        """Return a valid list of topic strings."""

        # An explicit null or missing value represents
        # the absence of available topic information.
        if value is None or value is pd.NA:
            return []

        if isinstance(value, list):

            if not all(
                isinstance(topic, str)
                for topic in value
            ):
                raise ValueError(
                    "Repository topics must contain strings."
                )

            return value

        # Handle NaN values introduced by JSON normalisation.
        if pd.api.types.is_scalar(value) and pd.isna(value):
            return []

        # Reject unexpected structures instead of silently
        # converting invalid data into misleading results.
        raise ValueError(
            "Repository topics must be a list or null."
        )

    topics = result["topics"].map(normalise_topics)

    # Joining the list preserves topic information while
    # retaining exactly one row per repository.
    result["topics_text"] = (
        topics.map(lambda values: ", ".join(values))
        .astype("string")
    )

    # Topic count creates a numerical feature that can
    # be used in future exploratory analysis.
    result["topic_count"] = topics.map(len).astype("int64")

    # The original list is redundant after transformation.
    result = result.drop(columns=["topics"])

    logger.info(
        "Transformed repository topics into text and counts"
    )

    return result

def prepare_nullable_metadata(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Handle nullable repository metadata explicitly."""

    result = df.copy()

    # Programming language is used for grouping.
    # Retain repositories with an unknown language.
    if "language" in result.columns:

        result["language"] = (
            result["language"]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("Unknown")
        )

    # A missing description does not justify deleting
    # an otherwise valid repository record.
    if "description" not in result.columns:
        result["description"] = ""

    result["description"] = (
        result["description"]
        .astype("string")
        .fillna("")
    )

    # Missing licence information does not prove that
    # a repository has no licence. Label it Unknown.
    if "license.spdx_id" not in result.columns:
        result["license.spdx_id"] = "Unknown"

    result["license.spdx_id"] = (
        result["license.spdx_id"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Unknown")
    )

    # Preserve missing homepage values rather than
    # inventing website addresses.
    if "homepage" in result.columns:

        result["homepage"] = (
            result["homepage"]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    logger.info(
        "Applied explicit null-handling policies "
        "to repository metadata"
    )

    return result

def prepare_analytical_dataset(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Select relevant columns and enforce analytical types."""

    result = df.copy()

    # Required fields must not be silently created because
    # the downstream pipeline depends on their presence.
    missing_columns = [
        column
        for column in GITHUB_REQUIRED_COLUMNS
        if column not in result.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required API columns: {missing_columns}"
        )

    # Optional metadata may be absent from an API response.
    # Preserve missing information instead of inventing values.
    for column in GITHUB_ANALYTICAL_COLUMNS:

        if column not in result.columns:
            result[column] = pd.NA

    # Retain a predictable analytical schema and discard
    # metadata that is not required for repository analysis.
    result = result[GITHUB_ANALYTICAL_COLUMNS].copy()

    # Repository counts and sizes should contain integers.
    # Nullable Int64 preserves missing numerical values
    # without incorrectly replacing them with zero.
    for column in GITHUB_NUMERIC_COLUMNS:

        try:
            numeric_values = pd.to_numeric(
                result[column],
                errors="raise",
            )

            result[column] = numeric_values.astype("Int64")

        except (ValueError, TypeError, OverflowError) as error:

            raise ValueError(
                f"API column '{column}' must contain "
                "valid integer values."
            ) from error

        # Negative repository counts are invalid.
        # Repository size is validated separately because
        # it must be strictly positive for ratio calculations.
        if column != "size":

            negative_count = (
                result[column] < 0
            ).sum()

            if negative_count > 0:
                raise ValueError(
                    f"API column '{column}' contains "
                    f"{negative_count} negative values."
                )


    # Repository size is used as a ratio denominator.
    # Reject zero sizes instead of inventing replacements.
    invalid_sizes = (
        result["size"] <= 0
    ).sum()

    if invalid_sizes > 0:
        raise ValueError(
            f"API dataset contains {invalid_sizes} "
            "repositories with non-positive sizes."
        )

    # Convert API timestamp strings into timezone-aware
    # datetime values for future temporal analysis.
    for column in GITHUB_DATETIME_COLUMNS:

        try:
            result[column] = pd.to_datetime(
                result[column],
                errors="raise",
                utc=True,
            )

        except (ValueError, TypeError) as error:

            raise ValueError(
                f"API column '{column}' contains "
                "invalid datetime values."
            ) from error

    # Validate that retained fields contain scalar values.
    # Unexpected lists or dictionaries should not enter
    # the analytical dataset.
    for column in result.columns:

        contains_complex_values = result[column].map(
            lambda value: isinstance(value, (list, dict))
        ).any()

        if contains_complex_values:
            raise ValueError(
                f"API column '{column}' contains "
                "unexpected nested values."
            )

    # Explicitly standardise the retained text columns.
    text_columns = [
        "name",
        "full_name",
        "description",
        "language",
        "owner.login",
        "license.spdx_id",
        "homepage",
        "topics_text",
    ]

    for column in text_columns:

        result[column] = result[column].astype("string")

    logger.info(
        "Selected %d analytical columns from %d columns",
        result.shape[1],
        df.shape[1],
    )

    logger.info(
        "Numerical and datetime data types validated"
    )

    return result

def fetch_dataset(
    url: str,
    cache_path: str | Path,
    params: dict | None = None,
    refresh: bool = False,
    retries: int = 3,
    timeout: int = 10,
) -> pd.DataFrame:
    """Fetch and prepare GitHub repository data."""

    logger.info("Starting API dataset preparation")

    # Step 1: Retrieve cached or live API data.
    data = fetch_with_cache(
        url=url,
        cache_path=cache_path,
        params=params,
        refresh=refresh,
        retries=retries,
        timeout=timeout,
    )

    # Step 2: Validate the top-level JSON structure.
    if not isinstance(data, list):
        raise ValueError(
            "Expected API response to be a list of records."
        )

    if not data:
        raise ValueError(
            "API response contains no records."
        )

    # Step 3: Ensure every record is a dictionary.
    if not all(
        isinstance(record, dict)
        for record in data
    ):
        raise ValueError(
            "Every API record must be a dictionary."
        )

    # Step 4: Flatten nested dictionaries while
    # preserving one row per repository.
    df = pd.json_normalize(data, sep=".")

    if df.empty:
        raise ValueError(
            "API response produced an empty DataFrame."
        )

    logger.info(
        "Normalised JSON into %d rows and %d columns",
        df.shape[0],
        df.shape[1],
    )

    # Step 5: Convert nested topic lists into scalar values.
    df = prepare_topics(df)

    # Step 6: Apply field-specific missing-value policies.
    df = prepare_nullable_metadata(df)

    # Step 7: Select analytical columns and enforce types.
    df = prepare_analytical_dataset(df)

    logger.info(
        "API dataset prepared: %d rows and %d columns",
        df.shape[0],
        df.shape[1],
    )

    return df
