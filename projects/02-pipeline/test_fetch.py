
"""Automated tests for the Session 8 API fetch module."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
import requests

from fetch import (
    fetch_json,
    fetch_with_cache,
    fetch_dataset,
)


TEST_URL = "https://api.github.com/test"

TEST_PARAMS = {
    "per_page": 10,
    "page": 1,
}


# Simulated repository records for repeatable tests.
SAMPLE_RECORDS = [
    {
        "name": "repository-one",
        "language": "Python",
        "stargazers_count": 100,
        "size": 50,
        "owner": {"login": "test-owner"},
        "topics": ["python", "data-science"],
    },
    {
        "name": "repository-two",
        "language": None,
        "stargazers_count": 20,
        "size": 10,
        "owner": {"login": "test-owner"},
        "topics": [],
    },
]


def make_response(status_code, data, headers=None):
    """Create a simulated HTTP response."""

    response = requests.Response()

    response.status_code = status_code
    response.url = TEST_URL
    response.encoding = "utf-8"

    response._content = json.dumps(data).encode("utf-8")

    if headers:
        response.headers.update(headers)

    return response


class TestFetchJson(unittest.TestCase):
    """Test HTTP requests, retries and error handling."""

    def test_successful_request(self):
        response = make_response(200, SAMPLE_RECORDS)

        with patch(
            "fetch.requests.get",
            return_value=response,
        ) as mock_get:

            result = fetch_json(
                TEST_URL,
                params=TEST_PARAMS,
                timeout=10,
            )

            self.assertEqual(result, SAMPLE_RECORDS)

            mock_get.assert_called_once_with(
                TEST_URL,
                params=TEST_PARAMS,
                timeout=10,
            )

    def test_http_404_not_retried(self):
        response = make_response(
            404,
            {"message": "Not Found"},
        )

        with patch(
            "fetch.requests.get",
            return_value=response,
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with self.assertRaises(
                    requests.exceptions.HTTPError
                ) as context:

                    fetch_json(TEST_URL)

                self.assertEqual(
                    context.exception.response.status_code,
                    404,
                )

                mock_get.assert_called_once()
                mock_sleep.assert_not_called()

    def test_http_401_not_retried(self):
        response = make_response(
            401,
            {"message": "Unauthorized"},
        )

        with patch(
            "fetch.requests.get",
            return_value=response,
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with self.assertRaises(
                    requests.exceptions.HTTPError
                ):
                    fetch_json(TEST_URL)

                mock_get.assert_called_once()
                mock_sleep.assert_not_called()

    def test_connection_error_retries(self):
        with patch(
            "fetch.requests.get",
            side_effect=requests.exceptions.ConnectionError(
                "Simulated connection failure"
            ),
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with self.assertRaises(RuntimeError):
                    fetch_json(TEST_URL, retries=3)

                self.assertEqual(mock_get.call_count, 3)

                delays = [
                    call.args[0]
                    for call in mock_sleep.call_args_list
                ]

                self.assertEqual(delays, [2, 4])

    def test_timeout_retries(self):
        with patch(
            "fetch.requests.get",
            side_effect=requests.exceptions.Timeout(
                "Simulated timeout"
            ),
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with self.assertRaises(RuntimeError):
                    fetch_json(TEST_URL, retries=3)

                self.assertEqual(mock_get.call_count, 3)

                delays = [
                    call.args[0]
                    for call in mock_sleep.call_args_list
                ]

                self.assertEqual(delays, [2, 4])

    def test_server_error_then_success(self):
        failure = make_response(
            503,
            {"message": "Service unavailable"},
        )

        success = make_response(200, SAMPLE_RECORDS)

        with patch(
            "fetch.requests.get",
            side_effect=[failure, success],
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                result = fetch_json(TEST_URL)

                self.assertEqual(result, SAMPLE_RECORDS)
                self.assertEqual(mock_get.call_count, 2)

                mock_sleep.assert_called_once_with(2.0)

    def test_http_429_retry_after(self):
        failure = make_response(
            429,
            {"message": "Too many requests"},
            {"Retry-After": "5"},
        )

        success = make_response(200, SAMPLE_RECORDS)

        with patch(
            "fetch.requests.get",
            side_effect=[failure, success],
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                result = fetch_json(TEST_URL)

                self.assertEqual(result, SAMPLE_RECORDS)
                self.assertEqual(mock_get.call_count, 2)

                mock_sleep.assert_called_once_with(5.0)

    def test_http_403_rate_limit_reset(self):
        failure = make_response(
            403,
            {"message": "API rate limit exceeded"},
            {
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "1010",
            },
        )

        success = make_response(200, SAMPLE_RECORDS)

        with patch(
            "fetch.requests.get",
            side_effect=[failure, success],
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with patch(
                    "fetch.time.time",
                    return_value=1000,
                ):

                    result = fetch_json(TEST_URL)

                self.assertEqual(result, SAMPLE_RECORDS)
                self.assertEqual(mock_get.call_count, 2)

                mock_sleep.assert_called_once_with(11.0)

    def test_http_403_permission_error(self):
        response = make_response(
            403,
            {"message": "Forbidden"},
            {"X-RateLimit-Remaining": "50"},
        )

        with patch(
            "fetch.requests.get",
            return_value=response,
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with self.assertRaises(
                    requests.exceptions.HTTPError
                ):
                    fetch_json(TEST_URL)

                mock_get.assert_called_once()
                mock_sleep.assert_not_called()

    def test_rate_limit_missing_reset_header(self):
        failure = make_response(
            403,
            {"message": "API rate limit exceeded"},
            {"X-RateLimit-Remaining": "0"},
        )

        success = make_response(200, SAMPLE_RECORDS)

        with patch(
            "fetch.requests.get",
            side_effect=[failure, success],
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                result = fetch_json(TEST_URL)

                self.assertEqual(result, SAMPLE_RECORDS)
                self.assertEqual(mock_get.call_count, 2)

                mock_sleep.assert_called_once_with(60.0)

    def test_excessive_retry_delay(self):
        response = make_response(
            429,
            {"message": "Too many requests"},
            {"Retry-After": "3600"},
        )

        with patch(
            "fetch.requests.get",
            return_value=response,
        ) as mock_get:

            with patch("fetch.time.sleep") as mock_sleep:

                with self.assertRaisesRegex(
                    RuntimeError,
                    "exceeding the maximum",
                ):
                    fetch_json(TEST_URL)

                mock_get.assert_called_once()
                mock_sleep.assert_not_called()

    def test_invalid_json(self):
        response = make_response(200, {})

        response._content = b"Invalid JSON response"

        with patch(
            "fetch.requests.get",
            return_value=response,
        ) as mock_get:

            with self.assertRaisesRegex(
                ValueError,
                "invalid JSON",
            ):
                fetch_json(TEST_URL)

            mock_get.assert_called_once()


class TestFetchWithCache(unittest.TestCase):
    """Test local JSON caching and refresh behaviour."""

    def setUp(self):
        self.directory = TemporaryDirectory()

        self.addCleanup(self.directory.cleanup)

        self.cache_path = (
            Path(self.directory.name) / "test_cache.json"
        )

    def create_cache(self):
        with patch(
            "fetch.fetch_json",
            return_value=SAMPLE_RECORDS,
        ):

            return fetch_with_cache(
                TEST_URL,
                self.cache_path,
                params=TEST_PARAMS,
            )

    def test_cache_creation(self):
        result = self.create_cache()

        self.assertEqual(result, SAMPLE_RECORDS)
        self.assertTrue(self.cache_path.exists())

        cached = json.loads(
            self.cache_path.read_text(encoding="utf-8")
        )

        self.assertEqual(cached["data"], SAMPLE_RECORDS)

    def test_cache_reuse(self):
        self.create_cache()

        with patch(
            "fetch.fetch_json",
            side_effect=AssertionError(
                "Unexpected API request"
            ),
        ) as mock_fetch:

            result = fetch_with_cache(
                TEST_URL,
                self.cache_path,
                params=TEST_PARAMS,
            )

            self.assertEqual(result, SAMPLE_RECORDS)

            mock_fetch.assert_not_called()

    def test_forced_refresh(self):
        self.create_cache()

        fresh_data = [{"name": "updated-repository"}]

        with patch(
            "fetch.fetch_json",
            return_value=fresh_data,
        ) as mock_fetch:

            result = fetch_with_cache(
                TEST_URL,
                self.cache_path,
                params=TEST_PARAMS,
                refresh=True,
            )

            self.assertEqual(result, fresh_data)

            mock_fetch.assert_called_once()

        cached = json.loads(
            self.cache_path.read_text(encoding="utf-8")
        )

        self.assertEqual(cached["data"], fresh_data)

    def test_changed_parameters(self):
        self.create_cache()

        page_two = [{"name": "page-two-repository"}]

        with patch(
            "fetch.fetch_json",
            return_value=page_two,
        ) as mock_fetch:

            result = fetch_with_cache(
                TEST_URL,
                self.cache_path,
                params={"per_page": 10, "page": 2},
            )

            self.assertEqual(result, page_two)

            mock_fetch.assert_called_once()

    def test_corrupted_cache_recovery(self):
        self.cache_path.write_text(
            "Invalid JSON",
            encoding="utf-8",
        )

        with patch(
            "fetch.fetch_json",
            return_value=SAMPLE_RECORDS,
        ) as mock_fetch:

            result = fetch_with_cache(
                TEST_URL,
                self.cache_path,
                params=TEST_PARAMS,
            )

            self.assertEqual(result, SAMPLE_RECORDS)

            mock_fetch.assert_called_once()

        cached = json.loads(
            self.cache_path.read_text(encoding="utf-8")
        )

        self.assertEqual(cached["data"], SAMPLE_RECORDS)


class TestFetchDataset(unittest.TestCase):
    """Test JSON normalisation and dataset validation."""

    def get_dataset(self, data):
        with patch(
            "fetch.fetch_with_cache",
            return_value=data,
        ):

            return fetch_dataset(
                TEST_URL,
                "unused-cache.json",
            )

    def test_json_normalisation(self):
        df = self.get_dataset(SAMPLE_RECORDS)

        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 2)

        self.assertIn("owner.login", df.columns)

        self.assertEqual(
            df.iloc[0]["owner.login"],
            "test-owner",
        )

    def test_missing_language_handling(self):
        df = self.get_dataset(SAMPLE_RECORDS)

        self.assertEqual(df["language"].isna().sum(), 0)

        self.assertEqual(
            df.iloc[1]["language"],
            "Unknown",
        )

    def test_non_positive_repository_size(self):
        for size in [0, -10]:

            with self.subTest(size=size):

                records = [
                    {
                        "name": "invalid-repository",
                        "language": "Python",
                        "stargazers_count": 10,
                        "size": size,
                    }
                ]

                with self.assertRaisesRegex(
                    ValueError,
                    "non-positive sizes",
                ):
                    self.get_dataset(records)

    def test_dictionary_instead_of_list(self):
        with self.assertRaisesRegex(
            ValueError,
            "list of records",
        ):
            self.get_dataset({"message": "Invalid response"})

    def test_empty_list(self):
        with self.assertRaisesRegex(
            ValueError,
            "no records",
        ):
            self.get_dataset([])

    def test_invalid_record_type(self):
        with self.assertRaisesRegex(
            ValueError,
            "record must be a dictionary",
        ):
            self.get_dataset(
                [{"name": "repository"}, "invalid-record"]
            )

    def test_empty_dictionary_record(self):
        with self.assertRaisesRegex(
            ValueError,
            "empty DataFrame",
        ):
            self.get_dataset([{}])


if __name__ == "__main__":
    unittest.main(verbosity=2)
