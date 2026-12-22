
import streamlit as st

THEMES = {
    "Clean medical": dict(
        bg="#F4F7FC",
        card="#FFFFFF",
        border="#E2E8F0",
        text="#172033",
        muted="#64748B",
        accent="#2563EB",
        dark="#1D4ED8",
        on="#FFFFFF",
        radius=14,
        extra="box-shadow:0 4px 18px rgba(15,23,42,.04);"
    ),

    # Premium dark glassmorphism theme
    "Glass": dict(
        bg="radial-gradient(ellipse at top left,#202044 0%,#10162A 42%,#080D19 100%)",
        card="rgba(20,28,49,0.90)",
        border="rgba(139,92,246,0.25)",
        text="#F1F5FF",
        muted="#A0AEC8",
        accent="#9667FF",
        dark="#B69AFF",
        on="#FFFFFF",
        radius=18,
        extra=(
            "backdrop-filter:blur(16px);"
            "-webkit-backdrop-filter:blur(16px);"
            "box-shadow:0 8px 28px rgba(0,0,0,.22);"
        )
    ),

    "Dark tech": dict(
        bg="#080D1B",
        card="#111A2D",
        border="#26334D",
        text="#E8EEFF",
        muted="#9AAAC5",
        accent="#8B5CF6",
        dark="#A78BFA",
        on="#FFFFFF",
        radius=16,
        extra="box-shadow:0 8px 28px rgba(0,0,0,.20);"
    ),

    "Soft skincare": dict(
        bg="#FFF5F8",
        card="#FFFFFF",
        border="#F4DCE6",
        text="#3B2A3F",
        muted="#806D86",
        accent="#B5548A",
        dark="#8E3B68",
        on="#FFFFFF",
        radius=20,
        extra="box-shadow:0 5px 20px rgba(142,59,104,.06);"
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

    /* ==================================
       MAIN APPLICATION BACKGROUND
    ================================== */

    .stApp {{
        background: {t['bg']} !important;
        color: {t['text']};
    }}

    .block-container {{
        padding-top: 1.8rem;
        padding-bottom: 2.5rem;
        max-width: 1350px;
    }}

    /* Main text */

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

    /* Header */

    header[data-testid='stHeader'] {{
        background: transparent;
    }}

    #MainMenu,
    footer {{
        visibility: hidden;
    }}

    /* ==================================
       AGESENSE AI BRANDING
    ================================== */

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
        background: transparent;
        letter-spacing: .8px;
    }}

    .brand span {{
        font-size: 14px;
        color: {t['muted']};
    }}

    /* ==================================
       SIDEBAR DESIGN
    ================================== */

    section[data-testid='stSidebar'] {{
        background: linear-gradient(
            180deg,
            #111A30 0%,
            #0C1426 55%,
            #080E1B 100%
        ) !important;

        border-right: 1px solid rgba(139,92,246,.28);
    }}

    section[data-testid='stSidebar'] > div {{
        background: transparent !important;
        padding-top: 1.5rem;
    }}

    div[data-testid='stSidebarContent'] {{
        background: transparent !important;
    }}

    /* Sidebar text */

    section[data-testid='stSidebar'] p,
    section[data-testid='stSidebar'] label,
    section[data-testid='stSidebar'] span,
    section[data-testid='stSidebar'] h1,
    section[data-testid='stSidebar'] h2,
    section[data-testid='stSidebar'] h3,
    section[data-testid='stSidebar'] summary {{
        color: #E8EEFF !important;
    }}

    section[data-testid='stSidebar'] small {{
        color: #A0AEC8 !important;
    }}

    /* Sidebar expanders and profile */

    section[data-testid='stSidebar'] div[data-testid='stExpander'] {{
        background: rgba(30,42,68,.75) !important;
        border: 1px solid rgba(139,92,246,.24);
        border-radius: 14px;
        overflow: hidden;
    }}

    section[data-testid='stSidebar'] div[data-testid='stExpander'] summary:hover {{
        background: rgba(139,92,246,.10);
    }}

    /* Sidebar tabs */

    section[data-testid='stSidebar'] button[role='tab'] {{
        color: #A0AEC8 !important;
        font-weight: 600;
    }}

    section[data-testid='stSidebar'] button[role='tab'][aria-selected='true'] {{
        color: #B69AFF !important;
    }}

    /* Sidebar buttons */

    section[data-testid='stSidebar'] button {{
        border-radius: 10px;
    }}

    section[data-testid='stSidebar'] button:hover {{
        border-color: {t['accent']};
    }}

    /* ==================================
       CARDS AND PANELS
    ================================== */

    {cards} {{
        background: {t['card']} !important;
        border: 1px solid {t['border']};
        border-radius: {t['radius']}px;
        {t['extra']}
    }}

    div[data-testid='stMetric'] {{
        padding: 16px;
        transition: transform .2s ease, border-color .2s ease;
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

    /* ==================================
       INPUT FIELDS AND FORMS
    ================================== */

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

    /* ==================================
       BUTTONS
    ================================== */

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
        background: linear-gradient(
            135deg,
            {t['accent']},
            #536DFA
        ) !important;
        border: 0 !important;
    }}

    {prim_p} {{
        color: {t['on']} !important;
        font-weight: 650;
    }}

    /* ==================================
       TABS
    ================================== */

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

    /* ==================================
       EXPANDERS
    ================================== */

    div[data-testid='stExpander'] {{
        overflow: hidden;
    }}

    div[data-testid='stExpander'] summary {{
        font-weight: 600;
    }}

    /* ==================================
       PROGRESS AND ALERTS
    ================================== */

    div[data-testid='stProgress'] div[role='progressbar'] > div {{
        background: {t['accent']};
    }}

    div[data-testid='stAlert'] {{
        border-radius: {t['radius']}px;
        border: 1px solid {t['border']};
    }}

    /* ==================================
       AI ASSISTANT CHAT
    ================================== */

    div[data-testid='stChatMessage'] {{
        background: {t['card']};
        border: 1px solid {t['border']};
        border-radius: {t['radius']}px;
        padding: 12px;
    }}

    /* ==================================
       FILE UPLOADER
    ================================== */

    section[data-testid='stFileUploaderDropzone'] {{
        background: {t['card']};
        border: 1px dashed {t['accent']};
        border-radius: {t['radius']}px;
    }}

    /* Dropdown */

    div[data-baseweb='popover'] {{
        border-radius: 12px;
    }}

    /* Images */

    .stImage img {{
        border-radius: {t['radius']}px;
    }}

    /* ==================================
       RESPONSIVE DESIGN
    ================================== */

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
