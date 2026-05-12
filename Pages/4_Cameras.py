import streamlit as st
import pandas as pd
from db.connection import get_connection, release_connection

st.set_page_config(page_title="Cameras", page_icon="📷", layout="wide")
st.title("📷 Camera & CV Events")
st.markdown("---")

@st.cache_data
def get_cameras():
    conn = get_connection()
    query = """
        SELECT
            c.camera_id         AS "Camera ID",
            c.location_desc     AS "Location",
            c.ip_address        AS "IP Address",
            c.is_active         AS "Active",
            COUNT(tcm.table_id) AS "Tables Covered"
        FROM camera c
        LEFT JOIN table_camera_map tcm ON c.camera_id = tcm.camera_id
        GROUP BY c.camera_id, c.location_desc, c.ip_address, c.is_active
        ORDER BY c.camera_id
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_cv_events():
    conn = get_connection()
    query = """
        SELECT
            c.location_desc     AS "Camera Location",
            ce.event_type       AS "Event Type",
            ce.timestamp        AS "Timestamp",
            ce.raw_payload      AS "Raw Data"
        FROM cv_event ce
        JOIN camera c ON ce.camera_id = c.camera_id
        ORDER BY ce.timestamp DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

@st.cache_data
def get_notifications():
    conn = get_connection()
    query = """
        SELECT
            cv.temp_customer_id AS "Customer",
            nl.type             AS "Type",
            nl.message          AS "Message",
            nl.sent_at          AS "Sent At"
        FROM notification_log nl
        JOIN customer_visit cv ON nl.visit_id = cv.visit_id
        ORDER BY nl.sent_at DESC
    """
    df = pd.read_sql(query, conn)
    release_connection(conn)
    return df

# ── Camera Cards ───────────────────────────────────────
st.subheader("Installed Cameras")
df_cams = get_cameras()

cols = st.columns(len(df_cams))
for i, (_, row) in enumerate(df_cams.iterrows()):
    with cols[i]:
        status = "Active" if row["Active"] else "Inactive"
        st.success(f"**{row['Camera ID']}**") if row["Active"] else st.error(f"**{row['Camera ID']}**")
        st.write(f"📍 {row['Location']}")
        st.write(f"🌐 `{row['IP Address']}`")
        st.write(f"🪑 {row['Tables Covered']} table(s) covered")
        st.write(f"Status: `{status}`")

# ── CV Events ─────────────────────────────────────────
st.markdown("---")
st.subheader("Computer Vision Events")
df_cv = get_cv_events()

event_filter = st.selectbox(
    "Filter by Event Type",
    ["All"] + df_cv["Event Type"].unique().tolist()
)
df_show = df_cv if event_filter == "All" else df_cv[df_cv["Event Type"] == event_filter]
st.dataframe(df_show, use_container_width=True)

# ── Notifications ──────────────────────────────────────
st.markdown("---")
st.subheader("Notification Log")
df_notif = get_notifications()
st.dataframe(df_notif, use_container_width=True)
