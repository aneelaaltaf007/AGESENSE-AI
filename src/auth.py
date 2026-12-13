"""Lamp-light login + register + profile + history for FaceInsight AI."""
import hashlib
import hmac
import json
import os
import re
from datetime import datetime
from pathlib import Path

import streamlit as st

USERS_FILE = Path(__file__).parent / "users.json"
USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
GENDERS = ["Male", "Female", "Prefer not to say"]


# ---------- Password hashing (salted PBKDF2) ----------
def _hash(password: str, salt: bytes = None) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
    return salt.hex() + "$" + dk.hex()


def _verify(password: str, stored: str) -> bool:
    try:
        salt_hex, _ = stored.split("$", 1)
        return hmac.compare_digest(_hash(password, bytes.fromhex(salt_hex)), stored)
    except Exception:
        return False


# ---------- User store: {username: {password, profile, history}} ----------
def _normalize(users: dict) -> dict:
    out = {}
    for name, v in users.items():
        if isinstance(v, str):                      # old format: just a hash
            v = {"password": v}
        v.setdefault("profile", {})
        v.setdefault("history", [])
        out[name] = v
    return out


def _save_users(users: dict) -> None:
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


def _load_users() -> dict:
    if not USERS_FILE.exists():
        seed = _normalize({"admin": _hash("admin123"), "zeeshan": _hash("face123")})
        _save_users(seed)
        return seed
    try:
        return _normalize(json.loads(USERS_FILE.read_text(encoding="utf-8")))
    except Exception:
        return {}


def _validate_profile(full_name, email, age):
    if len(full_name.strip()) < 2:
        return "Please enter your full name."
    if not EMAIL_RE.match(email.strip()):
        return "Please enter a valid email address."
    if not (5 <= int(age) <= 120):
        return "Please enter a valid age."
    return None


def _register(username, password, confirm, profile, consent):
    """Returns (ok, message_or_username)."""
    username = username.strip().lower()
    if not USERNAME_RE.match(username):
        return False, "Username must be 3-20 characters: letters, numbers, underscore."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if password != confirm:
        return False, "Passwords do not match."
    err = _validate_profile(profile["full_name"], profile["email"], profile["age"])
    if err:
        return False, err
    if not consent:
        return False, "Please accept the privacy note to continue."
    users = _load_users()
    if username in users:
        return False, "That username is already taken."
    profile["full_name"] = profile["full_name"].strip()
    profile["email"] = profile["email"].strip().lower()
    profile["joined"] = datetime.now().strftime("%Y-%m-%d")
    users[username] = {"password": _hash(password), "profile": profile, "history": []}
    _save_users(users)
    return True, username


