# Guide: try Lupa on a Flask app

This takes about ten minutes. You start in an empty folder and write a small Flask service in
it, the same one as
[lupa-examples/flask-demo](https://github.com/uselupa/lupa-examples/tree/main/flask-demo). It
has a bug on purpose: VIP customers get far too much discount. You will find it by watching the
running service, without adding a print line. The same steps work on your own Flask app; see
the end.

You need Python 3.12 or newer, a JDK 17 or newer for the server, and the package from the
[latest release](https://github.com/uselupa/lupa/releases/latest): `lupa-server.jar` and the
folder `lupa-agent/`.

## 1. Start the server

```bash
java -jar lupa-server.jar
```

It prints a setup code and the line that connects an application, with its key. Open
http://127.0.0.1:7400 in a browser and create your account with the setup code.

Before you capture anything, open Settings and list the names to hide (`password`, `token`,
`email`, `authorization`). The list starts empty on purpose: you decide what is sensitive.

## 2. Create the service and start it through Lupa

```bash
mkdir flask-shop
cd flask-shop
python3 -m venv .venv
. .venv/bin/activate
pip install flask
```

Create a file `app.py` in that folder with this code:

```python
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
```

Then start it through Lupa:

```bash
/path/to/lupa-agent/lupa login --server http://127.0.0.1:7400 --key THE-KEY-THE-SERVER-PRINTED
/path/to/lupa-agent/lupa run --app shop flask --app app run --port 8000
```

`lupa login` is needed once per machine. `lupa run` is your usual command with `lupa run` in
front; `--app shop` is the name the application gets in the web screen. Several gunicorn
workers work too: put `lupa run` in front of your gunicorn command and each worker connects,
and a watch reaches all of them.

## 3. Watch the endpoint

In the web screen, open the application `shop`, search for the module `app` and open it. Drag
over the lines of `create_order`, from `data = request.get_json(force=True)` to
`return jsonify(id=number, total=order.total)`, and press Watch.

Now make that code run, in a second terminal:

```bash
curl -X POST localhost:8000/orders -H 'content-type: application/json' \
     -d '{"customer_id": "VIP-7", "unit_price": 40, "quantity": 5, "email": "a@example.com"}'
```

The answer is `{"id": 1, "total": 80.0}`. Choose the run on the right. You see the request
body as the `data` value and the `Order` it became, with `email` hidden as `***` if you listed
it in step 1, and the total it computed. The order is 5 pieces at 40, so you would expect 200
minus the discount. Watch the lines of `price` too and send the same request again: the
discount line multiplies by the quantity, which is the bug.

## 4. Catch the error that does not say enough

Press "Catch errors in this class" on `app` and send an order with a coupon that does not
exist:

```bash
curl -X POST localhost:8000/orders -H 'content-type: application/json' \
     -d '{"customer_id": "A-1", "unit_price": 10, "quantity": 1, "email": "a@example.com", "coupon": "WELC0ME5"}'
```

The answer is only `{"error": "unknown coupon"}` (status 422). Lupa shows the exception with
the variables of the function it passed through, including `code="WELC0ME5"`: a zero
instead of an O.

## On your own Flask app

Put `lupa run` in front of the command you already start it with (`flask --app app run`,
`python app.py`, `gunicorn app:app`). Search for the module of your application instead of
`app`. A watch stops after ten minutes or after 50 captures on a line, and removing it
restores the original code.

If something does not work, open an issue and say which command you used and what the program
printed.
