import html
import time

import streamlit as st

from dashboard.analytics import (
    age_distribution_chart,
    gender_distribution_chart,
    get_dashboard_stats,
)
from sidebar_ui import render_scan_row

AGE_SUGGESTIONS = {
    "0-2": "Keep a steady routine and discuss development questions with a pediatric professional.",
    "3-9": "Encourage active play, good sleep, and balanced everyday routines.",
    "10-19": "Support consistent sleep, regular activity, and healthy daily habits.",
    "20-29": "Build sustainable routines around movement, sleep, and balanced meals.",
    "30-39": "Small, consistent habits can support long-term wellbeing.",
    "40-49": "Regular activity and routine checkups can support ongoing wellbeing.",
    "50-59": "Keep up sustainable movement and discuss health changes with a professional.",
    "60-69": "Stay active in ways that feel comfortable and keep regular checkups.",
    "70+": "Choose comfortable movement and maintain regular contact with a healthcare professional.",
}
def _set_navigation(page):
    st.session_state["main_navigation"] = page


def _scan_people(scans):
    return [person for scan in scans for person in scan.get("people", [])]


def _age_suggestion(age):
    normalized = str(age).strip().lower().replace(" ", "")
    for label, suggestion in AGE_SUGGESTIONS.items():
        if normalized == label or normalized.startswith(label + "years"):
            return suggestion
    return "Use the age-group estimate as a starting point, not a medical assessment."


def _overview_content(user, stats):
    kpis = st.columns(4)
    for column, icon, label, value in zip(
        kpis,
        (":material/query_stats:", ":material/face:", ":material/push_pin:", ":material/archive:"),
        ("Total scans", "Faces detected", "Pinned", "Archived"),
        (stats["total_scans"], stats["total_faces"], stats["pinned_scans"], stats["archived_scans"]),
    ):
        with column:
            with st.container(border=True, key=f"kpi_{label.lower().replace(' ', '_')}"):
                st.markdown(f"{icon} **{value}**")
                st.caption(label)

    st.subheader("Age and gender")
    period = st.segmented_control(
        "Age chart period",
        ["7 days", "30 days", "All"],
        default="All",
        label_visibility="collapsed",
        key="overview_period",
    )
    period = period or "All"
    days = {"7 days": 7, "30 days": 30}.get(period)
    scans = stats["active_scans"]
    if days is not None:
        cutoff = time.time() - days * 24 * 60 * 60
        scans = [scan for scan in scans if _timestamp(scan) is not None and _timestamp(scan) >= cutoff]
    people = _scan_people(scans)
    if people:
        age_chart, age_message = age_distribution_chart(people)
        gender_chart, gender_message = gender_distribution_chart(people)
    else:
        age_chart, age_message = None, None
        gender_chart, gender_message = None, "No face records yet."
    age_column, gender_column = st.columns([2, 1], gap="medium")
    with age_column:
        with st.container(border=True, key="age_chart_card"):
            st.markdown("#### Faces by age group")
            if not people:
                st.info("No faces in this period.")
            elif age_chart is None:
                st.info(age_message)
            else:
                st.altair_chart(age_chart, width="stretch")
    with gender_column:
        with st.container(border=True, key="gender_chart_card"):
            st.markdown("#### Gender")
            if gender_chart is None:
                st.info(gender_message)
            else:
                st.altair_chart(gender_chart, width="stretch")

    header, view_all = st.columns([5, 1], vertical_alignment="center")
    header.subheader("Latest scans")
    if view_all.button("View all", key="overview_view_history", use_container_width=True):
        _set_navigation("Scan History")
        st.rerun()
    latest = stats["active_scans"][:3]
    if not latest:
        st.info("No saved scans yet.")
    for index, scan in enumerate(latest):
        render_scan_row(user, scan, f"overview_{index}")

    if latest and latest[0].get("people"):
        age = latest[0]["people"][0].get("age")
        if age is not None:
            safe_age = html.escape(str(age))
            suggestion = html.escape(_age_suggestion(age))
            st.markdown(
                f"<div class='age-suggestion'><b>For age group {safe_age}</b><br>{suggestion}</div>",
                unsafe_allow_html=True,
            )


def _timestamp(scan):
    try:
        return float(scan["ts"])
    except (KeyError, TypeError, ValueError):
        return None


def render_overview(user):
    stats = get_dashboard_stats(user)
    with st.container(key="overview_page"):
        st.title(f"Welcome, {user}")
        st.caption("AGESENSE AI estimates age group and gender from faces and offers optional wellness insights.")
        _overview_content(user, stats)
