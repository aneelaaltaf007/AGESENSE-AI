import time
import streamlit as st
import history_store as hs
from auth_simple import profile_page

def _toggle(user, sid, key):
    hs.toggle(user, sid, key)

def _ask_delete(sid):
    st.session_state["confirm_del"] = sid

def _cancel():
    st.session_state.pop("confirm_del", None)
    st.session_state.pop("confirm_empty", None)

def _delete(user, sid):
    hs.delete(user, sid)
    st.session_state.pop("confirm_del", None)

def _empty(user):
    hs.clear_archived(user)
    st.session_state.pop("confirm_empty", None)

def _card(user, it, where):
    k = f"{where}_{it['id']}"
    with st.container(border=True):
        c1, c2 = st.columns([1, 2])
        if it.get("thumb") and (hs.THUMBS / it["thumb"]).exists():
            c1.image(str(hs.THUMBS / it["thumb"]))
        pin = "[Pinned] " if it["pinned"] else ""
        c2.markdown(f"**{pin}{hs.SOURCES.get(it['source'], it['source'])}**")
        c2.caption(time.strftime("%d %b %Y, %H:%M", time.localtime(it["ts"])) + f" - {len(it['people'])} face(s)")
        for p in it["people"][:4]:
            st.caption(f"Person {p['id']}: {p['age']}, {p['gender']} ({p['gconf']}%)")
        if len(it["people"]) > 4:
            st.caption(f"+ {len(it['people']) - 4} more")
        b = st.columns(3)
        if it["archived"]:
            b[0].button("Restore", key=f"re_{k}", on_click=_toggle, args=(user, it["id"], "archived"), use_container_width=True)
        else:
            b[0].button("Unpin" if it["pinned"] else "Pin", key=f"pin_{k}", on_click=_toggle,
                        args=(user, it["id"], "pinned"), use_container_width=True)
            b[1].button("Archive", key=f"ar_{k}", on_click=_toggle, args=(user, it["id"], "archived"), use_container_width=True)
        b[2].button("Delete", key=f"del_{k}", on_click=_ask_delete, args=(it["id"],), use_container_width=True)
        if st.session_state.get("confirm_del") == it["id"]:
            st.warning("Delete this scan for good?")
            d = st.columns(2)
            d[0].button("Yes, delete", key=f"yes_{k}", on_click=_delete, args=(user, it["id"]))
            d[1].button("Cancel", key=f"no_{k}", on_click=_cancel)

def render_sidebar(user):
    with st.sidebar:
        st.markdown(f"### {user}")
        with st.expander("My profile"):
            profile_page(user)
        st.markdown("#### History")
        items = hs.load(user)
        pinned = [i for i in items if i["pinned"] and not i["archived"]]
        recent = [i for i in items if not i["archived"]]
        archived = [i for i in items if i["archived"]]
        t_pin, t_all, t_arc = st.tabs(["Pinned", "Recent", "Archive"])
        with t_pin:
            if not pinned:
                st.caption("Nothing pinned. Press Pin on a scan to keep it here.")
            for it in pinned:
                _card(user, it, "p")
        with t_all:
            if not recent:
                st.caption("No scans yet. Analyse a photo and it appears here.")
            for it in recent[:30]:
                _card(user, it, "r")
            if len(recent) > 30:
                st.caption(f"Showing the newest 30 of {len(recent)}.")
        with t_arc:
            if not archived:
                st.caption("Archived scans appear here.")
            for it in archived:
                _card(user, it, "a")
            if archived:
                if st.session_state.get("confirm_empty"):
                    st.warning("Delete all archived scans for good?")
                    e = st.columns(2)
                    e[0].button("Yes, empty", key="yes_empty", on_click=_empty, args=(user,))
                    e[1].button("Cancel", key="no_empty", on_click=_cancel)
                else:
                    st.button("Empty archive", key="ask_empty",
                              on_click=lambda: st.session_state.update(confirm_empty=True))