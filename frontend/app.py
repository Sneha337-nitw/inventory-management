import streamlit as st
import requests
import pandas as pd
import os
from datetime import datetime

API_BASE = os.getenv("API_BASE_URL", "http://backend:8000")

st.set_page_config(
    page_title="Inventory Manager",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if "page" not in st.session_state:
    st.session_state.page = "home"
if "order_items" not in st.session_state:
    st.session_state.order_items = []

# ─────────────────────────────────────────────
# Design system  (refined, professional palette)
#   Primary:    Indigo  #4f46e5
#   Accent:     Violet  #7c3aed
#   Success:    #10b981   Warning: #f59e0b   Danger: #ef4444
#   Surface:    #ffffff  / Muted: #f8fafc / Border: #e5e7eb
#   Text:       #0f172a  / Muted text: #64748b
# ─────────────────────────────────────────────

BASE_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #f7f8fb;
        --surface: #ffffff;
        --surface-2: #f8fafc;
        --border: #e5e7eb;
        --text: #0f172a;
        --muted: #64748b;
        --primary: #4f46e5;
        --primary-600: #4338ca;
        --primary-50: #eef2ff;
        --accent: #7c3aed;
        --success: #10b981;
        --warning: #f59e0b;
        --danger: #ef4444;
        --shadow-sm: 0 1px 2px rgba(15,23,42,.05);
        --shadow-md: 0 4px 14px rgba(15,23,42,.06);
        --shadow-lg: 0 12px 32px rgba(15,23,42,.10);
        --radius: 14px;
    }

    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: var(--bg) !important;
        color: var(--text);
    }

    header[data-testid="stHeader"], [data-testid="stDecoration"] {
        background: transparent !important;
        height: 0 !important;
    }

    [data-testid="stAppViewContainer"],
    [data-testid="stAppViewBlockContainer"],
    .main, section.main {
        background: var(--bg) !important;
    }

    .block-container {
        padding-top: 2.2rem !important;
        max-width: 1280px;
    }

    /* Sidebar */
    [data-testid="stSidebar"] > div {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%) !important;
        border-right: none !important;
    }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
    [data-testid="stSidebar"] h2 { color: #ffffff !important; font-weight: 700 !important; }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.08) !important; }
    [data-testid="stSidebar"] code {
        background: rgba(124,58,237,.18) !important;
        color: #c4b5fd !important;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 10px 12px;
        border-radius: 10px;
        margin-bottom: 4px;
        transition: background .15s;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: rgba(255,255,255,.05);
    }

    /* Page header */
    .page-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 1.5rem;
        padding-bottom: 1rem;
        border-bottom: 1px solid var(--border);
    }
    .page-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--text);
        letter-spacing: -0.02em;
        margin: 0;
    }
    .page-subtitle {
        color: var(--muted);
        font-size: 0.95rem;
        margin-top: 4px;
    }
    .page-eyebrow {
        font-size: .72rem;
        text-transform: uppercase;
        letter-spacing: .12em;
        color: var(--primary);
        font-weight: 700;
        margin-bottom: 4px;
    }

    /* Section header (used inline by older code) */
    .section-header {
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--text);
        margin: 1.5rem 0 1rem;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .section-header::before {
        content: "";
        width: 4px; height: 18px;
        background: linear-gradient(180deg, var(--primary), var(--accent));
        border-radius: 4px;
    }

    /* Metric cards */
    .metric-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 22px 24px;
        box-shadow: var(--shadow-sm);
        transition: transform .18s, box-shadow .18s;
        position: relative;
        overflow: hidden;
    }
    .metric-card::before {
        content: "";
        position: absolute; top: 0; left: 0; right: 0; height: 3px;
        background: linear-gradient(90deg, var(--primary), var(--accent));
        opacity: .9;
    }
    .metric-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
    .metric-label {
        color: var(--muted);
        font-size: .72rem;
        text-transform: uppercase;
        letter-spacing: .1em;
        font-weight: 600;
        margin-bottom: 6px;
        display: flex; align-items: center; gap: 6px;
    }
    .metric-value {
        color: var(--text);
        font-size: 2rem;
        font-weight: 700;
        line-height: 1.1;
        letter-spacing: -0.02em;
    }
    .metric-hint { color: var(--muted); font-size: .78rem; margin-top: 6px; }

    /* Buttons */
    .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
        background: var(--primary) !important;
        color: #ffffff !important;
        border: 1px solid var(--primary) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: .55rem 1.25rem !important;
        box-shadow: var(--shadow-sm) !important;
        transition: all .15s ease !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
        background: var(--primary-600) !important;
        border-color: var(--primary-600) !important;
        transform: translateY(-1px) !important;
        box-shadow: var(--shadow-md) !important;
    }
    .stButton > button:focus { box-shadow: 0 0 0 3px rgba(79,70,229,.25) !important; }

    /* Inputs */
    input, select, textarea, .stNumberInput input, .stTextInput input {
        background-color: var(--surface) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        color: var(--text) !important;
    }
    .stTextInput input:focus, .stNumberInput input:focus, .stSelectbox div[data-baseweb="select"] > div:focus-within {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 3px rgba(79,70,229,.15) !important;
    }
    .stSelectbox div[data-baseweb="select"] > div {
        background: var(--surface) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
    }
    label, .stTextInput label, .stNumberInput label, .stSelectbox label {
        color: var(--text) !important;
        font-weight: 500 !important;
        font-size: .85rem !important;
    }

    /* Forms / cards */
    [data-testid="stForm"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.5rem !important;
        box-shadow: var(--shadow-sm);
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--surface) !important;
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 5px;
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        font-weight: 600;
        color: var(--muted) !important;
        background: transparent !important;
        padding: 8px 18px !important;
    }
    .stTabs [aria-selected="true"] {
        background: var(--primary-50) !important;
        color: var(--primary) !important;
    }

    /* DataFrame */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid var(--border);
        box-shadow: var(--shadow-sm);
    }

    /* Expanders */
    [data-testid="stExpander"] {
        background: var(--surface);
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        box-shadow: var(--shadow-sm);
        margin-bottom: 10px;
    }
    [data-testid="stExpander"] summary { font-weight: 600; }

    /* Alerts: keep readable text */
    [data-testid="stAlert"] {
        border-radius: 10px;
        border: 1px solid var(--border);
    }
    [data-testid="stAlert"] * { color: var(--text) !important; }

    /* Status pills */
    .pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: .72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: .05em;
    }
    .pill-success { background: #ecfdf5; color: #047857; }
    .pill-warning { background: #fffbeb; color: #b45309; }
    .pill-danger  { background: #fef2f2; color: #b91c1c; }
    .pill-info    { background: var(--primary-50); color: var(--primary); }

    /* Total bar */
    .total-bar {
        background: linear-gradient(135deg, var(--primary), var(--accent));
        color: #ffffff;
        padding: 16px 22px;
        border-radius: 12px;
        font-weight: 700;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 1.15rem;
        box-shadow: var(--shadow-md);
        margin: 14px 0;
    }
    .total-bar small { color: rgba(255,255,255,.85); font-weight: 500; font-size: .8rem; }
</style>
"""

st.markdown(BASE_CSS, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# API helpers  (unchanged — same backend contract)
# ─────────────────────────────────────────────

def _err(e):
    try:
        return e.response.json().get("detail", str(e))
    except Exception:
        return str(e)

def api_get(path):
    try:
        r = requests.get(f"{API_BASE}{path}", timeout=8)
        r.raise_for_status()
        return r.json(), None
    except requests.exceptions.ConnectionError:
        return None, "Cannot connect to backend. Make sure your API service is running."
    except requests.exceptions.HTTPError as e:
        return None, f"API Error: {_err(e)}"
    except Exception as e:
        return None, str(e)

def api_post(path, data):
    try:
        r = requests.post(f"{API_BASE}{path}", json=data, timeout=8)
        r.raise_for_status()
        return r.json(), None
    except requests.exceptions.HTTPError as e:
        return None, _err(e)
    except Exception as e:
        return None, str(e)

def api_put(path, data):
    try:
        r = requests.put(f"{API_BASE}{path}", json=data, timeout=8)
        r.raise_for_status()
        return r.json(), None
    except requests.exceptions.HTTPError as e:
        return None, _err(e)
    except Exception as e:
        return None, str(e)

def api_delete(path):
    try:
        r = requests.delete(f"{API_BASE}{path}", timeout=8)
        r.raise_for_status()
        return True, None
    except requests.exceptions.HTTPError as e:
        return False, _err(e)
    except Exception as e:
        return False, str(e)


def go(page):
    st.session_state.page = page
    st.rerun()


def page_header(eyebrow, title, subtitle=""):
    st.markdown(
        f"""
        <div class="page-header">
          <div>
            <div class="page-eyebrow">{eyebrow}</div>
            <h1 class="page-title">{title}</h1>
            {f'<div class="page-subtitle">{subtitle}</div>' if subtitle else ''}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label, value):
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """


def status_pill(status):
    s = (status or "").lower()
    cls = {
        "completed": "pill-success", "paid": "pill-success", "delivered": "pill-success",
        "pending": "pill-warning", "processing": "pill-warning",
        "cancelled": "pill-danger", "canceled": "pill-danger", "failed": "pill-danger",
    }.get(s, "pill-info")
    return f'<span class="pill {cls}">{(status or "—").upper()}</span>'


# ─────────────────────────────────────────────
# LANDING PAGE
# ─────────────────────────────────────────────

if st.session_state.page == "home":
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
            .stApp { background: linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%) !important; }
            [data-testid="stAppViewContainer"] { background: transparent !important; }

            .hero-wrap { text-align:center; padding: 3.5rem 0 2.5rem; }
            .hero-app-name {
                font-size: 3.8rem;
                font-weight: 800;
                color: #0f172a;
                letter-spacing: -0.04em;
                line-height: 1.1;
                margin: 0 0 0.6rem;
            }
            .hero-tagline {
                font-size: 1.6rem;
                font-weight: 600;
                color: #334155;
                margin: 0 0 0.5rem;
                letter-spacing: -0.01em;
            }
            .hero-tagline span {
                background: linear-gradient(90deg, #4f46e5, #7c3aed);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            .hero-sub {
                font-size: 1rem;
                color: #64748b;
                margin: 0 auto;
                max-width: 520px;
                line-height: 1.6;
            }

            /* Nav cards — same dark colour as sidebar */
            .stButton > button {
                height: 160px !important;
                font-size: 1.1rem !important;
                font-weight: 700 !important;
                letter-spacing: 0.01em !important;
                border: none !important;
                border-radius: 18px !important;
                background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%) !important;
                color: #f1f5f9 !important;
                box-shadow: 0 8px 28px rgba(15,23,42,.30), 0 2px 6px rgba(15,23,42,.18) !important;
                transition: all .2s ease !important;
            }
            .stButton > button:hover {
                background: linear-gradient(180deg, #334155 0%, #1e293b 100%) !important;
                color: #ffffff !important;
                transform: translateY(-6px) !important;
                box-shadow: 0 20px 48px rgba(15,23,42,.38), 0 4px 12px rgba(15,23,42,.22) !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="hero-wrap">
            <h1 class="hero-app-name">Inventory Management System</h1>
            <p class="hero-tagline">Run your inventory <span>professionally</span></p>
            <p class="hero-sub">A clean, fast workspace for managing products, customers and orders — all in one place.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4, gap="large")
    with c1:
        if st.button("Dashboard", key="nav_dashboard", use_container_width=True):
            go("dashboard")
    with c2:
        if st.button("Products", key="nav_products", use_container_width=True):
            go("products")
    with c3:
        if st.button("Customers", key="nav_customers", use_container_width=True):
            go("customers")
    with c4:
        if st.button("Orders", key="nav_orders", use_container_width=True):
            go("orders")


# ─────────────────────────────────────────────
# INNER PAGES
# ─────────────────────────────────────────────

else:
    with st.sidebar:
        st.markdown("## Inventory")
        st.markdown("<div style='color:#94a3b8;font-size:.8rem;margin-top:-8px;margin-bottom:12px;'>Management Suite</div>", unsafe_allow_html=True)
        st.markdown("---")

        page_options = [
            ("Dashboard", "dashboard"),
            ("Products",  "products"),
            ("Customers", "customers"),
            ("Orders",    "orders"),
        ]
        labels = [p[0] for p in page_options]
        values = [p[1] for p in page_options]
        try:
            idx = values.index(st.session_state.page)
        except ValueError:
            idx = 0

        selected = st.radio("Navigate", labels, index=idx, label_visibility="collapsed")
        new_page = values[labels.index(selected)]
        if new_page != st.session_state.page:
            st.session_state.page = new_page
            st.rerun()

        st.markdown("---")
        if st.button("Back to Home", use_container_width=True, key="side_home"):
            go("home")


    # ── DASHBOARD ──
    if st.session_state.page == "dashboard":
        page_header("Overview", "Dashboard", "Key metrics across your inventory")

        data, err = api_get("/dashboard")
        if err:
            st.error(err)
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.markdown(metric_card("Total Products", data["total_products"]), unsafe_allow_html=True)
            c2.markdown(metric_card("Total Customers", data["total_customers"]), unsafe_allow_html=True)
            c3.markdown(metric_card("Total Orders", data["total_orders"]), unsafe_allow_html=True)
            c4.markdown(metric_card("Total Revenue", f"₹{data['total_revenue']:,.2f}"), unsafe_allow_html=True)

            st.markdown("<div class='section-header'>Low Stock Alerts (≤ 5 units)</div>", unsafe_allow_html=True)
            low_stock = data.get("low_stock_products", [])
            if low_stock:
                df = pd.DataFrame(low_stock)[["id", "name", "sku", "price", "quantity"]]
                df.columns = ["ID", "Product", "SKU", "Price (₹)", "Stock"]
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.success("All products are well-stocked. Great job!")

    # ── PRODUCTS ──
    elif st.session_state.page == "products":
        page_header("Catalog", "Products", "Add, update or remove products")

        tab1, tab2, tab3 = st.tabs(["All Products", "Add Product", "Update Product"])

        with tab1:
            products, err = api_get("/products")
            if err:
                st.error(err)
            elif not products:
                st.info("No products yet. Add one in the 'Add Product' tab.")
            else:
                df = pd.DataFrame(products)[["id", "name", "sku", "price", "quantity", "created_at"]]
                df.columns = ["ID", "Name", "SKU", "Price (₹)", "Stock", "Created At"]
                st.dataframe(df, use_container_width=True, hide_index=True)

                st.markdown("<div class='section-header'>Delete Product</div>", unsafe_allow_html=True)
                col1, col2 = st.columns([3, 1])
                with col1:
                    del_id = st.number_input("Product ID to delete", min_value=1, step=1, key="del_prod", label_visibility="collapsed")
                with col2:
                    if st.button("Delete", key="btn_del_prod", use_container_width=True):
                        ok, err2 = api_delete(f"/products/{del_id}")
                        if ok:
                            st.success(f"Product #{del_id} deleted.")
                            st.rerun()
                        else:
                            st.error(err2)

        with tab2:
            with st.form("add_product_form"):
                st.markdown("#### New Product")
                name = st.text_input("Product Name *")
                sku = st.text_input("SKU / Code *")
                col1, col2 = st.columns(2)
                price = col1.number_input("Price (₹) *", min_value=0.0, step=0.01)
                quantity = col2.number_input("Quantity in Stock *", min_value=0, step=1)
                submitted = st.form_submit_button("Add Product")

            if submitted:
                if not name or not sku:
                    st.error("Name and SKU are required.")
                else:
                    result, err = api_post("/products", {
                        "name": name, "sku": sku,
                        "price": price, "quantity": quantity,
                    })
                    if err:
                        st.error(err)
                    else:
                        st.success(f"Product '{result['name']}' created with ID #{result['id']}")

        with tab3:
            products, err = api_get("/products")
            if err:
                st.error(err)
            elif products:
                prod_map = {f"#{p['id']} — {p['name']} ({p['sku']})": p for p in products}
                selected_label = st.selectbox("Select Product", list(prod_map.keys()))
                selected = prod_map[selected_label]

                with st.form("update_product_form"):
                    st.markdown(f"#### Updating: {selected['name']}")
                    new_name = st.text_input("Name", value=selected["name"])
                    new_sku = st.text_input("SKU", value=selected["sku"])
                    col1, col2 = st.columns(2)
                    new_price = col1.number_input("Price (₹)", value=float(selected["price"]), min_value=0.0, step=0.01)
                    new_qty = col2.number_input("Quantity", value=int(selected["quantity"]), min_value=0, step=1)
                    upd_submit = st.form_submit_button("Save Changes")

                if upd_submit:
                    result, err = api_put(f"/products/{selected['id']}", {
                        "name": new_name, "sku": new_sku,
                        "price": new_price, "quantity": new_qty,
                    })
                    if err:
                        st.error(err)
                    else:
                        st.success("Product updated successfully.")
            else:
                st.info("No products found.")

    # ── CUSTOMERS ──
    elif st.session_state.page == "customers":
        page_header("Directory", "Customers", "Manage your customer base")

        tab1, tab2 = st.tabs(["All Customers", "Add Customer"])

        with tab1:
            customers, err = api_get("/customers")
            if err:
                st.error(err)
            elif not customers:
                st.info("No customers yet. Add one in the 'Add Customer' tab.")
            else:
                df = pd.DataFrame(customers)[["id", "full_name", "email", "phone", "created_at"]]
                df.columns = ["ID", "Full Name", "Email", "Phone", "Created At"]
                st.dataframe(df, use_container_width=True, hide_index=True)

                st.markdown("<div class='section-header'>Delete Customer</div>", unsafe_allow_html=True)
                col1, col2 = st.columns([3, 1])
                with col1:
                    del_id = st.number_input("Customer ID to delete", min_value=1, step=1, key="del_cust", label_visibility="collapsed")
                with col2:
                    if st.button("Delete", key="btn_del_cust", use_container_width=True):
                        ok, err2 = api_delete(f"/customers/{del_id}")
                        if ok:
                            st.success(f"Customer #{del_id} deleted.")
                            st.rerun()
                        else:
                            st.error(err2)

        with tab2:
            with st.form("add_customer_form"):
                st.markdown("#### New Customer")
                full_name = st.text_input("Full Name *")
                email = st.text_input("Email Address *")
                phone = st.text_input("Phone Number")
                submitted = st.form_submit_button("Add Customer")

            if submitted:
                if not full_name or not email:
                    st.error("Full name and email are required.")
                else:
                    result, err = api_post("/customers", {
                        "full_name": full_name,
                        "email": email,
                        "phone": phone or None,
                    })
                    if err:
                        st.error(err)
                    else:
                        st.success(f"Customer '{result['full_name']}' added with ID #{result['id']}")

    # ── ORDERS ──
    elif st.session_state.page == "orders":
        page_header("Sales", "Orders", "Create new orders and review history")

        tab1, tab2 = st.tabs(["All Orders", "Create Order"])

        with tab1:
            orders, err = api_get("/orders")
            if err:
                st.error(err)
            elif not orders:
                st.info("No orders yet. Create one in the 'Create Order' tab.")
            else:
                for order in orders:
                    header = (
                        f"Order #{order['id']}  ·  {order['customer_name']}  ·  "
                        f"₹{float(order['total_amount']):,.2f}  ·  {order['status'].upper()}"
                    )
                    with st.expander(header):
                        col1, col2, col3 = st.columns(3)
                        col1.markdown(f"**Customer**<br>{order['customer_name']}", unsafe_allow_html=True)
                        col1.markdown(f"<small style='color:#64748b'>{order['customer_email']}</small>", unsafe_allow_html=True)
                        col2.markdown(f"**Total**<br>₹{float(order['total_amount']):,.2f}", unsafe_allow_html=True)
                        col2.markdown(f"<small style='color:#64748b'>{str(order['created_at'])[:19]}</small>", unsafe_allow_html=True)
                        col3.markdown("**Status**", unsafe_allow_html=True)
                        col3.markdown(status_pill(order["status"]), unsafe_allow_html=True)

                        if order.get("items"):
                            items_df = pd.DataFrame(order["items"])[
                                ["product_name", "sku", "quantity", "unit_price"]
                            ]
                            items_df.columns = ["Product", "SKU", "Qty", "Unit Price (₹)"]
                            st.dataframe(items_df, use_container_width=True, hide_index=True)

                        if st.button(f"Cancel Order #{order['id']}", key=f"del_order_{order['id']}"):
                            ok, err2 = api_delete(f"/orders/{order['id']}")
                            if ok:
                                st.success(f"Order #{order['id']} cancelled. Stock restored.")
                                st.rerun()
                            else:
                                st.error(err2)

        with tab2:
            customers, cerr = api_get("/customers")
            products, perr = api_get("/products")

            if cerr:
                st.error(cerr)
            elif perr:
                st.error(perr)
            elif not customers:
                st.warning("No customers found. Add a customer first.")
            elif not products:
                st.warning("No products found. Add a product first.")
            else:
                st.markdown("<div class='section-header'>Customer</div>", unsafe_allow_html=True)
                cust_map = {f"#{c['id']} — {c['full_name']} ({c['email']})": c["id"] for c in customers}
                selected_customer_label = st.selectbox("Select Customer", list(cust_map.keys()), label_visibility="collapsed")
                selected_customer_id = cust_map[selected_customer_label]

                st.markdown("<div class='section-header'>Add Items</div>", unsafe_allow_html=True)
                in_stock = [p for p in products if p["quantity"] > 0]
                if not in_stock:
                    st.warning("All products are out of stock.")
                else:
                    prod_map = {
                        f"#{p['id']} — {p['name']}  ·  SKU {p['sku']}  ·  Stock {p['quantity']}  ·  ₹{p['price']}": p
                        for p in in_stock
                    }

                    with st.form("add_item_form"):
                        col1, col2, col3 = st.columns([3, 1, 1])
                        with col1:
                            selected_prod_label = st.selectbox("Product", list(prod_map.keys()))
                        with col2:
                            qty = st.number_input("Quantity", min_value=1, step=1, value=1)
                        with col3:
                            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                            add_item = st.form_submit_button("Add Item", use_container_width=True)

                    if add_item:
                        prod = prod_map[selected_prod_label]
                        existing = next((i for i in st.session_state.order_items if i["product_id"] == prod["id"]), None)
                        total_requested = (existing["quantity"] if existing else 0) + qty
                        if total_requested > prod["quantity"]:
                            st.error(f"Only {prod['quantity']} units available for '{prod['name']}'")
                        else:
                            if existing:
                                existing["quantity"] = total_requested
                            else:
                                st.session_state.order_items.append({
                                    "product_id": prod["id"],
                                    "name": prod["name"],
                                    "quantity": qty,
                                    "unit_price": float(prod["price"]),
                                })
                            st.success(f"Added {qty} × {prod['name']}")

                    if st.session_state.order_items:
                        st.markdown("<div class='section-header'>Order Summary</div>", unsafe_allow_html=True)
                        summary_df = pd.DataFrame(st.session_state.order_items)[["name", "quantity", "unit_price"]]
                        summary_df["subtotal"] = summary_df["quantity"] * summary_df["unit_price"]
                        summary_df.columns = ["Product", "Qty", "Unit Price (₹)", "Subtotal (₹)"]
                        st.dataframe(summary_df, use_container_width=True, hide_index=True)

                        total = sum(i["quantity"] * i["unit_price"] for i in st.session_state.order_items)
                        st.markdown(
                            f"<div class='total-bar'><span><small>ORDER TOTAL</small></span>"
                            f"<span>₹{total:,.2f}</span></div>",
                            unsafe_allow_html=True,
                        )

                        col1, col2 = st.columns(2)
                        if col1.button("Place Order", type="primary", use_container_width=True):
                            payload = {
                                "customer_id": selected_customer_id,
                                "items": [
                                    {"product_id": i["product_id"], "quantity": i["quantity"]}
                                    for i in st.session_state.order_items
                                ],
                            }
                            result, err = api_post("/orders", payload)
                            if err:
                                st.error(err)
                            else:
                                st.success(f"Order #{result['id']} placed. Total: ₹{float(result['total_amount']):,.2f}")
                                st.session_state.order_items = []
                                st.rerun()

                        if col2.button("Clear Items", use_container_width=True):
                            st.session_state.order_items = []
                            st.rerun()
                    else:
                        st.info("Add at least one product to create an order.")
