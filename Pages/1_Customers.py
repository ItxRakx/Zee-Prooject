import streamlit as st
import pandas as pd
from db.connection import get_connection, release_connection

st.set_page_config(page_title="Customers", page_icon="👥", layout="wide")
st.title("👥 Customer Visits")
st.markdown("---")

@st.cache_data
def get_all_visits():
    conn = get_connection()
    query = """
        SELECT
            cv.temp_customer_id         AS "Customer ID",
            rt.table_number             AS "Table",
            cv.party_size               AS "Party Size",
            cv.arrived_at               AS "Arrived",
            cv.seated_at                AS "Seated",
            cv.left_at                  AS "Left",
            s.name                      AS "Waiter",
            ROUND(EXTRACT(EPOCH FROM (cv.seated_at - cv.arrived_at))/60) AS "Wait (mins)",
            ROUND(EXTRACT(EPOCH FROM (cv.left_at   - cv.seated_at ))/60) AS "Stay (mins)"
        FROM customer_visit cv
        JOIN restaurant_table rt ON cv.table_id = rt.table_id
        LEFT JOIN staff s ON cv.assigned_waiter_id = s.staff_id
        ORDER BY cv.arrived_at DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_seat_assignments():
    conn = get_connection()
    query = """
        SELECT
            cv.temp_customer_id         AS "Customer ID",
            rt.table_number             AS "Table",
            se.seat_number              AS "Seat",
            csa.vision_track_id         AS "Vision Track ID",
            csa.first_seen              AS "First Seen",
            csa.last_seen               AS "Last Seen"
        FROM customer_seat_assignment csa
        JOIN customer_visit cv  ON csa.visit_id = cv.visit_id
        JOIN restaurant_table rt ON cv.table_id = rt.table_id
        JOIN seat se            ON csa.seat_id  = se.seat_id
        ORDER BY csa.first_seen DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

# ── Visit Table ────────────────────────────────────────
st.subheader("All Visits (10 Customers)")
df_visits = get_all_visits()
st.dataframe(df_visits, use_container_width=True)

# ── Quick Stats ────────────────────────────────────────
st.markdown("---")
col1, col2, col3 = st.columns(3)
col1.metric("Total Visits",        len(df_visits))
col2.metric("Avg Wait Time (mins)", f"{df_visits['Wait (mins)'].mean():.1f}")
col3.metric("Avg Stay Time (mins)", f"{df_visits['Stay (mins)'].mean():.1f}")

# ── Seat Assignments ───────────────────────────────────
st.markdown("---")
st.subheader("Seat Assignments (Camera Tracked)")
df_seats = get_seat_assignments()
st.dataframe(df_seats, use_container_width=True)
