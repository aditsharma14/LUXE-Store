"""
Shopping cart routes: add an item, list your items, clear your cart.

The user always comes from the session token (`current_user`). These routes used
to take the email from the URL/body, so anyone could read or empty anyone's cart.
"""
from fastapi import APIRouter, Depends, HTTPException

from ..auth import current_user
from ..database import cart_collection, products_collection
from ..models import CartItem

# Split so the read replica / write replica of the deployment can each mount only
# the half it serves. The monolith (main.py) mounts both.
read_router = APIRouter(prefix="/cart", tags=["Cart"])
write_router = APIRouter(prefix="/cart", tags=["Cart"])


@write_router.post("/add")
def add_to_cart(item: CartItem, user: dict = Depends(current_user)):
    """
    Add an item to your cart. If the same product is already in the cart, its
    quantity is increased instead of adding a duplicate row.
    """
    if not products_collection.find_one({"name": item.product_name}, {"_id": 1}):
        raise HTTPException(status_code=404, detail="Product not found")
    email = user["email"]
    existing = cart_collection.find_one({"user_email": email, "product_name": item.product_name})
    if existing:
        cart_collection.update_one({"_id": existing["_id"]}, {"$inc": {"quantity": item.quantity}})
    else:
        cart_collection.insert_one({"user_email": email, **item.model_dump()})
    return {"message": "Item added to cart"}


@read_router.get("")
def get_cart(user: dict = Depends(current_user)):
    """Your cart items."""
    return list(cart_collection.find({"user_email": user["email"]}, {"_id": 0}))


@write_router.delete("")
def clear_cart(user: dict = Depends(current_user)):
    """Empty your cart (e.g. after checkout)."""
    cart_collection.delete_many({"user_email": user["email"]})
    return {"message": "Cart cleared successfully"}
