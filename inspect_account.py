
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import connection

tables = [
    "categories",
    "food_items",
    "daily_menus",
    "carts",
    "cart_items",
    "orders",
    "order_items",
    "payments",
    "payment_events",
    "refunds",
    "idempotency_keys",
    "notifications",
]

with connection.cursor() as cursor:
    for table in tables:
        print(f"\n{'=' * 50}")
        print(f"TABLE: {table}")
        print("=" * 50)

        columns = connection.introspection.get_table_description(
            cursor, table
        )

        print("\nCOLUMNS:")
        for column in columns:
            print(
                f"Name: {column.name}, "
                f"Type: {column.type_code}, "
                f"Null: {column.null_ok}"
            )

        constraints = connection.introspection.get_constraints(
            cursor, table
        )

        print("\nCONSTRAINTS:")
        for name, details in constraints.items():
            if details.get("primary_key"):
                print("PRIMARY KEY:", details["columns"])
            elif details.get("unique"):
                print("UNIQUE:", details["columns"])
            elif details.get("foreign_key"):
                print(
                    "FOREIGN KEY:",
                    details["columns"],
                    "REFERENCES:",
                    details["foreign_key"]
                )
