class BaseGateway:

    def charge(self, email, amount):
        raise NotImplementedError

    def verify(self, reference):
        raise NotImplementedError

    def refund(self, reference, amount):
        raise NotImplementedError