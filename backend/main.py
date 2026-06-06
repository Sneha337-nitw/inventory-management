from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, validator
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import os

app = FastAPI(title="Inventory & Order Management API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Database connection
# ─────────────────────────────────────────────

def _db_kwargs(cursor_factory=None):
    """Build psycopg2 connect kwargs from DATABASE_URL or individual env vars."""
    url = os.getenv("DATABASE_URL")
    if url:
        # Render provides postgres:// — psycopg2 needs postgresql://
        url = url.replace("postgres://", "postgresql://", 1)
        kwargs = {"dsn": url}
    else:
        kwargs = {
            "host": os.getenv("DB_HOST", "db"),
            "port": os.getenv("DB_PORT", "5432"),
            "dbname": os.getenv("DB_NAME", "inventory"),
            "user": os.getenv("DB_USER", "admin"),
            "password": os.getenv("DB_PASSWORD", "secret"),
        }
    if cursor_factory:
        kwargs["cursor_factory"] = cursor_factory
    return kwargs


def get_db():
    conn = psycopg2.connect(**_db_kwargs(cursor_factory=RealDictCursor))
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    import time
    for attempt in range(10):
        try:
            conn = psycopg2.connect(**_db_kwargs())
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    sku VARCHAR(100) UNIQUE NOT NULL,
                    price NUMERIC(10, 2) NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT NOW()
                );

                CREATE TABLE IF NOT EXISTS customers (
                    id SERIAL PRIMARY KEY,
                    full_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    phone VARCHAR(50),
                    created_at TIMESTAMP DEFAULT NOW()
                );

                CREATE TABLE IF NOT EXISTS orders (
                    id SERIAL PRIMARY KEY,
                    customer_id INTEGER NOT NULL REFERENCES customers(id),
                    total_amount NUMERIC(10, 2) NOT NULL,
                    status VARCHAR(50) DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT NOW()
                );

                CREATE TABLE IF NOT EXISTS order_items (
                    id SERIAL PRIMARY KEY,
                    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                    product_id INTEGER NOT NULL REFERENCES products(id),
                    quantity INTEGER NOT NULL,
                    unit_price NUMERIC(10, 2) NOT NULL
                );
            """)
            conn.commit()
            cur.close()
            conn.close()
            print("✅ Database initialized successfully.")
            return
        except Exception as e:
            print(f"⏳ Waiting for database... attempt {attempt+1}/10 ({e})")
            time.sleep(3)
    raise RuntimeError("❌ Could not connect to the database after 10 attempts.")


# ─────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────

class ProductCreate(BaseModel):
    name: str
    sku: str
    price: float
    quantity: int

    @validator("price")
    def price_positive(cls, v):
        if v < 0:
            raise ValueError("Price cannot be negative")
        return v

    @validator("quantity")
    def quantity_non_negative(cls, v):
        if v < 0:
            raise ValueError("Quantity cannot be negative")
        return v

class ProductUpdate(BaseModel):
    name: Optional[str]
    sku: Optional[str]
    price: Optional[float]
    quantity: Optional[int]

class CustomerCreate(BaseModel):
    full_name: str
    email: str
    phone: Optional[str] = None

class OrderItem(BaseModel):
    product_id: int
    quantity: int

    @validator("quantity")
    def quantity_positive(cls, v):
        if v <= 0:
            raise ValueError("Order quantity must be positive")
        return v

class OrderCreate(BaseModel):
    customer_id: int
    items: List[OrderItem]


# ─────────────────────────────────────────────
# Startup
# ─────────────────────────────────────────────

@app.on_event("startup")
def startup():
    init_db()


# ─────────────────────────────────────────────
# Root
# ─────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "Inventory & Order Management API is running 🚀"}


# ─────────────────────────────────────────────
# Products
# ─────────────────────────────────────────────

@app.post("/products", status_code=201)
def create_product(product: ProductCreate, db=Depends(get_db)):
    try:
        cur = db.cursor()
        cur.execute(
            "INSERT INTO products (name, sku, price, quantity) VALUES (%s, %s, %s, %s) RETURNING *",
            (product.name, product.sku, product.price, product.quantity)
        )
        new_product = cur.fetchone()
        db.commit()
        return dict(new_product)
    except psycopg2.errors.UniqueViolation:
        db.rollback()
        raise HTTPException(status_code=400, detail="SKU already exists")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/products")
def get_products(db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT * FROM products ORDER BY id")
    return [dict(r) for r in cur.fetchall()]


@app.get("/products/{product_id}")
def get_product(product_id: int, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    product = cur.fetchone()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(product)


@app.put("/products/{product_id}")
def update_product(product_id: int, product: ProductUpdate, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    existing = cur.fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")

    updates = {k: v for k, v in product.dict().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    if "quantity" in updates and updates["quantity"] < 0:
        raise HTTPException(status_code=400, detail="Quantity cannot be negative")
    if "price" in updates and updates["price"] < 0:
        raise HTTPException(status_code=400, detail="Price cannot be negative")

    set_clause = ", ".join(f"{k} = %s" for k in updates)
    values = list(updates.values()) + [product_id]

    try:
        cur.execute(f"UPDATE products SET {set_clause} WHERE id = %s RETURNING *", values)
        updated = cur.fetchone()
        db.commit()
        return dict(updated)
    except psycopg2.errors.UniqueViolation:
        db.rollback()
        raise HTTPException(status_code=400, detail="SKU already exists")


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT id FROM products WHERE id = %s", (product_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Product not found")
    cur.execute("DELETE FROM products WHERE id = %s", (product_id,))
    db.commit()


# ─────────────────────────────────────────────
# Customers
# ─────────────────────────────────────────────

@app.post("/customers", status_code=201)
def create_customer(customer: CustomerCreate, db=Depends(get_db)):
    try:
        cur = db.cursor()
        cur.execute(
            "INSERT INTO customers (full_name, email, phone) VALUES (%s, %s, %s) RETURNING *",
            (customer.full_name, customer.email, customer.phone)
        )
        new_customer = cur.fetchone()
        db.commit()
        return dict(new_customer)
    except psycopg2.errors.UniqueViolation:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already exists")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/customers")
def get_customers(db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT * FROM customers ORDER BY id")
    return [dict(r) for r in cur.fetchall()]


@app.get("/customers/{customer_id}")
def get_customer(customer_id: int, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
    customer = cur.fetchone()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return dict(customer)


@app.delete("/customers/{customer_id}", status_code=204)
def delete_customer(customer_id: int, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT id FROM customers WHERE id = %s", (customer_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Customer not found")
    cur.execute("DELETE FROM customers WHERE id = %s", (customer_id,))
    db.commit()


# ─────────────────────────────────────────────
# Orders
# ─────────────────────────────────────────────

@app.post("/orders", status_code=201)
def create_order(order: OrderCreate, db=Depends(get_db)):
    cur = db.cursor()

    # Validate customer
    cur.execute("SELECT id FROM customers WHERE id = %s", (order.customer_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Customer not found")

    total_amount = 0.0
    items_data = []

    # Validate products and stock
    for item in order.items:
        cur.execute("SELECT * FROM products WHERE id = %s", (item.product_id,))
        product = cur.fetchone()
        if not product:
            raise HTTPException(status_code=404, detail=f"Product ID {item.product_id} not found")
        if product["quantity"] < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for '{product['name']}'. Available: {product['quantity']}, Requested: {item.quantity}"
            )
        total_amount += float(product["price"]) * item.quantity
        items_data.append((item.product_id, item.quantity, float(product["price"])))

    try:
        # Create the order
        cur.execute(
            "INSERT INTO orders (customer_id, total_amount) VALUES (%s, %s) RETURNING *",
            (order.customer_id, round(total_amount, 2))
        )
        new_order = cur.fetchone()
        order_id = new_order["id"]

        # Insert order items and reduce stock
        for product_id, quantity, unit_price in items_data:
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
                (order_id, product_id, quantity, unit_price)
            )
            cur.execute(
                "UPDATE products SET quantity = quantity - %s WHERE id = %s",
                (quantity, product_id)
            )

        db.commit()

        result = dict(new_order)
        result["items"] = [{"product_id": pid, "quantity": qty, "unit_price": up} for pid, qty, up in items_data]
        return result

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/orders")
def get_orders(db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT o.*, c.full_name as customer_name, c.email as customer_email
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        ORDER BY o.id DESC
    """)
    orders = [dict(r) for r in cur.fetchall()]
    for order in orders:
        cur.execute("""
            SELECT oi.*, p.name as product_name, p.sku
            FROM order_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = %s
        """, (order["id"],))
        order["items"] = [dict(i) for i in cur.fetchall()]
    return orders


