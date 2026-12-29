import os

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


def get_setting(name, default=""):
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except StreamlitSecretNotFoundError:
        return default
