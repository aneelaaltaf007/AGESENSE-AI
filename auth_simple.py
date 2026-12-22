import hashlib, hmac, json, re, secrets
from pathlib import Path
import streamlit as st

FILE = Path(__file__).resolve().parent / "data" / "agesense_users.json"
ACTIVITY = ["Sedentary", "Light", "Moderate", "Active"]

def _load():
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def _save(data):
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()

def register(username, password, name):
    u = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,20}", u):
        return "Username must be 3-20 letters, numbers or underscores."
    if len(password) < 6:
        return "Password must be at least 6 characters."
    data = _load()
    if u in data:
        return "That username is already taken."
    salt = secrets.token_hex(16)
    data[u] = {"salt": salt, "hash": _hash(password, salt), "profile": {"name": name.strip() or u}}
    _save(data)
    return None

def login(username, password):
    rec = _load().get(username.strip().lower())
    return bool(rec) and hmac.compare_digest(rec["hash"], _hash(password, rec["salt"]))

def get_profile():
    user = st.session_state.get("user")
    return _load().get(user, {}).get("profile", {}) if user else {}

def gate():
    if st.session_state.get("user"):
        return st.session_state["user"]
    st.subheader("Welcome")
    t_in, t_new = st.tabs(["Log in", "Create account"])
    with t_in:
        with st.form("login_form"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Log in"):
                if login(u, p):
                    st.session_state["user"] = u.strip().lower()
                    st.rerun()
                else:
                    st.error("Wrong username or password.")
    with t_new:
        with st.form("register_form"):
            n = st.text_input("Your name")
            u2 = st.text_input("Choose a username")
            p2 = st.text_input("Choose a password (6+ characters)", type="password")
            if st.form_submit_button("Create account"):
                err = register(u2, p2, n)
                if err:
                    st.error(err)
                else:
                    st.session_state["user"] = u2.strip().lower()
                    st.rerun()
    return None

def profile_page(username):
    data = _load()
    rec = data.get(username, {})
    p = rec.get("profile", {})
    st.subheader(f"Profile: {username}")
    st.caption("These details fill in your health form automatically. Stored only on this computer.")
    with st.form("profile_form"):
        c = st.columns(3)
        name = c[0].text_input("Full name", p.get("name", ""))
        age = c[1].number_input("Age", 1, 100, int(p.get("age", 25)))
        gender = c[2].selectbox("Gender", ["Male", "Female"], index=1 if p.get("gender") == "Female" else 0)
        d = st.columns(3)
        weight = d[0].number_input("Weight (kg)", 20.0, 250.0, float(p.get("weight", 65.0)))
        height = d[1].number_input("Height (cm)", 100.0, 230.0, float(p.get("height", 170.0)))
        cur = p.get("activity", "Light")
        activity = d[2].selectbox("Activity", ACTIVITY, index=ACTIVITY.index(cur) if cur in ACTIVITY else 1)
        if st.form_submit_button("Save profile"):
            rec["profile"] = dict(name=name, age=age, gender=gender, weight=weight, height=height, activity=activity)
            data[username] = rec
            _save(data)
            st.success("Saved. Your next health analysis will use these details.")
    with st.expander("Change password"):
        with st.form("pw_form"):
            old = st.text_input("Current password", type="password")
            new = st.text_input("New password (6+ characters)", type="password")
            if st.form_submit_button("Change password"):
                if not login(username, old):
                    st.error("Current password is wrong.")
                elif len(new) < 6:
                    st.error("New password must be at least 6 characters.")
                else:
                    salt = secrets.token_hex(16)
                    rec["salt"], rec["hash"] = salt, _hash(new, salt)
                    data[username] = rec
                    _save(data)
                    st.success("Password changed.")
    if st.button("Log out"):
        st.session_state.pop("user", None)
        st.rerun()