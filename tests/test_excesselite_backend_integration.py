import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from sites.excesselite.scrapers.middleware_scraper import ExcessEliteMiddlewareScraper


def _scraped_records():
    return {
        "metadata": {},
        "records": [
            {
                "state": "Florida",
                "county": "Miami-Dade",
                "lead_type": "tax",
                "lead_link": "https://example.com/tax",
            },
            {
                "state": "Florida",
                "county": "Miami-Dade",
                "lead_type": "mortgage",
                "lead_link": "https://example.com/mortgage",
            },
        ],
    }


def _lead_rows():
    return [
        {"Case Number": "A-1", "Property Street": "1 Main St", "First Name": "Jane"},
        {"Case Number": "A-2", "Property Street": "2 Main St", "First Name": "John"},
    ]


class ExcessEliteBackendIntegrationTests(unittest.TestCase):
    @patch("sites.excesselite.scrapers.middleware_scraper._load_backend_config")
    @patch("sites.excesselite.scrapers.middleware_scraper.BackendClient")
    @patch("sites.excesselite.scrapers.middleware_scraper.ExcessEliteLeadDetailScraper")
    @patch("sites.excesselite.scrapers.middleware_scraper.ExcessEliteScraper")
    def test_batch_success(self, scraper_cls, detail_cls, client_cls, config_loader):
        scraper_cls.return_value.scrape.return_value = _scraped_records()
        detail_cls.return_value.scrape.return_value = _lead_rows()
        detail_cls.output_fieldnames.return_value = [
            "Case Number",
            "Property Street",
            "First Name",
        ]
        config_loader.return_value = {
            "endpoint": "https://example.test/api",
            "api_key": "k",
            "use_batch": True,
            "batch_size": 100,
            "dedupe_enabled": True,
        }

        client = Mock()
        client._request.return_value = {
            "ok": True,
            "status_code": 200,
            "transport_error": False,
            "auth_error": False,
            "error": None,
        }
        client.send_batch.return_value = {"ok": True, "status_code": 201}
        client_cls.return_value = client

        with tempfile.TemporaryDirectory() as temp_dir:
            result = ExcessEliteMiddlewareScraper(
                output_dir=temp_dir, dry_run=False
            ).run()

            self.assertEqual(result["counts"]["submitted"], 2)
            self.assertEqual(result["counts"]["failed"], 0)
            client.send_batch.assert_called()
            client.send_one.assert_not_called()

    @patch("sites.excesselite.scrapers.middleware_scraper._load_backend_config")
    @patch("sites.excesselite.scrapers.middleware_scraper.BackendClient")
    @patch("sites.excesselite.scrapers.middleware_scraper.ExcessEliteLeadDetailScraper")
    @patch("sites.excesselite.scrapers.middleware_scraper.ExcessEliteScraper")
    def test_batch_failure_single_fallback(
        self, scraper_cls, detail_cls, client_cls, config_loader
    ):
        scraper_cls.return_value.scrape.return_value = _scraped_records()
        detail_cls.return_value.scrape.return_value = _lead_rows()
        detail_cls.output_fieldnames.return_value = [
            "Case Number",
            "Property Street",
            "First Name",
        ]
        config_loader.return_value = {
            "endpoint": "https://example.test/api",
            "api_key": "k",
            "use_batch": True,
            "batch_size": 100,
            "dedupe_enabled": True,
        }

        client = Mock()
        client._request.return_value = {
            "ok": True,
            "status_code": 200,
            "transport_error": False,
            "auth_error": False,
            "error": None,
        }
        client.send_batch.return_value = {
            "ok": False,
            "status_code": 422,
            "transport_error": False,
            "auth_error": False,
            "error": "batch validation failed",
        }
        client.send_one.side_effect = [
            {
                "ok": True,
                "status_code": 201,
                "transport_error": False,
                "auth_error": False,
                "error": None,
            },
            {
                "ok": False,
                "status_code": 422,
                "transport_error": False,
                "auth_error": False,
                "error": "bad row",
            },
        ]
        client_cls.return_value = client

        with tempfile.TemporaryDirectory() as temp_dir:
            result = ExcessEliteMiddlewareScraper(
                output_dir=temp_dir, dry_run=False
            ).run()
            failed_path = Path(temp_dir) / "failed.json"

            self.assertEqual(result["counts"]["submitted"], 1)
            self.assertEqual(result["counts"]["failed"], 1)
            self.assertTrue(failed_path.exists())
            failed_data = json.loads(failed_path.read_text(encoding="utf-8"))
            self.assertEqual(failed_data["count"], 1)
            client.send_one.assert_called()

    @patch("sites.excesselite.scrapers.middleware_scraper._load_backend_config")
    @patch("sites.excesselite.scrapers.middleware_scraper.BackendClient")
    @patch("sites.excesselite.scrapers.middleware_scraper.ExcessEliteLeadDetailScraper")
    @patch("sites.excesselite.scrapers.middleware_scraper.ExcessEliteScraper")
    def test_auth_failure_exits_non_zero(
        self, scraper_cls, detail_cls, client_cls, config_loader
    ):
        scraper_cls.return_value.scrape.return_value = _scraped_records()
        detail_cls.return_value.scrape.return_value = _lead_rows()
        detail_cls.output_fieldnames.return_value = [
            "Case Number",
            "Property Street",
            "First Name",
        ]
        config_loader.return_value = {
            "endpoint": "https://example.test/api",
            "api_key": "k",
            "use_batch": True,
            "batch_size": 100,
            "dedupe_enabled": True,
        }

        client = Mock()
        client._request.return_value = {
            "ok": False,
            "status_code": 401,
            "transport_error": False,
            "auth_error": True,
            "error": "unauthorized",
        }
        client_cls.return_value = client

        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(RuntimeError):
                ExcessEliteMiddlewareScraper(output_dir=temp_dir, dry_run=False).run()


if __name__ == "__main__":
    unittest.main()
