"""
Order routes: place an order, view your order history.

Two fixes over the original:
  - the user comes from the session token (anyone could read anyone's orders);
  - the price comes from the catalog, not the request (a client could order at ₹1).
"""
from datetime import datetime, timezone

import logfire
from fastapi import APIRouter, Depends, HTTPException

from ..auth import current_user
from ..database import orders_collection, products_collection
from ..models import Order

# Split so the read replica / write replica of the deployment can each mount only
# the half it serves. The monolith (main.py) mounts both.
read_router = APIRouter(prefix="/orders", tags=["Orders"])
write_router = APIRouter(prefix="/orders", tags=["Orders"])


@write_router.post("")
def place_order(order: Order, user: dict = Depends(current_user)):
    """Place an order for the logged-in user at the catalog's current price."""
    product = products_collection.find_one({"name": order.product_name}, {"price": 1})
    if not product:
        raise HTTPException(status_code=404, detail=f"Product not found: {order.product_name}")
    order_data = {
        "user_email": user["email"],
        "product_name": order.product_name,
        "quantity": order.quantity,
        "price": int(product["price"]),  # unit price at time of order, from the server
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    orders_collection.insert_one(order_data)
    logfire.info(
        "Order placed: {quantity}x {product} @ {price} by {user}",
        quantity=order.quantity, product=order.product_name, price=order_data["price"], user=user["email"],
    )
    return {"message": "Order placed successfully", "price": order_data["price"]}


@read_router.get("")
def get_order_history(user: dict = Depends(current_user)):
    """Your past orders, most recent first."""
    return list(orders_collection.find({"user_email": user["email"]}, {"_id": 0}).sort("created_at", -1))
