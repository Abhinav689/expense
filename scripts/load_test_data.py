#!/usr/bin/env python3
"""
Load test data into the expense tracker
"""
import requests
import random
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api/v1"


def _safe_json(response):
    try:
        return response.json()
    except Exception:
        return None


def create_test_data():
    """Create test data for the application"""

    print("Creating test data...")

    # 1. Create tags
    tags = [
        {"name": "Office Supplies", "description": "Office stationery and supplies"},
        {"name": "Travel", "description": "Travel and transportation expenses"},
        {"name": "Food & Dining", "description": "Food and dining expenses"},
        {"name": "Software", "description": "Software licenses and subscriptions"},
        {"name": "Utilities", "description": "Electricity, water, internet bills"},
    ]

    created_tags = []
    for tag in tags:
        response = requests.post(
            f"{BASE_URL}/tags/",
            json=tag,
            headers={"Content-Type": "application/json"},
        )
        if response.status_code in (200, 201):
            payload = _safe_json(response) or {}
            if isinstance(payload, dict) and "id" in payload:
                created_tags.append(payload)
            print(f"✓ Created tag: {tag['name']}")
        else:
            existing = requests.get(
                f"{BASE_URL}/tags/",
                headers={"Content-Type": "application/json"},
            )
            existing_payload = _safe_json(existing) or []
            matched = next(
                (t for t in existing_payload if t.get("name", "").lower() == tag["name"].lower()),
                None,
            )
            if matched:
                created_tags.append(matched)
                print(f"✓ Reused tag: {tag['name']}")

    # 2. Create executives
    executives = [
        {"name": "Rahul Sharma", "email": "rahul@example.com", "phone": "9876543210", "designation": "Manager"},
        {"name": "Priya Patel", "email": "priya@example.com", "phone": "9876543211", "designation": "Developer"},
        {"name": "Amit Kumar", "email": "amit@example.com", "phone": "9876543212", "designation": "Accountant"},
    ]

    created_executives = []
    for exec_data in executives:
        response = requests.post(
            f"{BASE_URL}/executives/",
            json=exec_data,
            headers={"Content-Type": "application/json"},
        )
        if response.status_code in (200, 201):
            payload = _safe_json(response) or {}
            if isinstance(payload, dict) and "id" in payload:
                created_executives.append(payload)
            print(f"✓ Created executive: {exec_data['name']}")
        else:
            existing = requests.get(
                f"{BASE_URL}/executives/",
                headers={"Content-Type": "application/json"},
            )
            existing_payload = _safe_json(existing) or {}
            pool = existing_payload.get("executives", []) if isinstance(existing_payload, dict) else []
            matched = next(
                (e for e in pool if (e.get("email") or "").lower() == exec_data["email"].lower()),
                None,
            )
            if matched:
                created_executives.append(matched)
                print(f"✓ Reused executive: {exec_data['name']}")

    if not created_tags:
        raise RuntimeError("No tags available. Ensure /api/v1/tags is working.")
    if not created_executives:
        raise RuntimeError("No executives available. Ensure /api/v1/executives is working.")

    # 3. Create bills/expenses
    vendors = ["Amazon", "Flipkart", "Uber", "Zomato", "Swiggy", "Microsoft", "Google", "Adobe", "Airtel", "Jio"]
    descriptions = [
        "Monthly subscription", "Office supplies purchase", "Team lunch",
        "Travel expense", "Software renewal", "Internet bill",
        "Phone recharge", "Stationery items", "Client meeting dinner",
        "Taxi fare",
    ]

    created_expenses = 0
    for i in range(20):
        bill = {
            "bill_name": f"Bill from {random.choice(vendors)}",
            "bill_number": f"BILL-{1000 + i}",
            "total_amount": round(random.uniform(100, 5000), 2),
            "bill_date": (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d"),
            "transaction_type": "OUT",
            "description": random.choice(descriptions),
            "vendor_name": random.choice(vendors),
            "executive_id": random.choice(created_executives)["id"],
            "tag_id": random.choice(created_tags)["id"],
        }

        response = requests.post(
            f"{BASE_URL}/expenses/",
            json=bill,
            headers={"Content-Type": "application/json"},
        )
        if response.status_code in (200, 201):
            created_expenses += 1
            print(f"✓ Created bill: {bill['bill_name']} - ₹{bill['total_amount']}")

    # 4. Create some income transactions
    created_income = 0
    for i in range(5):
        transaction = {
            "transaction_type": "IN",
            "amount": round(random.uniform(5000, 20000), 2),
            "description": f"Monthly income {i+1}",
            "payment_mode": "bank_transfer",
            "executive_id": random.choice(created_executives)["id"],
        }

        response = requests.post(
            f"{BASE_URL}/wallet/transactions",
            json=transaction,
            headers={"Content-Type": "application/json"},
        )
        if response.status_code in (200, 201):
            created_income += 1
            print(f"✓ Created income: ₹{transaction['amount']}")

    print("\n✓ Test data creation complete!")
    print(f"  - Tags: {len(created_tags)}")
    print(f"  - Executives: {len(created_executives)}")
    print(f"  - Expenses: {created_expenses}")
    print(f"  - Income transactions: {created_income}")


if __name__ == "__main__":
    create_test_data()
