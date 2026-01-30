from flask import Flask, request, jsonify
from config import Config
from extensions import db
from database import init_db
from common.idempotency import idempotent
from common.saga_framework import SagaOrchestrator
from services.orders import Order, OrderItem, ReserveInventoryStep, ProcessPaymentStep, ConfirmOrderStep
from services.inventory import InventoryService
from workers.tasks import check_order_timeout

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    init_db(app)
    inv = InventoryService(app.config['REDIS_URL'])
    inv.initialize_stock("prod_1", 100)
    inv.initialize_stock("prod_2", 50)

@app.route("/create_order", methods=['POST'])
@idempotent()
def create_order():
    data = request.json
    user_id = data['user_id']
    product_id = data['product_id']
    qty = data['quantity']
    payment_token = data['payment_token']

    new_order = Order(user_id=user_id, total_amount=data['amount'])
    db.session.add(new_order)
    item = OrderItem(order_id=new_order.id, product_id=product_id, quantity=qty)
    new_order.items.append(item)
    db.session.commit()

    inv_service = InventoryService(app.config['REDIS_URL'])
    context = {
        'order': new_order,
        'product_id': product_id,
        'quantity': qty,
        'payment_token': payment_token
    }

    saga = SagaOrchestrator()
    saga.add_step(ReserveInventoryStep(inv_service))
    saga.add_step(ProcessPaymentStep())
    saga.add_step(ConfirmOrderStep())

    check_order_timeout.apply_async(args=[new_order.id], countdown=900)

    success = saga.execute(context)
    if success:
        return jsonify({
            "status": "CONFIRMED",
            "order_id": new_order.id,
            "audit_log": new_order.audit_log
        }), 201
    else:
        return jsonify({
            "status": "FAILED",
            "order_id": new_order.id,
            "reason": new_order.audit_log[-1].get('reason')
        }), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)