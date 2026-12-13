"""A small Flask service with the two faults of the other demos: VIP orders get far too much
discount, and an unknown coupon fails without saying which one.

    pip install flask
    flask --app app run --port 8000
    curl -X POST localhost:8000/orders -H 'content-type: application/json' \
         -d '{"customer_id": "VIP-7", "unit_price": 40, "quantity": 5, "email": "a@example.com"}'
"""
from flask import Flask, jsonify, request

app = Flask(__name__)
COUPONS = {"WELCOME5": 5.0, "SPRING10": 10.0}
ORDERS = {}


class Order:
    def __init__(self, customer_id, unit_price, quantity, email, coupon=None):
        self.customer_id = customer_id
        self.unit_price = unit_price
        self.quantity = quantity
        self.email = email
        self.coupon = coupon
        self.total = 0.0


def price(order):
    subtotal = order.unit_price * order.quantity
    discount = 0.0
    if order.quantity >= 3:
        discount = subtotal * 0.10
    if order.customer_id.startswith("VIP"):
        discount = discount + subtotal * 0.10 * order.quantity  # bug: multiplies by quantity
    return subtotal - discount


def coupon_value(code):
    value = COUPONS.get(code.strip().upper())
    if value is None:
        raise KeyError("unknown coupon")  # the message does not say which one
    return value


@app.post("/orders")
def create_order():
    data = request.get_json(force=True)
    order = Order(data["customer_id"], float(data["unit_price"]), int(data["quantity"]),
                  data["email"], data.get("coupon"))
    order.total = price(order)
    if order.coupon:
        try:
            order.total = max(0.0, order.total - coupon_value(order.coupon))
        except KeyError:
            return jsonify(error="unknown coupon"), 422
    number = len(ORDERS) + 1
    ORDERS[number] = order.total
    return jsonify(id=number, total=order.total)


@app.get("/orders/<int:number>")
def read_order(number):
    total = ORDERS.get(number)
    if total is None:
        return jsonify(error="no such order"), 404
    return jsonify(id=number, total=total)


if __name__ == "__main__":
    app.run(port=8000)
