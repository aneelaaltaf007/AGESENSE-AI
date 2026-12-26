
import streamlit as st

THEMES = {
    "Clean medical": dict(
        bg="#F1F7FB",
        card="#FFFFFF",
        border="#DCE7EF",
        text="#172B4D",
        muted="#64748B",
        accent="#0F8B8D",
        dark="#087477",
        on="#FFFFFF",
        radius=16,
        extra="box-shadow:0 5px 20px rgba(23,43,77,.05);"
    ),

    "Glass": dict(
        bg="linear-gradient(135deg,#EAF4FF 0%,#E5F5F5 55%,#F0F8FF 100%)",
        card="rgba(255,255,255,0.78)",
        border="rgba(255,255,255,0.9)",
        text="#172B4D",
        muted="#64748B",
        accent="#0F8B8D",
        dark="#087477",
        on="#FFFFFF",
        radius=18,
        extra="backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);box-shadow:0 8px 25px rgba(23,43,77,.06);"
    ),

    "Dark tech": dict(
        bg="#0B1524",
        card="#142338",
        border="#263B52",
        text="#E8F1F8",
        muted="#A5B8C9",
        accent="#2DD4BF",
        dark="#5EEAD4",
        on="#08201F",
        radius=16,
        extra="box-shadow:0 8px 28px rgba(0,0,0,.20);"
    ),

    "Soft skincare": dict(
        bg="#F0F8F7",
        card="#FFFFFF",
        border="#D9EBE7",
        text="#203B3B",
        muted="#718785",
        accent="#0F8B8D",
        dark="#087477",
        on="#FFFFFF",
        radius=18,
        extra="box-shadow:0 5px 20px rgba(15,139,141,.06);"
    ),
}


def css(name):
    t = THEMES.get(name, THEMES["Clean medical"])

    cards = (
        "div[data-testid='stMetric'],"
        "div[data-testid='stExpander'],"
        "div[data-testid='stForm'],"
        "div[data-testid='stFileUploader'],"
        "section[data-testid='stFileUploaderDropzone']"
    )

    prims = [
        "button[data-testid='stBaseButton-primary']",
        "button[data-testid='stBaseButton-primaryFormSubmit']",
        "button[data-testid='stBaseButton-secondaryFormSubmit']"
    ]

    prim = ",".join(prims)
    prim_p = ",".join(p + " p" for p in prims)

    return f"""
    <style>

    .stApp {{
        background: {t['bg']};
        color: {t['text']};
    }}

    .stApp p,
    .stApp label,
    .stApp li,
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4 {{
        color: {t['text']};
    }}

    .stApp small,
    .stApp [data-testid='stCaptionContainer'],
    div[data-testid='stMetricLabel'] p {{
        color: {t['muted']};
    }}

    header[data-testid='stHeader'] {{
        background: transparent;
    }}

    #MainMenu,
    footer {{
        visibility: hidden;
    }}

    .block-container {{
        padding-top: 1.8rem;
        padding-bottom: 2.5rem;
        max-width: 1350px;
    }}

    .brand {{
        display: flex;
        align-items: baseline;
        gap: 12px;
        flex-wrap: wrap;
    }}

    .brand b {{
        font-size: 30px;
        font-weight: 800;
        color: {t['dark']};
        letter-spacing: .8px;
    }}

    .brand span {{
        font-size: 14px;
        color: {t['muted']};
    }}

    {cards} {{
        background: {t['card']};
        border: 1px solid {t['border']};
        border-radius: {t['radius']}px;
        {t['extra']}
    }}

    div[data-testid='stMetric'] {{
        padding: 16px;
        transition: transform .2s ease;
    }}

    div[data-testid='stMetric']:hover {{
        transform: translateY(-2px);
        border-color: {t['accent']};
    }}

    div[data-testid='stMetricValue'] {{
        font-weight: 750;
    }}

    div[data-testid='stForm'] {{
        padding: 18px;
    }}

    section[data-testid='stSidebar'] {{
        background: {t['card']};
        border-right: 1px solid {t['border']};
    }}

    section[data-testid='stSidebar'] > div {{
        padding-top: 1.5rem;
    }}

    div[data-baseweb='input'] > div,
    div[data-baseweb='select'] > div,
    div[data-baseweb='textarea'] > div,
    textarea {{
        background: {t['card']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: {max(t['radius'] - 4, 8)}px !important;
    }}

    div[data-baseweb='input'] input,
    div[data-baseweb='select'] div,
    textarea {{
        color: {t['text']} !important;
    }}

    div[data-baseweb='input']:focus-within,
    div[data-baseweb='select']:focus-within,
    div[data-baseweb='textarea']:focus-within {{
        border-color: {t['accent']} !important;
        box-shadow: 0 0 0 2px {t['accent']}22 !important;
    }}

    button[data-testid^='stBaseButton'] {{
        border-radius: {max(t['radius'] - 2, 8)}px;
        font-weight: 600;
        transition: all .2s ease;
    }}

    button[data-testid='stBaseButton-secondary'] {{
        background: {t['card']};
        border: 1px solid {t['border']};
        color: {t['text']};
    }}

    button[data-testid='stBaseButton-secondary']:hover {{
        border-color: {t['accent']};
        color: {t['accent']};
    }}

    {prim} {{
        background: {t['accent']} !important;
        border: 1px solid {t['accent']} !important;
    }}

    {prim_p} {{
        color: {t['on']} !important;
        font-weight: 650;
    }}

    button[role='tab'] {{
        font-size: 14px;
        font-weight: 600;
        padding: 11px 18px;
    }}

    button[role='tab'][aria-selected='true'],
    button[role='tab'][aria-selected='true'] p {{
        color: {t['accent']} !important;
    }}

    div[data-baseweb='tab-highlight'] {{
        background: {t['accent']} !important;
    }}

    div[data-testid='stExpander'] {{
        overflow: hidden;
    }}

    div[data-testid='stExpander'] summary {{
        font-weight: 600;
    }}

    div[data-testid='stProgress'] div[role='progressbar'] > div {{
        background: {t['accent']};
    }}

    div[data-testid='stAlert'] {{
        border-radius: {t['radius']}px;
        border: 1px solid {t['border']};
    }}

    div[data-testid='stChatMessage'] {{
        background: {t['card']};
        border: 1px solid {t['border']};
        border-radius: {t['radius']}px;
        padding: 12px;
    }}

    section[data-testid='stFileUploaderDropzone'] {{
        border: 1px dashed {t['accent']};
        border-radius: {t['radius']}px;
    }}

    .stImage img {{
        border-radius: {t['radius']}px;
    }}

    @media (max-width: 768px) {{
        .block-container {{
            padding-top: 1rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }}

        .brand b {{
            font-size: 24px;
        }}
    }}

    </style>
    """


def apply_theme(name):
    st.markdown(css(name), unsafe_allow_html=True)
