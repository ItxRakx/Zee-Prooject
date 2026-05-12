import streamlit as st
import pandas as pd
from db.connection import get_connection, release_connection

st.set_page_config(page_title="Orders", page_icon="🛒", layout="wide")
st.title("🛒 Orders & Kitchen")
st.markdown("---")

@st.cache_data
def get_orders():
    conn = get_connection()
    query = """
        SELECT
            o.pos_reference_id          AS "POS Ref",
            cv.temp_customer_id         AS "Customer",
            rt.table_number             AS "Table",
            o.order_time                AS "Order Time",
            o.total_amount              AS "Total (Rs.)",
            o.order_status              AS "Status"
        FROM orders o
        JOIN customer_visit cv  ON o.visit_id  = cv.visit_id
        JOIN restaurant_table rt ON cv.table_id = rt.table_id
        ORDER BY o.order_time DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_order_items():
    conn = get_connection()
    query = """
        SELECT
            o.pos_reference_id          AS "POS Ref",
            oi.item_name                AS "Item",
            oi.quantity                 AS "Qty",
            oi.unit_price               AS "Unit Price",
            (oi.quantity * oi.unit_price) AS "Subtotal"
        FROM order_item oi
        JOIN orders o ON oi.order_id = o.order_id
        ORDER BY o.order_time DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_kitchen_orders():
    conn = get_connection()
    query = """
        SELECT
            o.pos_reference_id          AS "POS Ref",
            ko.status                   AS "Kitchen Status",
            ko.started_at               AS "Started",
            ko.completed_at             AS "Completed",
            ROUND(EXTRACT(EPOCH FROM (ko.completed_at - ko.started_at))/60) AS "Cook Time (mins)"
        FROM kitchen_order ko
        JOIN orders o ON ko.order_id = o.order_id
        ORDER BY ko.started_at DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

# ── KPIs ───────────────────────────────────────────────
df_orders = get_orders()
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Orders",     len(df_orders))
col2.metric("Total Revenue",    f"Rs. {df_orders['Total (Rs.)'].sum():,.0f}")
col3.metric("Avg Order Value",  f"Rs. {df_orders['Total (Rs.)'].mean():,.0f}")
col4.metric("Served Orders",    len(df_orders[df_orders["Status"] == "served"]))

# ── Orders Table ───────────────────────────────────────
st.markdown("---")
st.subheader("All Orders")

status_filter = st.selectbox("Filter by Status", ["All", "placed", "preparing", "ready", "served", "cancelled"])
if status_filter != "All":
    df_show = df_orders[df_orders["Status"] == status_filter]
else:
    df_show = df_orders

st.dataframe(df_show, use_container_width=True)

# ── Order Items ────────────────────────────────────────
st.markdown("---")
st.subheader("Order Items Breakdown")
df_items = get_order_items()

top_items = df_items.groupby("Item")["Qty"].sum().sort_values(ascending=False).reset_index()
top_items.columns = ["Item", "Total Ordered"]

col1, col2 = st.columns(2)
with col1:
    st.markdown("**All Order Items**")
    st.dataframe(df_items, use_container_width=True)
with col2:
    st.markdown("**Most Ordered Items**")
    st.dataframe(top_items, use_container_width=True)

# ── Kitchen ────────────────────────────────────────────
st.markdown("---")
st.subheader("Kitchen Status")
df_kitchen = get_kitchen_orders()
st.dataframe(df_kitchen, use_container_width=True)
