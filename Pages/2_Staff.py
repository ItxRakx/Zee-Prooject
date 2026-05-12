import streamlit as st
import pandas as pd
from db.connection import get_connection, release_connection

st.set_page_config(page_title="Staff", page_icon="👨‍💼", layout="wide")
st.title("👨‍💼 Staff Management")
st.markdown("---")

@st.cache_data
def get_staff():
    conn = get_connection()
    query = """
        SELECT
            staff_id        AS "ID",
            external_id     AS "Ext ID",
            name            AS "Name",
            role            AS "Role",
            phone           AS "Phone",
            is_active       AS "Active",
            created_at      AS "Joined"
        FROM staff
        ORDER BY staff_id
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_waiter_stats():
    conn = get_connection()
    query = """
        SELECT
            s.name                          AS "Waiter",
            COUNT(wi.interaction_id)        AS "Total Interactions",
            COUNT(DISTINCT wi.visit_id)     AS "Visits Handled",
            ROUND(AVG(wi.distance)::NUMERIC, 2) AS "Avg Distance (m)",
            MODE() WITHIN GROUP (ORDER BY wi.interaction_type) AS "Most Common Type"
        FROM staff s
        LEFT JOIN waiter_interaction wi ON s.staff_id = wi.staff_id
        WHERE s.role = 'waiter'
        GROUP BY s.name
        ORDER BY "Total Interactions" DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_interactions():
    conn = get_connection()
    query = """
        SELECT
            s.name                  AS "Staff",
            s.role                  AS "Role",
            cv.temp_customer_id     AS "Customer",
            wi.interaction_type     AS "Type",
            wi.start_time           AS "Start",
            wi.end_time             AS "End",
            wi.distance             AS "Distance (m)"
        FROM waiter_interaction wi
        JOIN staff s ON wi.staff_id = wi.staff_id
        JOIN customer_visit cv ON wi.visit_id = cv.visit_id
        ORDER BY wi.start_time DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

# ── Staff Table ────────────────────────────────────────
st.subheader("All 8 Staff Members")
df_staff = get_staff()

col1, col2 = st.columns(2)
with col1:
    st.dataframe(df_staff, use_container_width=True)
with col2:
    role_counts = df_staff["Role"].value_counts().reset_index()
    role_counts.columns = ["Role", "Count"]
    st.markdown("**Staff by Role**")
    st.dataframe(role_counts, use_container_width=True)

# ── Waiter Performance ─────────────────────────────────
st.markdown("---")
st.subheader("Waiter Performance")
df_waiter = get_waiter_stats()
st.dataframe(df_waiter, use_container_width=True)

# ── All Interactions ───────────────────────────────────
st.markdown("---")
st.subheader("All Waiter Interactions")
df_inter = get_interactions()
st.dataframe(df_inter, use_container_width=True)
