class DhabaError(Exception):
    status_code = 400


class BadOrder(DhabaError):
    pass


class OrderNotFound(DhabaError):
    status_code = 404

    def __init__(self):
        super().__init__("Order not found")


class PaymentFailed(DhabaError):
    pass
