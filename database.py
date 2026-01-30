from extensions import db
from services.orders import Order, OrderItem
from services.inventory import InventoryModel

def init_db(app):
    with app.app_context():
        db.create_all()
        print("Database tables created.")