@app.get("/orders/{order_id}")
def get_order(order_id: int, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT o.*, c.full_name as customer_name, c.email as customer_email
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        WHERE o.id = %s
    """, (order_id,))
    order = cur.fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    result = dict(order)
    cur.execute("""
        SELECT oi.*, p.name as product_name, p.sku
        FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = %s
    """, (order_id,))
    result["items"] = [dict(i) for i in cur.fetchall()]
    return result


@app.delete("/orders/{order_id}", status_code=204)
def delete_order(order_id: int, db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT id FROM orders WHERE id = %s", (order_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Order not found")

    # Restore stock
    cur.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
    items = cur.fetchall()
    for item in items:
        cur.execute(
            "UPDATE products SET quantity = quantity + %s WHERE id = %s",
            (item["quantity"], item["product_id"])
        )

    cur.execute("DELETE FROM orders WHERE id = %s", (order_id,))
    db.commit()


# ─────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────

@app.get("/dashboard")
def get_dashboard(db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("SELECT COUNT(*) as total FROM products")
    total_products = cur.fetchone()["total"]

    cur.execute("SELECT COUNT(*) as total FROM customers")
    total_customers = cur.fetchone()["total"]

    cur.execute("SELECT COUNT(*) as total FROM orders")
    total_orders = cur.fetchone()["total"]

    cur.execute("SELECT * FROM products WHERE quantity <= 5 ORDER BY quantity ASC")
    low_stock = [dict(r) for r in cur.fetchall()]

    cur.execute("SELECT COALESCE(SUM(total_amount), 0) as revenue FROM orders")
    total_revenue = float(cur.fetchone()["revenue"])

    return {
        "total_products": total_products,
        "total_customers": total_customers,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "low_stock_products": low_stock
    }
