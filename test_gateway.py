import os
import unittest
from unittest.mock import patch, MagicMock

from gateways.paystack_gateway import PaystackGateway

# Ensure config can load a secret key for tests if not already set
os.environ.setdefault("PAYSTACK_SECRET_KEY", "sk_test_dummy")

class PaystackGatewayTests(unittest.TestCase):

    def setUp(self):
        patcher = patch('gateways.paystack_gateway.PAYSTACK_SECRET_KEY', 'sk_test_dummy')
        self.addCleanup(patcher.stop)
        patcher.start()
        self.gateway = PaystackGateway()

    @patch("gateways.paystack_gateway.requests.post")
    def test_initialize_uses_master_secret(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": True, "data": {"authorization_url": "https://checkout.paystack.com/test", "reference": "ref123"}}
        mock_post.return_value = mock_response

        result = self.gateway.initialize("customer@example.com", 5000)

        self.assertTrue(result["status"])
        self.assertEqual(result["data"]["reference"], "ref123")
        mock_post.assert_called_once()
        headers = mock_post.call_args.kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer sk_test_dummy")

    @patch("gateways.paystack_gateway.requests.post")
    def test_initialize_uses_connected_token_when_provided(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": True, "data": {"authorization_url": "https://checkout.paystack.com/test2", "reference": "ref456"}}
        mock_post.return_value = mock_response

        result = self.gateway.initialize("customer@example.com", 5000, connected_token="sk_test_connected")

        self.assertTrue(result["status"])
        headers = mock_post.call_args.kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer sk_test_connected")

    @patch("gateways.paystack_gateway.requests.get")
    def test_verify_uses_connected_token_when_provided(self, mock_get):
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": True, "data": {"status": "success"}}
        mock_get.return_value = mock_response

        result = self.gateway.verify("ref789", connected_token="sk_test_connected")

        self.assertTrue(result["status"])
        headers = mock_get.call_args.kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer sk_test_connected")

    @patch("gateways.paystack_gateway.requests.post")
    def test_initialize_handles_network_error(self, mock_post):
        mock_post.side_effect = Exception("Network failure")

        result = self.gateway.initialize("customer@example.com", 5000)

        self.assertFalse(result["status"])
        self.assertIn("Network failure", result["message"])


if __name__ == "__main__":
    unittest.main()
