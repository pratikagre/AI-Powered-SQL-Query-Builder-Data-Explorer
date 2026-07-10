import os
import sqlite3
from datetime import datetime, timedelta

def create_sample_database(db_path: str):
    """
    Creates an SQLite database at db_path with tables:
    customers, products, orders, order_items, reviews.
    Populates it with rich, realistic mock data for testing.
    """
    # Ensure target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    
    # If database already exists, remove it to start fresh
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except Exception:
            pass

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Create Customers Table
    cursor.execute("""
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        country TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    # 2. Create Products Table
    cursor.execute("""
    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        price REAL NOT NULL,
        stock INTEGER NOT NULL
    );
    """)

    # 3. Create Orders Table
    cursor.execute("""
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        status TEXT NOT NULL,
        total_amount REAL NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
    );
    """)

    # 4. Create Order Items Table
    cursor.execute("""
    CREATE TABLE order_items (
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products (product_id)
    );
    """)

    # 5. Create Reviews Table
    cursor.execute("""
    CREATE TABLE reviews (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        customer_id INTEGER NOT NULL,
        rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
        comment TEXT,
        review_date TEXT NOT NULL,
        FOREIGN KEY (product_id) REFERENCES products (product_id),
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
    );
    """)

    # --- Insert Sample Data ---
    
    # Customers
    customers_data = [
        ("Alice Smith", "alice@example.com", "USA", "2025-01-15 10:00:00"),
        ("Bob Jones", "bob@example.com", "Canada", "2025-02-20 11:30:00"),
        ("Charlie Brown", "charlie@example.com", "UK", "2025-03-05 09:15:00"),
        ("Diana Prince", "diana@example.com", "USA", "2025-04-12 14:00:00"),
        ("Evan Wright", "evan@example.com", "Germany", "2025-05-18 16:45:00"),
        ("Fiona Gallagher", "fiona@example.com", "Ireland", "2025-06-01 10:20:00"),
        ("George Costanza", "george@example.com", "USA", "2025-06-10 12:00:00"),
        ("Hannah Abbott", "hannah@example.com", "UK", "2025-06-15 08:30:00"),
    ]
    cursor.executemany(
        "INSERT INTO customers (name, email, country, created_at) VALUES (?, ?, ?, ?)",
        customers_data
    )

    # Products
    products_data = [
        ("Wireless Noise-Canceling Headphones", "Electronics", 199.99, 45),
        ("Ergonomic Office Chair", "Furniture", 249.99, 20),
        ("Stainless Steel Water Bottle", "Kitchen", 24.99, 120),
        ("Mechanical Gaming Keyboard", "Electronics", 89.99, 60),
        ("Organic Cotton T-Shirt", "Apparel", 19.99, 200),
        ("USB-C Fast Charger", "Electronics", 15.99, 150),
        ("Non-Stick Frying Pan", "Kitchen", 39.99, 35),
        ("Leather Bi-Fold Wallet", "Apparel", 45.00, 50),
    ]
    cursor.executemany(
        "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
        products_data
    )

    # Base date for order calculations (let's anchor to current local date: 2026-07-10)
    base_date = datetime(2026, 7, 10, 12, 0, 0)
    
    # Let's create orders. We want some in the last 30 days, some older.
    # Orders within last 30 days (June 10, 2026 to July 10, 2026)
    # Orders older than 30 days (May 2026, etc.)
    orders_data = [
        # Customer 1 (Alice)
        (1, (base_date - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 215.98),
        (1, (base_date - timedelta(days=25)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 199.99),
        (1, (base_date - timedelta(days=45)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 24.99), # older
        # Customer 2 (Bob)
        (2, (base_date - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"), "Shipped", 249.99),
        (2, (base_date - timedelta(days=12)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 31.98),
        # Customer 3 (Charlie)
        (3, (base_date - timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 109.98),
        # Customer 4 (Diana)
        (4, (base_date - timedelta(days=15)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 39.99),
        (4, (base_date - timedelta(days=50)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 199.99), # older
        # Customer 5 (Evan)
        (5, (base_date - timedelta(days=28)).strftime("%Y-%m-%d %H:%M:%S"), "Processing", 89.99),
        # Customer 6 (Fiona)
        (6, (base_date - timedelta(days=35)).strftime("%Y-%m-%d %H:%M:%S"), "Completed", 45.00), # older
    ]
    cursor.executemany(
        "INSERT INTO orders (customer_id, order_date, status, total_amount) VALUES (?, ?, ?, ?)",
        orders_data
    )

    # Order Items: (order_id, product_id, quantity, unit_price)
    order_items_data = [
        # Order 1 (Alice - 215.98): 1 USB-C Charger (15.99) + 1 Headphones (199.99)
        (1, 6, 1, 15.99),
        (1, 1, 1, 199.99),
        # Order 2 (Alice - 199.99): 1 Headphones (199.99)
        (2, 1, 1, 199.99),
        # Order 3 (Alice - 24.99): 1 Water Bottle (24.99)
        (3, 3, 1, 24.99),
        # Order 4 (Bob - 249.99): 1 Office Chair (249.99)
        (4, 2, 1, 249.99),
        # Order 5 (Bob - 31.98): 2 USB-C Chargers (15.99)
        (5, 6, 2, 15.99),
        # Order 6 (Charlie - 109.98): 1 Keyboard (89.99) + 1 T-Shirt (19.99)
        (6, 4, 1, 89.99),
        (6, 5, 1, 19.99),
        # Order 7 (Diana - 39.99): 1 Frying Pan (39.99)
        (7, 7, 1, 39.99),
        # Order 8 (Diana - 199.99): 1 Headphones (199.99)
        (8, 1, 1, 199.99),
        # Order 9 (Evan - 89.99): 1 Keyboard (89.99)
        (9, 4, 1, 89.99),
        # Order 10 (Fiona - 45.00): 1 Wallet (45.00)
        (10, 8, 1, 45.00),
    ]
    cursor.executemany(
        "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
        order_items_data
    )

    # Reviews
    reviews_data = [
        (1, 1, 5, "Amazing sound quality and battery life!", (base_date - timedelta(days=4)).strftime("%Y-%m-%d %H:%M:%S")),
        (2, 2, 4, "Very comfortable, but assembly took some time.", (base_date - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")),
        (3, 3, 5, "Keeps water cold all day long.", (base_date - timedelta(days=44)).strftime("%Y-%m-%d %H:%M:%S")),
        (1, 4, 4, "Key switches feel great, nice RGB lighting.", (base_date - timedelta(days=8)).strftime("%Y-%m-%d %H:%M:%S")),
        (1, 6, 3, "Charger works fine but gets a bit warm.", (base_date - timedelta(days=23)).strftime("%Y-%m-%d %H:%M:%S")),
    ]
    cursor.executemany(
        "INSERT INTO reviews (product_id, customer_id, rating, comment, review_date) VALUES (?, ?, ?, ?, ?)",
        reviews_data
    )

    conn.commit()
    conn.close()
    print(f"Sample SQLite database successfully created at: {db_path}")

if __name__ == "__main__":
    import sys
    db_file = sys.argv[1] if len(sys.argv) > 1 else os.path.join("data", "sandbox_ecommerce.db")
    create_sample_database(db_file)
