"""Seed the local database: an admin account + the demo catalog.

    python -m scripts.seed            # create admin (if missing) + load products (if catalog empty)
    python -m scripts.seed --force    # wipe the catalog and load it again

Admin login comes from .env: ADMIN_EMAIL (default admin@luxe.test) and ADMIN_PASSWORD.
Products go through the REAL bulk-upload endpoint (demo_data/bulk_upload.xlsx +
demo_data/Imgs.zip), so the seed exercises the same code the admin page uses.
"""
import argparse
import os
import sys

from fastapi.testclient import TestClient

from backend.config import PROJECT_ROOT, settings
from backend.database import products_collection, users_collection
from backend.session import create_token
from backend.utils.passwords import hash_password


def ensure_admin() -> dict:
    email = (os.getenv("ADMIN_EMAIL") or "admin@luxe.test").strip().lower()
    password = os.getenv("ADMIN_PASSWORD") or ""
    user = users_collection.find_one({"email": email})
    if user:
        users_collection.update_one({"_id": user["_id"]}, {"$set": {"is_admin": True}})
        print(f"Admin account exists: {email}")
        return user
    if len(password) < 6:
        sys.exit("Set ADMIN_PASSWORD (6+ chars) in .env to create the admin account.")
    user = {"username": "admin", "email": email,
            "password_hash": hash_password(password), "is_admin": True}
    users_collection.insert_one(user)
    print(f"Created admin account: {email}")
    return user


def seed_products(admin: dict, force: bool) -> None:
    existing = products_collection.count_documents({})
    if existing and not force:
        print(f"Catalog already has {existing} products — skipping (use --force to reload).")
        return
    if force:
        products_collection.delete_many({})

    from main import app  # imported late: the app wires up logfire + all routes

    demo = PROJECT_ROOT / "demo_data"
    with TestClient(app) as client, open(demo / "bulk_upload.xlsx", "rb") as xlsx, open(demo / "Imgs.zip", "rb") as imgs:
        resp = client.post(
            "/products/bulk-upload",
            headers={"Authorization": f"Bearer {create_token(admin['_id'])}"},
            files={"excel_file": ("bulk_upload.xlsx", xlsx), "images_zip": ("Imgs.zip", imgs)},
        )
    resp.raise_for_status()
    body = resp.json()
    print(body["message"], f"({body['failed']} row(s) skipped)")
    for err in body["errors"][:10]:
        print("  row", err["row"], "-", err["reason"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="wipe and reload the catalog")
    args = parser.parse_args()
    print(f"Database: {settings.mongo_db_name} @ {settings.mongo_uri.split('@')[-1]}")
    seed_products(ensure_admin(), args.force)