CSS = """
<style>
#MainMenu, footer, [data-testid="stHeader"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {display:none !important;}
.stApp {background: radial-gradient(ellipse at 50% 0%, #1B2340 0%, #0A0F1E 60%, #05070F 100%);}
.block-container {max-width: 760px; padding-top: 0 !important;}

.lamp {position:relative; width:200px; height:150px; margin:0 auto; transform-origin:50% 0;}
.lamp.swing {animation: swing 2.8s ease-out 1;}
@keyframes swing {
  0%{transform: rotate(9deg);} 20%{transform: rotate(-7deg);} 40%{transform: rotate(5deg);}
  60%{transform: rotate(-3deg);} 80%{transform: rotate(1.5deg);} 100%{transform: rotate(0deg);}
}
.lamp svg {position:absolute; inset:0; overflow:visible;}
.bulb-on {filter: drop-shadow(0 0 14px #FFD966) drop-shadow(0 0 34px #FFC83D);}

.cone {
  position:absolute; top:132px; left:-220px; width:640px; height:520px;
  clip-path: polygon(41% 0, 59% 0, 100% 100%, 0 100%);
  background: linear-gradient(180deg, rgba(255,226,140,.55) 0%, rgba(255,214,102,.22) 55%, rgba(255,214,102,0) 100%);
  pointer-events:none; opacity:0; animation: flicker 1.6s linear .5s forwards;
}
@keyframes flicker {
  0%{opacity:0} 8%{opacity:.9} 14%{opacity:.1} 24%{opacity:1} 30%{opacity:.25}
  44%{opacity:.95} 52%{opacity:.6} 66%,100%{opacity:1}
}
.hint {text-align:center; color:#94A3B8; font-size:.9rem; margin:18px 0 10px;
       animation: pulse 2s ease-in-out infinite;}
@keyframes pulse {0%,100%{opacity:.45} 50%{opacity:1}}

.stTabs {margin-top:64px; position:relative; z-index:2;
         opacity:0; animation: fadeUp .9s ease-out 1.3s forwards;}
.stTabs [data-baseweb="tab-list"] {justify-content:center; gap:8px; border-bottom:none;}
.stTabs [data-baseweb="tab"] p {color:#CBD5E1; font-weight:700; font-size:1rem;}
.stTabs [aria-selected="true"] p {color:#FFD966;}
.stTabs [data-baseweb="tab-highlight"] {background:#FFD966;}

[data-testid="stForm"] {
  position:relative; z-index:2; margin-top:10px;
  background: rgba(255,250,235,.96); border:1px solid #F5DFA0; border-radius:20px;
  padding: 26px 28px 20px;
  box-shadow: 0 0 60px rgba(255,214,102,.35), 0 20px 50px rgba(0,0,0,.45);
}
@keyframes fadeUp {from{opacity:0; transform:translateY(24px)} to{opacity:1; transform:translateY(0)}}
.card-title {color:#0B1F3A; font-size:1.6rem; font-weight:800; text-align:center; margin:0;}
.card-sub {color:#64748B; font-size:.9rem; text-align:center; margin:2px 0 6px;}
[data-testid="stForm"] label p {color:#334155 !important; font-weight:600;}

.stButton > button, [data-testid="stFormSubmitButton"] > button {
  border-radius:999px; font-weight:700; border:none; color:#0B1F3A;
  background: linear-gradient(120deg,#FFD966,#FFB703);
  box-shadow:0 4px 18px rgba(255,183,3,.35); transition: transform .15s, box-shadow .15s;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-2px); box-shadow:0 8px 24px rgba(255,183,3,.55); color:#0B1F3A;
}
.title-top {text-align:center; color:#CBD5E1; letter-spacing:.2em; font-size:.75rem;
            font-weight:700; margin-top:18px;}
</style>
"""


def _lamp(on: bool) -> str:
    bulb = "#FFF1B8" if on else "#4B5563"
    shade = "#0E7490" if on else "#1F2A44"
    cls = "lamp swing" if on else "lamp"
    bulb_cls = "bulb-on" if on else ""
    cone = '<div class="cone"></div>' if on else ""
    return f"""
<div class="title-top">FACEINSIGHT AI &middot; SECURE ACCESS</div>
<div class="{cls}">
  <svg viewBox="0 0 200 150" xmlns="http://www.w3.org/2000/svg">
    <line x1="100" y1="-300" x2="100" y2="62" stroke="#64748B" stroke-width="3"/>
    <rect x="94" y="54" width="12" height="14" rx="3" fill="#94A3B8"/>
    <circle class="{bulb_cls}" cx="100" cy="126" r="15" fill="{bulb}"/>
    <path d="M78 68 L122 68 L162 128 L38 128 Z" fill="{shade}" stroke="#5EEAD4" stroke-width="1.5"/>
    <ellipse cx="100" cy="128" rx="62" ry="6" fill="{'#FFE27A' if on else '#111827'}" opacity=".9"/>
  </svg>
  {cone}
</div>
"""


