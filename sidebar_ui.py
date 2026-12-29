import html
import re
import time

import streamlit as st

import history_store as hs


def _toggle(user, sid, key):
    hs.toggle(user, sid, key)


def _delete(user, sid, confirm_key):
    hs.delete(user, sid)
    st.session_state.pop(confirm_key, None)


def render_scan_row(user, item, key):
    scan_id = item["id"]
    with st.container(border=True, key=f"scanrow_{key}_{scan_id}"):
        image_col, content_col, pin_col, menu_col = st.columns([0.75, 4.8, 0.55, 0.55], vertical_alignment="center")
        thumb = item.get("thumb")
        thumb_path = hs.THUMBS / thumb if thumb else None
        if thumb_path and thumb_path.is_file():
            image_col.image(str(thumb_path), width=56)
        else:
            image_col.markdown(":material/face:")

        people = item.get("people", [])
        if people:
            age_groups = []
            for person in people:
                age = html.escape(str(person.get("age", "Unknown")))
                age_groups.append(f"<b>{age}</b> <span class='life-stage'>{_life_stage(person.get('age'))}</span>")
            content_col.markdown(" · ".join(age_groups), unsafe_allow_html=True)
        else:
            content_col.markdown("**Age group unavailable**")
        try:
            stamp = time.strftime("%d %b %Y · %I:%M %p", time.localtime(float(item["ts"])))
        except (KeyError, TypeError, ValueError, OSError):
            stamp = "Time unavailable"
        content_col.caption(f"{len(people)} face(s) · {stamp}")

        pin_col.button(
            ":material/push_pin:",
            key=f"pin_{key}_{scan_id}",
            help="Unpin scan" if item.get("pinned") else "Pin scan",
            type="primary" if item.get("pinned") else "secondary",
            disabled=item.get("archived", False),
            on_click=_toggle,
            args=(user, scan_id, "pinned"),
            use_container_width=True,
        )
        with menu_col.popover(":material/more_vert:", help="Scan actions", use_container_width=True):
            if item.get("archived"):
                st.button(
                    "Restore",
                    key=f"restore_{key}_{scan_id}",
                    on_click=_toggle,
                    args=(user, scan_id, "archived"),
                    use_container_width=True,
                )
            else:
                st.button(
                    "Archive",
                    key=f"archive_{key}_{scan_id}",
                    on_click=_toggle,
                    args=(user, scan_id, "archived"),
                    use_container_width=True,
                )
            confirm_key = f"confirm_del_{scan_id}"
            if st.session_state.get(confirm_key):
                st.warning("Delete this scan permanently?")
                confirm_col, cancel_col = st.columns(2)
                confirm_col.button(
                    "Delete",
                    key=f"delete_yes_{key}_{scan_id}",
                    on_click=_delete,
                    args=(user, scan_id, confirm_key),
                )
                cancel_col.button(
                    "Cancel",
                    key=f"delete_no_{key}_{scan_id}",
                    on_click=lambda: st.session_state.pop(confirm_key, None),
                )
            else:
                st.button(
                    "Delete",
                    key=f"delete_ask_{key}_{scan_id}",
                    on_click=lambda: st.session_state.update({confirm_key: True}),
                    use_container_width=True,
                )


def _life_stage(age):
    digits = re.search(r"\d+", str(age))
    if not digits:
        return "Stage unavailable"
    years = int(digits.group())
    if years < 3:
        return "Infant"
    if years < 13:
        return "Child"
    if years < 20:
        return "Teen"
    if years < 60:
        return "Adult"
    return "Older adult"


def render_history(user):
    st.title("Scan History")
    items = hs.load(user)
    recent = [item for item in items if not item.get("archived", False)]
    pinned = [item for item in recent if item.get("pinned", False)]
    archived = [item for item in items if item.get("archived", False)]
    recent_tab, pinned_tab, archive_tab = st.tabs(["Recent", "Pinned", "Archive"])
    for tab, scans, label in (
        (recent_tab, recent, "recent"),
        (pinned_tab, pinned, "pinned"),
        (archive_tab, archived, "archive"),
    ):
        with tab:
            if not scans:
                st.info({
                    "recent": "No scans yet. Your saved scans will appear here.",
                    "pinned": "Nothing pinned yet.",
                    "archive": "No archived scans.",
                }[label])
            for item in scans:
                render_scan_row(user, item, label)


def render_sidebar(user):
    with st.sidebar:
        st.caption(f"Signed in as {user}")
