from gateways.paystack_gateway import PaystackGateway


class PaymentService:

    def __init__(self):
        self.gateway = PaystackGateway()

    def initialize_payment(self, email, amount, metadata=None, connected_token=None):

        response = self.gateway.initialize(email, amount, metadata, connected_token=connected_token)

        # STRICT VALIDATION
        if not response or response.get("status") is not True:
            return {
                "status": False,
                "message": response.get("message", "Payment initialization failed")
            }

        data = response.get("data")

        if not data:
            return {
                "status": False,
                "message": "Invalid Paystack response"
            }

        return {
            "status": True,
            "authorization_url": data["authorization_url"],
            "reference": data["reference"]
        }

    def verify_payment(self, reference, connected_token=None):

        response = self.gateway.verify(reference, connected_token=connected_token)

        if not response or response.get("status") is not True:
            return {
                "status": False,
                "message": response.get("message", "Verification failed")
            }

        return {
            "status": True,
            "data": response.get("data")
        }