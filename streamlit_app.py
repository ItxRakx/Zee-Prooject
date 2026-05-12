import streamlit as st
import pandas as pd
from db.connection import get_connection, release_connection

st.set_page_config(
    page_title="Restaurant Dashboard",
    page_icon="🍽️",
    layout="wide"
)

# ── Custom CSS ─────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1e1e2e, #2a2a3e);
        border: 1px solid #3a3a5c;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        margin-bottom: 10px;
    }
    .metric-card h2 { color: #a78bfa; font-size: 2rem; margin: 0; }
    .metric-card p  { color: #94a3b8; font-size: 0.85rem; margin: 0; }

    .status-card {
        background: #1e1e2e;
        border-left: 4px solid #a78bfa;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 8px;
    }

    .section-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #e2e8f0;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

# ── Data Fetchers ──────────────────────────────────────
@st.cache_data
def get_overview_stats():
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM restaurant_table")
    total_tables = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM staff WHERE is_active = TRUE")
    total_staff = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM customer_visit")
    total_visits = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE order_status='served'")
    total_revenue = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM orders")
    total_orders = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM camera WHERE is_active=TRUE")
    active_cameras = cur.fetchone()[0]
    cur.close(); release_connection(conn)
    return total_tables, total_staff, total_visits, total_revenue, total_orders, active_cameras

@st.cache_data
def get_table_status():
    conn = get_connection()
    query = """
        SELECT rt.table_number, rt.seats, tse.status, tse.confidence
        FROM restaurant_table rt
        LEFT JOIN LATERAL (
            SELECT status, confidence FROM table_status_event
            WHERE table_id = rt.table_id
            ORDER BY timestamp DESC LIMIT 1
        ) tse ON TRUE
        ORDER BY rt.table_number
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

@st.cache_data
def get_recent_visits():
    conn = get_connection()
    query = """
        SELECT
            cv.temp_customer_id AS customer,
            rt.table_number,
            cv.party_size,
            cv.arrived_at,
            cv.left_at,
            s.name AS waiter,
            ROUND(EXTRACT(EPOCH FROM (cv.left_at - cv.arrived_at))/60) AS duration_mins
        FROM customer_visit cv
        JOIN restaurant_table rt ON cv.table_id = rt.table_id
        LEFT JOIN staff s ON cv.assigned_waiter_id = s.staff_id
        ORDER BY cv.arrived_at DESC LIMIT 10
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

@st.cache_data
def get_revenue_by_status():
    conn = get_connection()
    query = """
        SELECT order_status, ROUND(SUM(total_amount)::NUMERIC, 2) AS total
        FROM orders GROUP BY order_status ORDER BY total DESC
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

@st.cache_data
def get_visits_per_table():
    conn = get_connection()
    query = """
        SELECT rt.table_number, COUNT(cv.visit_id) AS visits
        FROM restaurant_table rt
        LEFT JOIN customer_visit cv ON rt.table_id = cv.table_id
        GROUP BY rt.table_number ORDER BY rt.table_number
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

@st.cache_data
def get_waiter_interactions():
    conn = get_connection()
    query = """
        SELECT s.name, COUNT(wi.interaction_id) AS interactions
        FROM staff s
        LEFT JOIN waiter_interaction wi ON s.staff_id = wi.staff_id
        WHERE s.role = 'waiter'
        GROUP BY s.name ORDER BY interactions DESC
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

@st.cache_data
def get_party_size_dist():
    conn = get_connection()
    query = """
        SELECT party_size, COUNT(*) AS visits
        FROM customer_visit GROUP BY party_size ORDER BY party_size
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

@st.cache_data
def get_top_items():
    conn = get_connection()
    query = """
        SELECT item_name, SUM(quantity) AS total_qty
        FROM order_item GROUP BY item_name ORDER BY total_qty DESC LIMIT 5
    """
    df = pd.read_sql(query, conn); release_connection(conn)
    return df

# ── Header ─────────────────────────────────────────────
st.markdown("# 🍽️ Restaurant Management Dashboard")
st.markdown("---")

# ── KPI Cards ──────────────────────────────────────────
total_tables, total_staff, total_visits, total_revenue, total_orders, active_cameras = get_overview_stats()

c1, c2, c3, c4, c5, c6 = st.columns(6)
cards = [
    (c1, "🪑", "Total Tables",     str(total_tables)),
    (c2, "👨‍💼", "Active Staff",    str(total_staff)),
    (c3, "👥", "Total Visits",     str(total_visits)),
    (c4, "🛒", "Total Orders",     str(total_orders)),
    (c5, "💰", "Revenue (Served)", f"Rs. {total_revenue:,.0f}"),
    (c6, "📷", "Active Cameras",   str(active_cameras)),
]
for (col, icon, label, val) in cards:
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <p>{icon} {label}</p>
            <h2>{val}</h2>
        </div>
        """, unsafe_allow_html=True)

st.markdown("---")

# ── Row 1: Table Status + Revenue by Status ────────────
col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown('<p class="section-title">📊 Table Status Overview</p>', unsafe_allow_html=True)
    df_ts = get_table_status()
    status_color = {"occupied": "🔴", "empty": "🟢", "dirty": "🟡", "reserved": "🔵"}
    for _, row in df_ts.iterrows():
        s    = row["status"] or "unknown"
        dot  = status_color.get(s, "⚪")
        conf = f"{row['confidence']:.2f}" if row['confidence'] else "N/A"
        st.markdown(f"""
        <div class="status-card">
            {dot} &nbsp; <b>Table {int(row['table_number'])}</b> &nbsp;|&nbsp;
            {int(row['seats'])} seats &nbsp;|&nbsp;
            <code>{s}</code> &nbsp;|&nbsp; confidence: {conf}
        </div>
        """, unsafe_allow_html=True)

with col_right:
    st.markdown('<p class="section-title">💰 Revenue by Order Status</p>', unsafe_allow_html=True)
    df_rev = get_revenue_by_status()
    st.bar_chart(df_rev.set_index("order_status")["total"], use_container_width=True)

st.markdown("---")

# ── Row 2: Visits per Table + Waiter Interactions ──────
col1, col2 = st.columns(2)

with col1:
    st.markdown('<p class="section-title">🪑 Visits Per Table</p>', unsafe_allow_html=True)
    df_vpt = get_visits_per_table()
    df_vpt["table_number"] = df_vpt["table_number"].apply(lambda x: f"Table {x}")
    st.bar_chart(df_vpt.set_index("table_number")["visits"], use_container_width=True)

with col2:
    st.markdown('<p class="section-title">🤝 Waiter Interactions Count</p>', unsafe_allow_html=True)
    df_wi = get_waiter_interactions()
    st.bar_chart(df_wi.set_index("name")["interactions"], use_container_width=True)

st.markdown("---")

# ── Row 3: Party Size + Top Menu Items ─────────────────
col1, col2 = st.columns(2)

with col1:
    st.markdown('<p class="section-title">👥 Party Size Distribution</p>', unsafe_allow_html=True)
    df_ps = get_party_size_dist()
    df_ps["party_size"] = df_ps["party_size"].apply(lambda x: f"{x} people")
    st.bar_chart(df_ps.set_index("party_size")["visits"], use_container_width=True)

with col2:
    st.markdown('<p class="section-title">🍽️ Top 5 Ordered Items</p>', unsafe_allow_html=True)
    df_ti = get_top_items()
    st.bar_chart(df_ti.set_index("item_name")["total_qty"], use_container_width=True)

st.markdown("---")

# ── Recent Visits Table ────────────────────────────────
st.markdown('<p class="section-title">🕐 Recent Customer Visits</p>', unsafe_allow_html=True)
df_visits = get_recent_visits()
st.dataframe(df_visits, use_container_width=True)

st.markdown("---")
st.caption("Use the sidebar to navigate: Customers | Staff | Orders | Cameras")