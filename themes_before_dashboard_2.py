import streamlit as st

THEMES = {
    "Clean medical": dict(bg="#F4F8FA", card="#FFFFFF", border="#E1E8ED", text="#14222E", muted="#5D6B77",
                          accent="#0F7C8C", dark="#0B5560", on="#FFFFFF", radius=12,
                          extra="box-shadow:0 1px 3px rgba(16,24,40,.06);"),
    "Glass": dict(bg="linear-gradient(135deg,#DCE8FF 0%,#EAD9FF 50%,#FFE0EC 100%)", card="rgba(255,255,255,0.55)",
                  border="rgba(255,255,255,0.8)", text="#1B2340", muted="#4A5578", accent="#5B6CFF", dark="#3A44B8",
                  on="#FFFFFF", radius=18, extra="backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);"),
    "Dark tech": dict(bg="#0B1220", card="#141E30", border="#24324A", text="#E6EDF5", muted="#93A4BD",
                      accent="#38BDF8", dark="#7DD3FC", on="#06121F", radius=10, extra=""),
    "Soft skincare": dict(bg="#FFF5F8", card="#FFFFFF", border="#F4DCE6", text="#3B2A3F", muted="#7E6A85",
                          accent="#B5548A", dark="#8E3B68", on="#FFFFFF", radius=20,
                          extra="box-shadow:0 2px 6px rgba(181,84,138,.08);"),
}

def css(name):
    t = THEMES.get(name, THEMES["Clean medical"])
    cards = ("div[data-testid='stMetric'],div[data-testid='stExpander'],div[data-testid='stForm'],"
             "section[data-testid='stFileUploaderDropzone'],div[data-testid='stVerticalBlockBorderWrapper']")
    prims = ["button[data-testid='stBaseButton-primary']",
             "button[data-testid='stBaseButton-primaryFormSubmit']",
             "button[data-testid='stBaseButton-secondaryFormSubmit']"]
    prim = ",".join(prims)
    prim_p = ",".join(p + " p" for p in prims)
    return f"""<style>
.stApp{{background:{t['bg']};}}
.stApp,.stApp p,.stApp label,.stApp li,.stApp span,.stApp h1,.stApp h2,.stApp h3,.stApp h4{{color:{t['text']};}}
.stApp small,.stApp [data-testid='stCaptionContainer'],div[data-testid='stMetricLabel'] p{{color:{t['muted']};}}
header[data-testid='stHeader']{{background:transparent;}}
section[data-testid='stSidebar']{{background:{t['card']};border-right:1px solid {t['border']};}}
section[data-testid='stSidebar'] h3{{font-size:1.05rem;font-weight:600;}}
#MainMenu,footer{{visibility:hidden;}}
.block-container{{padding-top:1.6rem;max-width:1250px;}}
.brand{{display:flex;align-items:baseline;gap:12px;}}
.brand b{{font-size:30px;font-weight:700;color:{t['dark']};letter-spacing:.5px;}}
.brand span{{font-size:14px;color:{t['muted']};}}
{cards}{{background:{t['card']};border:1px solid {t['border']};border-radius:{t['radius']}px;{t['extra']}}}
div[data-testid='stMetric']{{padding:12px 16px;}}
div[data-testid='stMetricValue']{{font-size:1.5rem;font-weight:600;}}
div[data-testid='stMetricLabel'] p{{font-size:.8rem;}}
div[data-testid='stForm']{{padding:16px;}}
div[data-testid='stImage'] img{{border-radius:{max(t['radius']-2,8)}px;}}
div[data-baseweb='input'],div[data-baseweb='select']>div,textarea{{background:{t['card']}!important;border-radius:{max(t['radius']-4,6)}px;}}
div[data-baseweb='input'] input,div[data-baseweb='select'] div,textarea{{color:{t['text']}!important;}}
button[role='tab']{{font-size:15px;font-weight:500;padding:10px 18px;}}
button[role='tab'][aria-selected='true'],button[role='tab'][aria-selected='true'] p{{color:{t['accent']}!important;}}
div[data-baseweb='tab-highlight']{{background:{t['accent']}!important;}}
button[data-testid^='stBaseButton']{{border-radius:{max(t['radius']-2,8)}px;font-weight:500;background:{t['card']};
  border:1px solid {t['border']};color:{t['text']};}}
{prim}{{background:{t['accent']}!important;border:0!important;}}
{prim_p}{{color:{t['on']}!important;}}
div[data-testid='stProgress'] div[role='progressbar']{{height:8px;border-radius:6px;}}
div[data-testid='stProgress'] div[role='progressbar']>div{{background:{t['accent']};border-radius:6px;}}
</style>"""

def apply_theme(name):
    # st.html applies <style> directly; fall back to markdown on very old Streamlit versions
    if hasattr(st, "html"):
        st.html(css(name))
    else:
        st.markdown(css(name), unsafe_allow_html=True)