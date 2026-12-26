import time
import streamlit as st
from dashboard.analytics import get_dashboard_stats, AGE_GROUPS


def render_overview(user):
    stats = get_dashboard_stats(user)

    st.markdown("## Overview Dashboard")
    st.caption("Welcome to AGESENSE AI. Here is your analysis overview.")

    # Main statistics
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Scans", stats["total_scans"])
    c2.metric("Faces Detected", stats["total_faces"])
    c3.metric("Pinned Scans", stats["pinned_scans"])
    c4.metric("Archived Scans", stats["archived_scans"])

    st.divider()

    # Analytics section
    left, right = st.columns([2, 1])

    with left:
        st.markdown("### Age Group Distribution")
        age_data = stats["age_distribution"]

        if stats["total_faces"] > 0:
            st.bar_chart(age_data, color="#0F8B8D")
        else:
            st.info("No face records available yet. Complete a face analysis to see your age-group chart.")

    with right:
        st.markdown("### Gender Distribution")
        gender_data = stats["gender_distribution"]

        if gender_data:
            st.bar_chart(gender_data, color="#36A6B0")
        else:
            st.info("Gender statistics will appear after your first saved scan.")

    st.divider()

    # Recent activity
    st.markdown("### Recent Scan Activity")

    recent = stats["recent_scans"]

    if not recent:
        st.info("No recent scans found. Analyse a photo or use your camera to get started.")
    else:
        for scan in recent:
            scan_time = time.strftime(
                "%d %b %Y, %I:%M %p",
                time.localtime(scan.get("ts", 0))
            )
            source = scan.get("source", "Unknown")
            faces = len(scan.get("people", []))

            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 2, 1])
                col1.markdown(f"**{source.title()}**")
                col2.caption(scan_time)
                col3.metric("Faces", faces)

    st.caption("Statistics are calculated from your saved scan history.")
