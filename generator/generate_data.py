import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIRST_NAMES = ["Aarav", "Priya", "Rohan", "Neha", "Liam", "Emma", "Noah", "Maya", "Kiran", "Sofia"]
LAST_NAMES = ["Sharma", "Patel", "Kulkarni", "Smith", "Johnson", "Muller", "Dubois", "Verma", "Nair", "Garcia"]
COUNTRIES = ["IN", "GB", "DE", "FR", "US"]
CATEGORIES = ["Electronics", "Apparel", "Home", "Books", "Accessories"]
CURRENCIES = {"IN": "INR", "GB": "GBP", "DE": "EUR", "FR": "EUR", "US": "USD"}


def write_dataset(rows: list[dict], out_dir: Path, name: str, fmt: str) -> Path:
    if fmt == "csv":
        path = out_dir / f"{name}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        return path

    path = out_dir / f"{name}.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    return path


def generate(num_customers: int, num_products: int, num_orders: int, seed: int) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    base_now = datetime(2026, 12, 18, 12, 0, 0, tzinfo=timezone.utc)

    customers = []
    for i in range(1, num_customers + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        country = rng.choice(COUNTRIES)
        created = base_now - timedelta(days=rng.randint(30, 365))
        customers.append({
            "customer_id": f"CUST-{i:05d}",
            "full_name": f"{first} {last}",
            "email": f"{first.lower()}.{last.lower()}.{i}@example.com",
            "country_code": country,
            "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
        })

    products = []
    for i in range(1, num_products + 1):
        category = rng.choice(CATEGORIES)
        products.append({
            "sku": f"SKU-{i:04d}",
            "product_name": f"{category} Item {i}",
            "category": category,
            "unit_price": round(rng.uniform(10.0, 250.0), 2),
            "is_active": rng.random() > 0.05,
        })

    web_orders = []
    marketplace_a_orders = []

    for i in range(1, num_orders + 1):
        cust = rng.choice(customers)
        prod = rng.choice(products)
        order_ts = base_now - timedelta(days=rng.randint(0, 180), minutes=rng.randint(0, 1440))
        loaded_ts = order_ts + timedelta(minutes=rng.randint(5, 90))
        qty = rng.randint(1, 5)
        currency = CURRENCIES[cust["country_code"]]

        if rng.random() < 0.6:
            row = {
                "order_id": f"WEB-{i:06d}",
                "line_number": 1,
                "customer_id": cust["customer_id"],
                "sku": prod["sku"],
                "quantity": qty,
                "unit_price": prod["unit_price"],
                "currency_code": currency,
                "order_timestamp": order_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "loaded_at": loaded_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            web_orders.append(row)

            if rng.random() < 0.02:
                dup = dict(row)
                dup["loaded_at"] = (loaded_ts + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
                web_orders.append(dup)
        else:
            marketplace_a_orders.append({
                "order_ref": f"MPA-{i:06d}",
                "buyer_email": cust["email"],
                "item_code": prod["sku"],
                "qty": qty,
                "gross_amount": round(prod["unit_price"] * qty, 2),
                "curr": currency,
                "purchased_at": order_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ingested_at": loaded_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            })

    return {
        "customers": customers,
        "products": products,
        "web_orders": web_orders,
        "marketplace_a_orders": marketplace_a_orders,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate dummy omnistore datasets for gs://sidekick-1024.")
    parser.add_argument("--format", choices=["csv", "jsonl"], default="csv")
    parser.add_argument("--customers", type=int, default=500)
    parser.add_argument("--products", type=int, default=100)
    parser.add_argument("--orders", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=Path, default=Path("generator/output"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    datasets = generate(args.customers, args.products, args.orders, args.seed)

    for name, rows in datasets.items():
        written = write_dataset(rows, args.out_dir, name, args.format)
        print(f"Wrote {len(rows):,} rows -> {written}")


if __name__ == "__main__":
    main()