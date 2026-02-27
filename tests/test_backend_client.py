import unittest
from unittest.mock import Mock

import requests

from core.backend.client import BackendClient


class BackendClientTests(unittest.TestCase):
    def setUp(self):
        self.client = BackendClient(
            {
                "endpoint": "https://example.test/api",
                "api_key": "abc123",
                "api_key_header": "x-api-key",
                "timeout": 1,
                "retry_attempts": 2,
                "retry_delay": 0,
            }
        )

    @staticmethod
    def _response(status_code, payload):
        response = Mock()
        response.status_code = status_code
        response.json = Mock(return_value=payload)
        response.text = str(payload)
        return response

    def test_backend_retries_on_transport_error(self):
        self.client.session.request = Mock(
            side_effect=[
                requests.RequestException("network down"),
                self._response(200, {"ok": True}),
            ]
        )

        result = self.client.send_one({"lead": {}})

        self.assertTrue(result["ok"])
        self.assertEqual(self.client.session.request.call_count, 2)

    def test_batch_success(self):
        self.client.session.request = Mock(
            return_value=self._response(201, {"created": 2})
        )

        result = self.client.send_batch([{"lead": {}}, {"lead": {}}])

        self.assertTrue(result["ok"])
        self.assertEqual(result["status_code"], 201)

    def test_auth_failure(self):
        self.client.session.request = Mock(
            return_value=self._response(401, {"message": "unauthorized"})
        )

        result = self.client.send_one({"lead": {}})

        self.assertFalse(result["ok"])
        self.assertTrue(result["auth_error"])
        self.assertEqual(result["status_code"], 401)

    def test_find_all_smoke(self):
        payload = [{"id": "lead-1"}]
        self.client.session.request = Mock(return_value=self._response(200, payload))

        data = self.client.find_all()

        self.assertEqual(data, payload)


if __name__ == "__main__":
    unittest.main()
