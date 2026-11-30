
"""Fetch data from external APIs for the reusable pipeline."""

import json
import logging
import time
from pathlib import Path
import pandas as pd

import requests



logger = logging.getLogger(__name__)

MAX_RETRY_WAIT = 60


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

def fetch_dataset(
    url: str,
    cache_path: str | Path,
    params: dict | None = None,
    refresh: bool = False,
    retries: int = 3,
    timeout: int = 10,
) -> pd.DataFrame:
    """Fetch repository data and convert it into a DataFrame.

    Args:
        url: API endpoint.
        cache_path: Location of the cached JSON response.
        params: Optional HTTP query parameters.
        refresh: If True, bypass the existing cache.
        retries: Maximum number of request attempts.
        timeout: Request timeout in seconds.

    Returns:
        A Pandas DataFrame containing flattened repository data.

    Raises:
        ValueError: If the response is empty or has an
            unexpected structure.
    """
    logger.info("Starting API dataset preparation")

    # Step 1: Retrieve JSON from the cache or external API.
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

    # Step 3: Confirm every record is a dictionary.
    if not all(isinstance(record, dict) for record in data):
        raise ValueError(
            "Every API record must be a dictionary."
        )

    # Step 4: Flatten nested JSON into tabular columns.
    df = pd.json_normalize(data, sep=".")

    # Step 5: Ensure normalisation produced usable columns.
    if df.empty:
        raise ValueError(
            "API response produced an empty DataFrame."
        )

    # Step 6: Prepare the grouping column.
    # Missing languages must not disappear from grouped summaries.
    if "language" in df.columns:
        missing_languages = df["language"].isna().sum()

        df["language"] = df["language"].fillna("Unknown")

        logger.info(
            "Replaced %d missing language values with Unknown",
            missing_languages,
        )

    # Step 7: Validate the repository size denominator.
    # Zero or negative sizes cannot be used for stars-per-KB.
    if "size" in df.columns:
        sizes = pd.to_numeric(df["size"], errors="raise")

        invalid_sizes = (sizes <= 0).sum()

        if invalid_sizes > 0:
            raise ValueError(
                f"API dataset contains {invalid_sizes} "
                "repositories with non-positive sizes."
            )

        logger.info(
            "Repository size denominator validation passed"
        )

    logger.info(
        "API dataset prepared: %d rows and %d columns",
        df.shape[0],
        df.shape[1],
    )

    return df
