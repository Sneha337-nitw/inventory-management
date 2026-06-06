# 📦 Inventory & Order Management System

A full-stack inventory system built with **FastAPI + Streamlit + PostgreSQL**, containerized with **Docker Compose**.

---

## 🗂️ Project Structure

```
inventory-system/
├── backend/
│   ├── main.py               ← FastAPI backend (ALL APIs)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── app.py                ← Streamlit frontend (UI)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── docker-compose.yml        ← Runs all 3 services
├── .env                      ← DB credentials (don't commit)
├── .gitignore
└── README.md
```

---

## 🚀 How to Run (Step-by-Step)

### Prerequisites
- Install [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Make sure Docker is running (check system tray)

### Step 1 — Clone / open the project
Open your terminal inside the `inventory-system/` folder.

### Step 2 — Configure environment
Edit `.env` if you want different credentials (optional):
```
DB_NAME=inventory
DB_USER=admin
DB_PASSWORD=secret123
```

### Step 3 — Build and start all services
```bash
docker-compose up --build
```

This will:
1. Pull PostgreSQL image
2. Build the FastAPI backend image
3. Build the Streamlit frontend image
4. Start all 3 containers

### Step 4 — Open the apps

| Service   | URL                        |
|-----------|----------------------------|
| Frontend  | http://localhost:8501       |
| Backend API | http://localhost:8000    |
| API Docs  | http://localhost:8000/docs  |

### Step 5 — Stop everything
```bash
docker-compose down
```
To also delete the database volume:
```bash
docker-compose down -v
```

---

## 🧩 API Endpoints

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /products | Create product |
| GET | /products | List all products |
| GET | /products/{id} | Get product by ID |
| PUT | /products/{id} | Update product |
| DELETE | /products/{id} | Delete product |

### Customers
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /customers | Create customer |
| GET | /customers | List all customers |
| GET | /customers/{id} | Get customer by ID |
| DELETE | /customers/{id} | Delete customer |

### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /orders | Create order |
| GET | /orders | List all orders |
| GET | /orders/{id} | Get order by ID |
| DELETE | /orders/{id} | Cancel order |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /dashboard | Get summary stats |

---

## ✅ Business Rules Implemented
- SKU must be unique per product
- Email must be unique per customer
- Product quantity cannot go negative
- Orders blocked if insufficient stock
- Stock auto-reduces when an order is placed
- Stock auto-restores when an order is cancelled
- Order total is auto-calculated on backend

---

## 🛠️ Tech Stack
- **Backend**: Python 3.11, FastAPI, psycopg2
- **Frontend**: Python 3.11, Streamlit
- **Database**: PostgreSQL 15
- **Container**: Docker, Docker Compose
