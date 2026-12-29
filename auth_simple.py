import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
LEGACY_FILE = ROOT / "data" / "agesense_users.json"
DATA_DIR = Path(os.environ.get("AGESENSE_DATA_DIR", ROOT / "data"))
DB_PATH = Path(os.environ.get("AGESENSE_DB_PATH", DATA_DIR / "agesense_users.sqlite3"))
ACTIVITY = ["Sedentary", "Light", "Moderate", "Active"]
PHOTO_COMPONENT = components.declare_component(
    "agesense_profile_photo",
    path=str(ROOT / "components" / "profile_photo"),
)


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


def _legacy_users():
    if not LEGACY_FILE.exists():
        return {}
    data = json.loads(LEGACY_FILE.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Legacy user file must contain an object: {LEGACY_FILE}")
    return data


def _ensure_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=30)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        with connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS auth_users (
                    username TEXT PRIMARY KEY,
                    salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    profile_json TEXT NOT NULL DEFAULT '{}',
                    email TEXT
                )"""
            )
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(auth_users)")
            }
            if "email" not in columns:
                connection.execute("ALTER TABLE auth_users ADD COLUMN email TEXT")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS auth_migrations (
                    name TEXT PRIMARY KEY
                )"""
            )
            migrated = connection.execute(
                "SELECT 1 FROM auth_migrations WHERE name = ?",
                ("json_users_to_sqlite",),
            ).fetchone()
            if not migrated:
                for username, record in _legacy_users().items():
                    if not isinstance(record, dict):
                        raise ValueError(f"Invalid legacy user record for {username!r}")
                    profile = record.get("profile", {})
                    if not isinstance(profile, dict):
                        raise ValueError(f"Invalid legacy profile for {username!r}")
                    profile_fields = {key: value for key, value in profile.items() if key != "email"}
                    connection.execute(
                        """INSERT OR IGNORE INTO auth_users
                           (username, salt, password_hash, profile_json, email)
                           VALUES (?, ?, ?, ?, ?)""",
                        (
                            username,
                            record["salt"],
                            record["hash"],
                            json.dumps(profile_fields),
                            profile.get("email"),
                        ),
                    )
                connection.execute(
                    "INSERT INTO auth_migrations (name) VALUES (?)",
                    ("json_users_to_sqlite",),
                )
    finally:
        connection.close()


