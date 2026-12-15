"""Auth regression check: replays the old attacks against the real app and
checks the normal flows still work.

    MONGO_DB_NAME=luxe_test python -m scripts.security_check

It writes test users/orders, so it REFUSES to run unless the database name ends
in "_test". Seed that database first:  python -m scripts.seed
"""
import secrets
import sys

from fastapi.testclient import TestClient

from backend.config import settings

if not settings.mongo_db_name.endswith("_test"):
    sys.exit(f"Refusing to run against '{settings.mongo_db_name}': set MONGO_DB_NAME to a *_test database.")

from backend.database import products_collection, users_collection  # noqa: E402
from backend.session import create_token  # noqa: E402
from main import app  # noqa: E402

results: list[tuple[bool, str]] = []


def check(ok: bool, label: str) -> None:
    results.append((ok, label))
    print(("PASS " if ok else "FAIL ") + label)


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


with TestClient(app) as c:
    admin = users_collection.find_one({"is_admin": True})
    if admin is None or products_collection.count_documents({}) == 0:
        sys.exit("Seed this database first: python -m scripts.seed")
    product = products_collection.find_one({}, {"name": 1, "price": 1})

    def register(name: str) -> tuple[str, str]:
        email = f"{name}-{secrets.token_hex(3)}@example.test"
        r = c.post("/auth/register", json={"username": email.split("@")[0], "email": email,
                                           "password": secrets.token_urlsafe(12)})
        assert r.status_code == 200, r.text
        return email, r.json()["token"]

    alice, alice_tok = register("alice")
    bob, bob_tok = register("bob")
    print(f"(admin={admin['email']}, alice={alice}, bob={bob}, product={product['name']!r} ₹{product['price']})\n")

    print("--- attacks that used to work ---")
    check(c.delete("/products", headers={"X-User-Email": admin["email"]}).status_code == 401,
          "spoofed X-User-Email admin header cannot wipe the catalog")
    check(c.delete("/products", headers=bearer(bob_tok)).status_code == 403,
          "a normal user's token cannot wipe the catalog")
    forged = alice_tok.split(".")[0] + "." + "A" * 43
    check(c.get("/cart", headers=bearer(forged)).status_code == 401, "a forged token signature is rejected")
    check(c.get("/cart", headers=bearer(create_token(admin["_id"], ttl_seconds=-1))).status_code == 401,
          "an expired token is rejected")
    check(c.get(f"/orders/{alice}").status_code in (404, 405), "old GET /orders/{email} route is gone")
    check(c.get(f"/cart/{alice}").status_code in (404, 405), "old GET /cart/{email} route is gone")
    check(c.get("/orders").status_code == 401, "order history needs a session")
    check(c.post("/auth/avatar", files={"avatar": ("a.png", b"x", "image/png")}).status_code == 401,
          "avatar upload needs a session")
    check(c.get(f"/auth/is-admin?email={admin['email']}").json() == {"is_admin": False},
          "is-admin can no longer be probed by email")

    print("\n--- order price comes from the server ---")
    c.post("/cart/add", headers=bearer(alice_tok), json={"product_name": product["name"], "quantity": 2})
    r = c.post("/orders", headers=bearer(alice_tok),
               json={"product_name": product["name"], "quantity": 1, "price": 1, "user_email": bob})
    check(r.status_code == 200 and r.json()["price"] == product["price"],
          f"client-sent price ₹1 ignored, charged ₹{r.json().get('price')}")
    check(c.post("/orders", headers=bearer(alice_tok), json={"product_name": "No Such Product", "quantity": 1})
          .status_code == 404, "ordering a non-existent product is rejected")

    print("\n--- users only see their own data ---")
    alice_orders = c.get("/orders", headers=bearer(alice_tok)).json()
    check(len(alice_orders) == 1 and alice_orders[0]["user_email"] == alice,
          "alice sees her order (the user_email she sent for bob was ignored)")
    check(c.get("/orders", headers=bearer(bob_tok)).json() == [], "bob sees no orders")
    check(c.get("/cart", headers=bearer(bob_tok)).json() == [], "bob cannot see alice's cart")
    c.delete("/cart", headers=bearer(bob_tok))
    check(len(c.get("/cart", headers=bearer(alice_tok)).json()) == 1, "bob clearing 'his' cart leaves alice's alone")

    print("\n--- normal flows ---")
    admin_tok = create_token(admin["_id"])
    check(c.get("/auth/is-admin", headers=bearer(admin_tok)).json() == {"is_admin": True}, "admin token is admin")
    check(c.get("/auth/profile", headers=bearer(alice_tok)).json()["email"] == alice, "profile from token")

    # Email change keeps the session (token holds the user id) and moves cart + orders.
    alice_doc = users_collection.find_one({"email": alice})
    new_email = "new-" + alice
    users_collection.update_one({"_id": alice_doc["_id"]}, {"$set": {"password_hash": __import__(
        "backend.utils.passwords", fromlist=["x"]).hash_password("pw-for-test")}})
    r = c.put("/auth/profile", headers=bearer(alice_tok),
              json={"current_password": "pw-for-test", "new_email": new_email})
    check(r.status_code == 200 and r.json()["email"] == new_email, "email change accepted")
    check(len(c.get("/orders", headers=bearer(alice_tok)).json()) == 1
          and len(c.get("/cart", headers=bearer(alice_tok)).json()) == 1,
          "same token still works; cart + orders moved to the new email")
    check(c.request("DELETE", "/auth/account", headers=bearer(alice_tok), json={"password": "wrong"})
          .status_code == 401, "account delete needs the right password")
    c.request("DELETE", "/auth/account", headers=bearer(alice_tok), json={"password": "pw-for-test"})
    check(c.get("/cart", headers=bearer(alice_tok)).status_code == 401, "deleted account's token stops working")

failed = [label for ok, label in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
