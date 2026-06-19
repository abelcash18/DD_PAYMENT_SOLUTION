import os
import unittest
from unittest.mock import patch, MagicMock

from services.payment_service import PaymentService

# Ensure config loads a test secret key in case it is needed
os.environ["PAYSTACK_SECRET_KEY"] = "sk_test_dummy"

class PaymentServiceTests(unittest.TestCase):

    def setUp(self):
        self.service = PaymentService()

    @patch("services.payment_service.PaystackGateway.initialize")
    def test_initialize_payment_success(self, mock_initialize):
        mock_initialize.return_value = {"status": True, "data": {"authorization_url": "https://checkout.paystack.com/test", "reference": "ref123"}}

        result = self.service.initialize_payment("customer@example.com", 5000)

        self.assertTrue(result["status"])
        self.assertEqual(result["authorization_url"], "https://checkout.paystack.com/test")
        self.assertEqual(result["reference"], "ref123")

    @patch("services.payment_service.PaystackGateway.initialize")
    def test_initialize_payment_failure(self, mock_initialize):
        mock_initialize.return_value = {"status": False, "message": "Initialization failed"}

        result = self.service.initialize_payment("customer@example.com", 5000)

        self.assertFalse(result["status"])
        self.assertEqual(result["message"], "Initialization failed")

    @patch("services.payment_service.PaystackGateway.initialize")
    def test_initialize_payment_invalid_response(self, mock_initialize):
        mock_initialize.return_value = {"status": True}

        result = self.service.initialize_payment("customer@example.com", 5000)

        self.assertFalse(result["status"])
        self.assertEqual(result["message"], "Invalid Paystack response")

    @patch("services.payment_service.PaystackGateway.verify")
    def test_verify_payment_success(self, mock_verify):
        mock_verify.return_value = {"status": True, "data": {"status": "success"}}

        result = self.service.verify_payment("ref123")

        self.assertTrue(result["status"])
        self.assertEqual(result["data"]["status"], "success")

    @patch("services.payment_service.PaystackGateway.verify")
    def test_verify_payment_failure(self, mock_verify):
        mock_verify.return_value = {"status": False, "message": "Verification failed"}

        result = self.service.verify_payment("ref123")

        self.assertFalse(result["status"])
        self.assertEqual(result["message"], "Verification failed")


if __name__ == "__main__":
    unittest.main()
