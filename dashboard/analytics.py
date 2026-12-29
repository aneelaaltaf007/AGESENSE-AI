import math
from collections import Counter
from datetime import datetime
from functools import lru_cache

import altair as alt
import history_store as hs
import streamlit as st

AGE_COLORS = (
    "#22C55E", "#06B6D4", "#2196F3", "#6366F1", "#9C27B0",
    "#EC4899", "#EF4444", "#FF9800", "#64748B",
)

SKIN_METRICS = (
    ("Redness", ("redness",)),
    ("Oiliness", ("oiliness",)),
    ("Dark spots", ("dark_spots", "spots")),
    ("Texture", ("texture", "texture_score")),
    ("Uneven tone", ("uneven_tone", "tone_unevenness")),
)


@lru_cache(maxsize=1)
def get_model_age_labels():
    from app_pro.app_live import MODEL
    from transformers import AutoConfig

    config = AutoConfig.from_pretrained(MODEL, local_files_only=True)
    return tuple(str(config.id2label[i]) for i in range(len(config.id2label)))


def get_dashboard_stats(user):
    all_scans = hs.load(user)
    active_scans = [scan for scan in all_scans if not scan.get("archived", False)]
    people = [
        person
        for scan in all_scans
        for person in scan.get("people", [])
    ]
    person_one = [
        person
        for scan in active_scans
        if (person := get_person_one(scan)) is not None
    ]
    genders = Counter(
        str(person["gender"])
        for person in person_one
        if person.get("gender") is not None
    )

    return {
        "total_scans": len(all_scans),
        "total_faces": len(people),
        "pinned_scans": sum(1 for scan in active_scans if scan.get("pinned", False)),
        "archived_scans": len(all_scans) - len(active_scans),
        "active_scans": active_scans,
        "people": people,
        "person_one": person_one,
        "gender_distribution": dict(genders),
        "recent_scans": active_scans[:5],
        "all_scans": all_scans,
    }


def get_person_one(scan):
    people = scan.get("people", [])
    for person in people:
        if person.get("id") == 1:
            return person
    return people[0] if len(people) == 1 else None


def get_skin_scores(scan):
    person = get_person_one(scan)
    if person is None:
        return {}

    nested = person.get("skin_scores", person.get("skin", {}))
    sources = [nested, person] if isinstance(nested, dict) else [person]

    def value_for(keys):
        for source in sources:
            for key in keys:
                if key in source:
                    try:
                        value = float(source[key])
                    except (TypeError, ValueError):
                        continue
                    if math.isfinite(value) and 0 <= value <= 100:
                        return value
        return None

    values = {}
    for label, keys in SKIN_METRICS:
        value = value_for(keys)
        if value is None and label == "Texture":
            smoothness = value_for(("smoothness",))
            value = 100 - smoothness if smoothness is not None else None
        elif value is None and label == "Uneven tone":
            evenness = value_for(("evenness",))
            value = 100 - evenness if evenness is not None else None
        if value is not None:
            values[label] = value
    return values


def _style(chart):
    return (
        chart.configure(background="#FFFFFF")
        .configure_view(stroke=None)
        .configure_axis(gridColor="#E6DED4", labelColor="#526176", titleColor="#526176")
        .configure_legend(labelColor="#16263D", titleColor="#16263D")
    )


def age_distribution_chart(people):
    try:
        labels = get_model_age_labels()
    except OSError:
        return None, "Age chart unavailable: model label metadata is not cached locally."
    if any(person.get("age") is None or str(person.get("age")) not in labels for person in people):
        return None, "Age chart unavailable: saved ages do not match all model labels."
    counts = Counter(str(person["age"]) for person in people)
    colors = list(AGE_COLORS[:len(labels)])
    data = [{"age": label, "count": counts.get(label, 0)} for label in labels]
    bars = alt.Chart(alt.Data(values=data)).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X(
            "age:N",
            title=None,
            sort=list(labels),
            axis=alt.Axis(
                labelAngle=0,
                labelOverlap=False,
                labelLimit=180,
                labelExpr="datum.label === 'more than 70' ? '70+' : datum.label",
            ),
        ),
        y=alt.Y("count:Q", title="Faces", axis=alt.Axis(format="d", tickMinStep=1)),
        color=alt.Color(
            "age:N",
            scale=alt.Scale(domain=list(labels), range=colors),
            legend=None,
        ),
        tooltip=["age:N", alt.Tooltip("count:Q", format="d")],
    )
    values = alt.Chart(alt.Data(values=data)).mark_text(dy=-8).encode(
        x=alt.X("age:N", sort=list(labels)),
        y=alt.Y("count:Q"),
        text=alt.Text("count:Q", format="d"),
    )
    return _style((bars + values).properties(height=280)), None


def gender_distribution_chart(people):
    if not people:
        return None, "No face records yet."
    if any(person.get("gender") is None for person in people):
        return None, "Gender chart unavailable: some saved faces have no gender label."
    data = [
        {"gender": label, "count": count}
        for label, count in Counter(str(person["gender"]) for person in people).items()
    ]
    total = sum(row["count"] for row in data)
    top = max(data, key=lambda row: row["count"])
    center = [
        {"label": f"{top['count'] / total:.0%}", "line": top["gender"]},
    ]
    base = alt.Chart(alt.Data(values=data)).mark_arc(innerRadius=40, outerRadius=58).encode(
        theta=alt.Theta("count:Q"),
        color=alt.Color(
            "gender:N",
            scale=alt.Scale(range=["#0E8C92", "#2196F3", "#EC4899", "#64748B"]),
            legend=alt.Legend(title=None, orient="bottom"),
        ),
        tooltip=["gender:N", alt.Tooltip("count:Q", format="d")],
    )
    center_text = alt.Chart(alt.Data(values=center)).mark_text(
        fontSize=24, fontWeight="bold", color="#16263D", dy=-8,
    ).encode(x=alt.value(80), y=alt.value(140), text="label:N")
    center_label = alt.Chart(alt.Data(values=center)).mark_text(
        fontSize=12, color="#526176", dy=16,
    ).encode(x=alt.value(80), y=alt.value(140), text="line:N")
    return _style((base + center_text + center_label).properties(width=160, height=310)), None


