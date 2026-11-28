
"""Session 8 Task A: Explore the GitHub REST API."""

import json

import requests


URL = "https://api.github.com/orgs/pandas-dev/repos"

PARAMS = {
    "per_page": 10,
    "page": 1,
}


def explore_api():
    """Make a single API request and inspect the JSON response."""

    print("=== GitHub API Exploration ===")

    # 1. Make a single HTTP GET request with a timeout.
    response = requests.get(
        URL,
        params=PARAMS,
        timeout=10,
    )

    # 2. Inspect the HTTP status code and rate limit headers.
    print("\n--- HTTP Response ---")
    print("Request URL:", response.url)
    print("Status code:", response.status_code)

    print("\n--- Rate Limit Headers ---")

    for header in [
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Used",
        "X-RateLimit-Reset",
    ]:
        print(f"{header}: {response.headers.get(header)}")

    # Check for HTTP errors before processing the JSON.
    response.raise_for_status()

    # 3. Convert the JSON response into Python objects.
    data = response.json()

    print("\n--- Response Structure ---")
    print("Top-level type:", type(data).__name__)
    print("Number of records:", len(data))

    # Confirm that the response contains repository records.
    if not isinstance(data, list) or not data:
        raise ValueError("Expected a non-empty list of repositories.")

    record = data[0]

    # 4. Print the keys of the first repository record.
    print("\n--- Repository Record Keys ---")

    for key in record.keys():
        print(key)

    # 5. Print one complete repository record.
    print("\n--- First Full Repository Record ---")
    print(json.dumps(record, indent=2))

    # 6. Inspect field types across all repository records.
    print("\n--- Field Types Across All Records ---")

    field_types = {}

    for repo in data:
        for key, value in repo.items():
            field_types.setdefault(key, set()).add(
                type(value).__name__
            )

    for key, types in sorted(field_types.items()):
        print(f"{key}: {', '.join(sorted(types))}")

    # 7. Identify all nested dictionary fields.
    print("\n--- Nested Dictionary Fields ---")

    for key, types in sorted(field_types.items()):
        if "dict" in types:
            print(key)

    # 8. Identify all list fields.
    print("\n--- List Fields ---")

    for key, types in sorted(field_types.items()):
        if "list" in types:
            print(key)

    # 9. Identify null values across the dataset.
    print("\n--- Fields Containing Null Values ---")

    all_fields = sorted(field_types)

    for key in all_fields:
        null_count = sum(
            key in repo and repo[key] is None
            for repo in data
        )

        if null_count > 0:
            print(f"{key}: {null_count}/{len(data)} null values")

    # 10. Identify fields missing from any repository record.
    print("\n--- Missing Fields ---")

    missing_found = False

    for key in all_fields:
        missing_count = sum(key not in repo for repo in data)

        if missing_count > 0:
            print(f"{key}: missing in {missing_count} records")
            missing_found = True

    if not missing_found:
        print("No missing top-level fields.")

    # 11. Summarise the repository records.
    print("\n--- Repository Summary ---")

    for repo in data:
        print(
            f"Name: {repo.get('name')} | "
            f"Language: {repo.get('language') or 'unknown'} | "
            f"Stars: {repo.get('stargazers_count')} | "
            f"Forks: {repo.get('forks_count')} | "
            f"Topics: {len(repo.get('topics') or [])}"
        )

    print("\nAPI exploration completed successfully.")


if __name__ == "__main__":
    explore_api()