def require_login():
    """Call right after st.set_page_config(). Stops the app until the user logs in."""
    if st.session_state.get("auth_user"):
        return

    st.markdown(CSS, unsafe_allow_html=True)
    on = st.session_state.get("lamp_on", False)
    st.markdown(_lamp(on), unsafe_allow_html=True)

    if not on:
        st.markdown('<div class="hint">The room is dark. Pull the cord to switch on the light.</div>',
                    unsafe_allow_html=True)
        c = st.columns([1, 1, 1])[1]
        if c.button("Pull the cord", width="stretch"):
            st.session_state.lamp_on = True
            st.rerun()
        st.stop()

    tab_in, tab_reg = st.tabs(["Sign in", "Register"])

    with tab_in:
        with st.form("login_form"):
            st.markdown('<p class="card-title">Welcome back</p>'
                        '<p class="card-sub">Sign in to continue</p>', unsafe_allow_html=True)
            user = st.text_input("Username", key="li_user")
            pwd = st.text_input("Password", type="password", key="li_pwd")
            submit = st.form_submit_button("Sign in", width="stretch")
        if submit:
            rec = _load_users().get(user.strip().lower())
            if rec and _verify(pwd, rec["password"]):
                st.session_state.auth_user = user.strip().lower()
                st.rerun()
            else:
                st.error("Wrong username or password.")

    with tab_reg:
        with st.form("register_form"):
            st.markdown('<p class="card-title">Create account</p>'
                        '<p class="card-sub">Tell us a little about yourself</p>',
                        unsafe_allow_html=True)
            full_name = st.text_input("Full name", key="rg_name")
            email = st.text_input("Email", key="rg_email")
            c1, c2 = st.columns(2)
            age = c1.number_input("Age", min_value=5, max_value=120, value=25, step=1, key="rg_age")
            gender = c2.selectbox("Gender", GENDERS, key="rg_gender")
            r_user = st.text_input("Choose a username", key="rg_user")
            r_pwd = st.text_input("Password (min 6 characters)", type="password", key="rg_pwd")
            r_conf = st.text_input("Confirm password", type="password", key="rg_conf")
            consent = st.checkbox("I agree that my profile and my analysis results are saved "
                                  "in my account on this app (photos are never saved).", key="rg_ok")
            r_submit = st.form_submit_button("Create account", width="stretch")
        if r_submit:
            profile = {"full_name": full_name, "email": email, "age": int(age), "gender": gender}
            ok, msg = _register(r_user, r_pwd, r_conf, profile, consent)
            if ok:
                st.session_state.auth_user = msg
                st.rerun()
            else:
                st.error(msg)

    c = st.columns([1, 1, 1])[1]
    if c.button("Switch off lamp", width="stretch"):
        st.session_state.lamp_on = False
        st.rerun()
    st.stop()


# ---------- Used inside main.py ----------
def logout_button():
    """Call first inside `with st.sidebar:`. Shows the user, profile editor and log out."""
    user = st.session_state.get("auth_user", "")
    rec = _load_users().get(user, {})
    prof = rec.get("profile", {})
    st.caption(f"Signed in as **{prof.get('full_name') or user}**")

    with st.expander("My profile"):
        with st.form("profile_form"):
            n = st.text_input("Full name", prof.get("full_name", ""))
            e = st.text_input("Email", prof.get("email", ""))
            a = st.number_input("Age", 5, 120, int(prof.get("age", 25)), 1)
            g_idx = GENDERS.index(prof["gender"]) if prof.get("gender") in GENDERS else 2
            g = st.selectbox("Gender", GENDERS, index=g_idx)
            if st.form_submit_button("Save profile"):
                err = _validate_profile(n, e, a)
                if err:
                    st.error(err)
                else:
                    users = _load_users()
                    users[user]["profile"].update(
                        {"full_name": n.strip(), "email": e.strip().lower(), "age": int(a), "gender": g})
                    _save_users(users)
                    st.success("Profile saved.")

    if st.button("Log out"):
        st.session_state.clear()
        st.rerun()


def save_history(results):
    """Call after the analysis. Saves numbers only (no photos). Skips duplicates on rerun."""
    user = st.session_state.get("auth_user")
    if not user or not results:
        return
    rows = []
    for i, (_face, g, _conf, a, s) in enumerate(results, 1):
        rows.append({
            "face": i, "gender": g, "age": round(a),
            "skin_score": round(s["overall"]) if s else None,
            "skin_tone": s["tone"] if s else None,
        })
    key = json.dumps(rows)
    if st.session_state.get("last_saved") == key:
        return
    users = _load_users()
    if user not in users:
        return
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    for r in rows:
        r["time"] = stamp
    users[user]["history"] = (users[user]["history"] + rows)[-200:]
    _save_users(users)
    st.session_state.last_saved = key


def history_panel():
    """Call at the very end of main.py. Shows the signed-in user's saved results."""
    user = st.session_state.get("auth_user")
    if not user:
        return
    hist = _load_users().get(user, {}).get("history", [])
    with st.sidebar:
        with st.expander(f"My history ({len(hist)})"):
            if hist:
                st.dataframe(list(reversed(hist)), hide_index=True)
                if st.button("Clear my history"):
                    users = _load_users()
                    users[user]["history"] = []
                    _save_users(users)
                    st.session_state.pop("last_saved", None)
                    st.rerun()
            else:
                st.caption("No saved results yet. Analyse a photo and it appears here.")