def _user_record(username):
    _ensure_db()
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        row = connection.execute(
            "SELECT username, salt, password_hash, profile_json, email "
            "FROM auth_users WHERE username = ?",
            (username,),
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        return None
    return {
        "username": row["username"],
        "salt": row["salt"],
        "hash": row["password_hash"],
        "profile": json.loads(row["profile_json"]),
        "email": row["email"],
    }


def _email_error(email):
    value = email.strip()
    if value and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        return "Enter a valid email address."
    return None


def _save_user(username, salt, password_hash, profile, email):
    _ensure_db()
    connection = sqlite3.connect(DB_PATH, timeout=30)
    try:
        with connection:
            connection.execute(
                """UPDATE auth_users
                   SET salt = ?, password_hash = ?, profile_json = ?, email = ?
                   WHERE username = ?""",
                (salt, password_hash, json.dumps(profile), email, username),
            )
    finally:
        connection.close()


def register(username, password, name, email=""):
    user = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,20}", user):
        return "Username must be 3-20 letters, numbers or underscores."
    if len(password) < 6:
        return "Password must be at least 6 characters."
    email = email.strip()
    error = _email_error(email)
    if error:
        return error

    _ensure_db()
    if _user_record(user):
        return "That username is already taken."
    salt = secrets.token_hex(16)
    connection = sqlite3.connect(DB_PATH, timeout=30)
    try:
        with connection:
            connection.execute(
                """INSERT INTO auth_users
                   (username, salt, password_hash, profile_json, email)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    user,
                    salt,
                    _hash(password, salt),
                    json.dumps({"name": name.strip() or user}),
                    email or None,
                ),
            )
    except sqlite3.IntegrityError:
        return "That username is already taken."
    finally:
        connection.close()
    return None


def login(username, password):
    record = _user_record(username.strip().lower())
    return bool(record) and hmac.compare_digest(
        record["hash"],
        _hash(password, record["salt"]),
    )


def get_profile():
    user = st.session_state.get("user")
    record = _user_record(user) if user else None
    return record["profile"] if record else {}


def gate():
    if st.session_state.get("user"):
        return st.session_state["user"]
    with st.container(key="login_panel"):
        with st.container(key="login_brand"):
            st.markdown(":material/face_retouching_natural:")
            st.markdown(
                "<div class='login-brand-text'><strong>AGESENSE AI</strong>"
                "<small>Face, skin and health analysis</small></div>",
                unsafe_allow_html=True,
            )
        t_in, t_new = st.tabs(["Log in", "Create account"])
        with t_in:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Log in"):
                    if login(username, password):
                        st.session_state["user"] = username.strip().lower()
                        st.rerun()
                    else:
                        st.error("Wrong username or password.")
        with t_new:
            with st.form("register_form"):
                name = st.text_input("Your name")
                username = st.text_input("Choose a username")
                email = st.text_input("Email (optional)")
                password = st.text_input(
                    "Choose a password (6+ characters)",
                    type="password",
                )
                if st.form_submit_button("Create account"):
                    error = register(username, password, name, email)
                    if error:
                        st.error(error)
                    else:
                        st.session_state["user"] = username.strip().lower()
                        st.rerun()
    return None


def profile_page(username):
    record = _user_record(username)
    if record is None:
        st.error("This account could not be found.")
        return
    profile = record["profile"]
    st.title("Profile")
    st.caption("Your details fill in health forms automatically. Account details are stored securely.")
    initials = "".join(part[0] for part in profile.get("name", "").split()[:2]).upper()
    PHOTO_COMPONENT(username=username, initials=initials or username[:2].upper(), key=f"profile_photo_{username}")

    with st.form("profile_form"):
        st.text_input("Username", value=username, disabled=True)
        name = st.text_input("Full name", value=profile.get("name", ""))
        email = st.text_input("Email", value=record.get("email") or "")
        left, right = st.columns(2)
        age = left.number_input("Age", 1, 100, int(profile.get("age", 25)))
        gender = right.selectbox(
            "Gender",
            ["Male", "Female"],
            index=1 if profile.get("gender") == "Female" else 0,
        )
        left, right = st.columns(2)
        weight = left.number_input("Weight (kg)", 20.0, 250.0, float(profile.get("weight", 65.0)))
        height = right.number_input("Height (cm)", 100.0, 230.0, float(profile.get("height", 170.0)))
        activity_value = profile.get("activity", "Light")
        activity = st.selectbox(
            "Activity",
            ACTIVITY,
            index=ACTIVITY.index(activity_value) if activity_value in ACTIVITY else 1,
        )
        if st.form_submit_button("Save profile"):
            error = _email_error(email)
            if error:
                st.error(error)
            else:
                updated_profile = dict(profile)
                updated_profile.update(
                    name=name.strip(),
                    age=age,
                    gender=gender,
                    weight=weight,
                    height=height,
                    activity=activity,
                )
                _save_user(
                    username,
                    record["salt"],
                    record["hash"],
                    updated_profile,
                    email.strip() or None,
                )
                st.success("Profile saved.")

    with st.form("password_form"):
        st.subheader("Change password")
        current_password = st.text_input("Current password", type="password")
        new_password = st.text_input("New password (6+ characters)", type="password")
        confirm_password = st.text_input("Confirm new password", type="password")
        if st.form_submit_button("Update password"):
            if not login(username, current_password):
                st.error("Current password is wrong.")
            elif len(new_password) < 6:
                st.error("New password must be at least 6 characters.")
            elif new_password != confirm_password:
                st.error("New password and confirmation do not match.")
            else:
                salt = secrets.token_hex(16)
                _save_user(
                    username,
                    salt,
                    _hash(new_password, salt),
                    profile,
                    record["email"],
                )
                st.success("Password changed.")

    if st.button("Log out", key="profile_logout", use_container_width=True):
        st.session_state.pop("user", None)
        st.rerun()
