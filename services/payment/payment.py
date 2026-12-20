import random

import instana
import os
import sys
import time
import logging
import uuid
import json
import requests
import traceback
from flask import Flask
from flask import Response
from flask import request
from flask import jsonify
from rabbitmq import Publisher
# Prometheus
import prometheus_client
from prometheus_client import Counter, Histogram

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

CART = os.getenv('CART_HOST', 'cart')
CART_PORT = os.getenv('CART_PORT', 8080)
USER = os.getenv('USER_HOST', 'user')
USER_PORT = os.getenv('USER_PORT', 8080)
PAYMENT_GATEWAY = os.getenv('PAYMENT_GATEWAY', 'https://google.com/')

# Prometheus
PromMetrics = {}
PromMetrics['SOLD_COUNTER'] = Counter('sold_count', 'Running count of items sold')
PromMetrics['AUS'] = Histogram('units_sold', 'Avergae Unit Sale', buckets=(1, 2, 5, 10, 100))
PromMetrics['AVS'] = Histogram('cart_value', 'Avergae Value Sale', buckets=(100, 200, 500, 1000, 2000, 5000, 10000))
PromMetrics['HTTP_REQUESTS'] = Counter('http_requests_total', 'Total HTTP requests', ['method', 'path', 'status'])
PromMetrics['HTTP_LATENCY'] = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency in seconds',
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)


@app.before_request
def start_timer():
    request._start_time = time.perf_counter()


@app.after_request
def record_http_metrics(response):
    if request.path != '/metrics' and hasattr(request, '_start_time'):
        elapsed = max(time.perf_counter() - request._start_time, 0.0)
        route_path = request.url_rule.rule if request.url_rule else request.path
        PromMetrics['HTTP_REQUESTS'].labels(
            method=request.method,
            path=route_path,
            status=str(response.status_code),
        ).inc()
        PromMetrics['HTTP_LATENCY'].observe(elapsed)
    return response


@app.errorhandler(Exception)
def exception_handler(err):
    app.logger.error(str(err))
    return str(err), 500

@app.route('/health', methods=['GET'])
def health():
    return 'OK'

# Prometheus
@app.route('/metrics', methods=['GET'])
def metrics():
    return Response(prometheus_client.generate_latest(), mimetype='text/plain; version=0.0.4')


@app.route('/pay/<id>', methods=['POST'])
def pay(id):
    app.logger.info('payment for {}'.format(id))
    cart = request.get_json()
    app.logger.info(cart)

    anonymous_user = True

    # check user exists
    try:
        req = requests.get('http://{user}:{userPort}/check/{id}'.format(user=USER, userPort=USER_PORT, id=id))
    except requests.exceptions.RequestException as err:
        app.logger.error(err)
        return str(err), 500
    if req.status_code == 200:
        anonymous_user = False

    # check that the cart is valid
    if not isinstance(cart, dict) or not isinstance(cart.get('items'), list):
        app.logger.warning('cart not valid')
        return 'cart not valid', 400

    has_shipping = False
    for item in cart.get('items'):
        if isinstance(item, dict) and item.get('sku') == 'SHIP':
            has_shipping = True

    if cart.get('total', 0) == 0 or not has_shipping:
        app.logger.warning('cart not valid')
        return 'cart not valid', 400

    # dummy call to payment gateway (set PAYMENT_GATEWAY=mock in offline/private envs)
    if PAYMENT_GATEWAY.lower() in ('', 'mock'):
        app.logger.info('mock payment gateway enabled; skipping external request')
    else:
        try:
            req = requests.get(PAYMENT_GATEWAY, timeout=5)
            app.logger.info('{} returned {}'.format(PAYMENT_GATEWAY, req.status_code))
        except requests.exceptions.RequestException as err:
            app.logger.error(err)
            return str(err), 500
        if req.status_code != 200:
            return 'payment error', req.status_code

    # Prometheus
    # items purchased
    item_count = countItems(cart.get('items', []))
    PromMetrics['SOLD_COUNTER'].inc(item_count)
    PromMetrics['AUS'].observe(item_count)
    PromMetrics['AVS'].observe(cart.get('total', 0))

    # Generate order id
    orderid = str(uuid.uuid4())
    queueOrder({ 'orderid': orderid, 'user': id, 'cart': cart })

    # add to order history
    if not anonymous_user:
        try:
            req = requests.post('http://{user}:{userPort}/order/{id}'.format(user=USER,userPort=USER_PORT, id=id),
                    data=json.dumps({'orderid': orderid, 'cart': cart}),
                    headers={'Content-Type': 'application/json'})
            app.logger.info('order history returned {}'.format(req.status_code))
        except requests.exceptions.RequestException as err:
            app.logger.error(err)
            return str(err), 500

    # delete cart
    try:
        req = requests.delete('http://{cart}:{cartPort}/cart/{id}'.format(cart=CART, cartPort=CART_PORT, id=id));
        app.logger.info('cart delete returned {}'.format(req.status_code))
    except requests.exceptions.RequestException as err:
        app.logger.error(err)
        return str(err), 500
    if req.status_code != 200:
        return 'cart delete error', req.status_code

    return jsonify({ 'orderid': orderid })


def queueOrder(order):
    app.logger.info('queue order')

    # For screenshot demo requirements optionally add in a bit of delay
    delay = int(os.getenv('PAYMENT_DELAY_MS', 0))
    time.sleep(delay / 1000)

    headers = {}
    publisher.publish(order, headers)


def countItems(items):
    count = 0
    for item in items:
        if isinstance(item, dict) and item.get('sku') != 'SHIP':
            qty = item.get('qty', 0)
            if isinstance(qty, (int, float)):
                count += qty

    return count


# RabbitMQ
publisher = Publisher(app.logger)

if __name__ == "__main__":
    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(logging.INFO)
    fmt = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    app.logger.info('Payment gateway {}'.format(PAYMENT_GATEWAY))
    port = int(os.getenv("SHOP_PAYMENT_PORT", "8080"))
    app.logger.info('Starting on port {}'.format(port))
    app.run(host='0.0.0.0', port=port)
