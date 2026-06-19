import requests
from config import PAYSTACK_SECRET_KEY, BASE_URL


class PaystackGateway:

    def __init__(self):

        self.headers = {
            "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
            "Content-Type": "application/json"
        }

    def initialize(self, email, amount, metadata=None, connected_token=None):

        # ALWAYS ENSURE KOBO CONVERSION
        payload = {
            "email": email,
            "amount": int(amount),  # already expected in kobo
            "callback_url": f"{BASE_URL}/callback",
            "metadata": metadata or {}
        }

        # allow initializing on behalf of connected merchant by using their token
        headers = self.headers.copy()
        if connected_token:
            headers["Authorization"] = f"Bearer {connected_token}"

        try:
            res = requests.post(
                "https://api.paystack.co/transaction/initialize",
                json=payload,
                headers=headers,
                timeout=10
            )

            return res.json()

        except Exception as e:
            return {
                "status": False,
                "message": str(e)
            }

    def verify(self, reference, connected_token=None):

        try:
            headers = self.headers.copy()
            if connected_token:
                headers["Authorization"] = f"Bearer {connected_token}"

            res = requests.get(
                f"https://api.paystack.co/transaction/verify/{reference}",
                headers=headers,
                timeout=10
            )

            return res.json()

        except Exception as e:
            return {
                "status": False,
                "message": str(e)
            }