def confidence_chart(scans):
    rows = []
    labels = []
    missing = set()
    for scan_index, scan in enumerate(scans):
        try:
            stamp = datetime.fromtimestamp(float(scan["ts"])).strftime("%d %b %I:%M %p")
        except (KeyError, TypeError, ValueError, OSError):
            stamp = "Time unavailable"
        for person_index, person in enumerate(scan.get("people", [])):
            label = f"{stamp} · scan {scan_index + 1}, face {person_index + 1}"
            labels.append(label)
            for name, key in (("Age", "conf"), ("Gender", "gconf")):
                try:
                    value = float(person[key])
                except (KeyError, TypeError, ValueError):
                    missing.add(name)
                    continue
                if not math.isfinite(value) or not 0 <= value <= 100:
                    missing.add(name)
                    continue
                rows.append({"scan": label, "model": name, "confidence": value})
    if not rows:
        return None, "No confidence data is available in scan history."
    if missing:
        return None, "Confidence chart unavailable: missing " + " and ".join(sorted(missing)) + " values."
    chart = alt.Chart(alt.Data(values=rows)).mark_bar().encode(
        x=alt.X("confidence:Q", title="Confidence (%)", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("scan:N", title=None, sort=labels),
        yOffset=alt.YOffset("model:N", sort=["Age", "Gender"]),
        color=alt.Color(
            "model:N",
            scale=alt.Scale(domain=["Age", "Gender"], range=["#0E8C92", "#6366F1"]),
            legend=alt.Legend(title=None, orient="top"),
        ),
        tooltip=["scan:N", "model:N", alt.Tooltip("confidence:Q", format=".0f")],
    ).properties(height=max(180, len(labels) * 34))
    return _style(chart), None


def skin_trend_chart(scans):
    ordered = sorted(scans, key=lambda scan: float(scan.get("ts", 0)))
    scores = [get_skin_scores(scan) for scan in ordered]
    if len(ordered) < 2 or any(
        any(name not in values for name, _ in SKIN_METRICS)
        for values in scores
    ):
        return None, "Not shown: scan history does not store all five skin scores for a trend."
    rows = [
        {
            "time": datetime.fromtimestamp(float(scan["ts"])),
            "metric": name,
            "score": values[name],
        }
        for scan, values in zip(ordered, scores)
        for name, _ in SKIN_METRICS
    ]
    names = [name for name, _ in SKIN_METRICS]
    colors = ["#0E8C92", "#06B6D4", "#6366F1", "#EC4899", "#FF9800"]
    chart = alt.Chart(alt.Data(values=rows)).mark_line(point=True, strokeWidth=2.5).encode(
        x=alt.X("time:T", title=None, axis=alt.Axis(format="%d %b %H:%M")),
        y=alt.Y("score:Q", title="Score", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color(
            "metric:N",
            scale=alt.Scale(domain=names, range=colors),
            legend=alt.Legend(title=None, orient="top"),
        ),
        detail="metric:N",
        order=alt.Order("time:T"),
        tooltip=["metric:N", alt.Tooltip("score:Q", format=".1f")],
    ).properties(height=280)
    return _style(chart), None


def render_analytics(user):
    stats = get_dashboard_stats(user)
    st.title("Analytics")
    st.caption("Insights from saved scan history.")
    if not stats["people"]:
        st.info("No face records yet. Complete a face analysis to see analytics.")
        return
    try:
        labels = get_model_age_labels()
    except OSError:
        labels = ()
        st.info("Age-group cards unavailable: model label metadata is not cached locally.")
    if labels:
        counts = Counter(str(person.get("age")) for person in stats["people"])
        total = len(stats["people"])
        cards = st.columns(min(len(labels), 3))
        for index, label in enumerate(labels):
            with cards[index % len(cards)]:
                with st.container(border=True):
                    st.markdown(":material/face:")
                    st.markdown(f"**{label}**")
                    count = counts.get(label, 0)
                    st.metric("Faces", count)
                    st.caption(f"{count / total * 100:.1f}% of detected faces")

    left, right = st.columns([1.5, 1])
    age_chart, age_message = age_distribution_chart(stats["people"])
    with left:
        with st.container(border=True):
            st.subheader("Age distribution")
            if age_chart is None:
                st.info(age_message)
            else:
                st.altair_chart(age_chart, width="stretch")
    gender_chart, gender_message = gender_distribution_chart(stats["people"])
    with right:
        with st.container(border=True):
            st.subheader("Gender distribution")
            if gender_chart is None:
                st.info(gender_message)
            else:
                st.altair_chart(gender_chart, width="stretch")

    with st.container(border=True):
        st.subheader("Skin score trend")
        skin_chart, skin_message = skin_trend_chart(stats["active_scans"])
        if skin_chart is None:
            st.info(skin_message)
        else:
            st.altair_chart(skin_chart, width="stretch")

    chart, message = confidence_chart(stats["active_scans"])
    with st.container(border=True):
        st.subheader("Age and gender confidence")
        if chart is None:
            st.info(message)
        else:
            st.altair_chart(chart, width="stretch")
