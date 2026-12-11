"""
Creates a sample e-commerce SQLite database.
Run this once: python setup_db.py
"""

import sqlite3

def create_database():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    # Create tables
    cursor.executescript("""
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;

        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL
        );

        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            city TEXT NOT NULL,
            joined_date TEXT NOT NULL
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id),
            FOREIGN KEY (product_id) REFERENCES orders(id)
        );
    """)

    # Insert sample products
    products = [
        (1, "Wireless Mouse", "Electronics", 599, 45),
        (2, "Mechanical Keyboard", "Electronics", 2499, 30),
        (3, "USB-C Hub", "Electronics", 1299, 25),
        (4, "Notebook Pack", "Stationery", 199, 100),
        (5, "Desk Lamp", "Home", 899, 40),
        (6, "Water Bottle", "Home", 349, 60),
        (7, "Backpack", "Accessories", 1499, 35),
        (8, "Phone Stand", "Accessories", 299, 50),
        (9, "Webcam HD", "Electronics", 1899, 20),
        (10, "Pen Set", "Stationery", 149, 80),
    ]
    cursor.executemany(
        "INSERT INTO products VALUES (?, ?, ?, ?, ?)", products
    )

    # Insert sample customers
    customers = [
        (1, "Arjun", "arjun@email.com", "Chennai", "2024-01-15"),
        (2, "Priya", "priya@email.com", "Mumbai", "2024-02-20"),
        (3, "Rahul", "rahul@email.com", "Delhi", "2024-03-10"),
        (4, "Sneha", "sneha@email.com", "Bangalore", "2024-04-05"),
        (5, "Vikram", "vikram@email.com", "Chennai", "2024-05-12"),
        (6, "Anita", "anita@email.com", "Mumbai", "2024-06-18"),
        (7, "Karthik", "karthik@email.com", "Hyderabad", "2024-07-22"),
        (8, "Deepa", "deepa@email.com", "Chennai", "2024-08-30"),
    ]
    cursor.executemany(
        "INSERT INTO customers VALUES (?, ?, ?, ?, ?)", customers
    )

    # Insert sample orders (spread across dates and statuses)
    orders = [
        (1, 1, 2, 1, "2024-09-01", "delivered"),
        (2, 2, 1, 2, "2024-09-03", "delivered"),
        (3, 1, 5, 1, "2024-09-05", "delivered"),
        (4, 3, 3, 1, "2024-09-07", "shipped"),
        (5, 4, 7, 1, "2024-09-10", "delivered"),
        (6, 5, 2, 1, "2024-09-12", "delivered"),
        (7, 2, 9, 1, "2024-09-15", "cancelled"),
        (8, 6, 4, 3, "2024-09-18", "delivered"),
        (9, 1, 8, 2, "2024-09-20", "shipped"),
        (10, 7, 6, 1, "2024-09-22", "delivered"),
        (11, 3, 1, 1, "2024-09-25", "delivered"),
        (12, 8, 10, 5, "2024-09-28", "delivered"),
        (13, 5, 3, 1, "2024-10-01", "shipped"),
        (14, 4, 5, 2, "2024-10-05", "delivered"),
        (15, 2, 7, 1, "2024-10-08", "delivered"),
        (16, 6, 2, 1, "2024-10-12", "cancelled"),
        (17, 1, 9, 1, "2024-10-15", "delivered"),
        (18, 8, 1, 3, "2024-10-18", "shipped"),
        (19, 3, 6, 2, "2024-10-20", "delivered"),
        (20, 7, 4, 4, "2024-10-25", "delivered"),
    ]
    cursor.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", orders
    )

    conn.commit()
    conn.close()
    print("Database 'store.db' created with 10 products, 8 customers, 20 orders.")


if __name__ == "__main__":
    create_database()