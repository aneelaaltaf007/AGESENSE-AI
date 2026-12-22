from pathlib import Path

LIVE = Path(__file__).resolve().parent / "src" / "pages" / "1_Live_Multi_Face.py"
text = LIVE.read_text(encoding="utf-8")
bak = LIVE.with_suffix(".py.bak3")
if not bak.exists():
    bak.write_text(text, encoding="utf-8")

SWATCH = '''def swatch_row(title, items):
    import html as _h
    st.markdown(f"**{title}**")
    out = ""
    for item in items:
        if isinstance(item, (tuple, list)) and len(item) > 1:
            name, col = str(item[0]), item[1]
        else:
            name, col = str(item), "#cccccc"
        col = col if isinstance(col, str) and col.startswith("#") else "#cccccc"
        out += ('<span style="display:inline-block;margin:0 10px 8px 0;text-align:center;font-size:12px">'
                f'<span style="display:block;width:46px;height:46px;border-radius:50%;background:{col};'
                f'border:1px solid rgba(0,0,0,.15)"></span>{_h.escape(name)}</span>')
    st.markdown(out, unsafe_allow_html=True)

UNDERTONE_TIPS = {
    "warm": "Warm undertone: gold jewellery, earthy and warm shades, olive, coral and cream usually suit you.",
    "cool": "Cool undertone: silver jewellery, blue, emerald, plum and true red usually suit you.",
    "neutral": "Neutral undertone: both gold and silver work, and you can wear most colours.",
}

def render_skin(face):'''

EDITS = [
    ("swatch helper", "def render_skin(face):", SWATCH),
    ("best colours",
     '        st.write("Best colours: " + ", ".join(n for n, _ in palette["best"]))',
     '        swatch_row("Colours that suit you", palette["best"])\n'
     '        st.caption(UNDERTONE_TIPS.get(str(under).lower(), ""))'),
    ("avoid colours",
     '        st.write("Avoid near face: " + ", ".join(n for n, _ in palette["avoid"]))',
     '        swatch_row("Colours to avoid near your face", palette["avoid"])'),
    ("profile lookup",
     '    res_key = k + "_result"\n',
     '    res_key = k + "_result"\n'
     '    try:\n        from auth_simple import get_profile\n        P = get_profile() if r["id"] == 1 else {}\n'
     '    except Exception:\n        P = {}\n'),
    ("profile name", 'f"Person {r[\'id\']}", key=k + "_n")', 'P.get("name") or f"Person {r[\'id\']}", key=k + "_n")'),
    ("profile gender", 'index=1 if r["gender"] == "Female" else 0, key=k + "_g")',
     'index=1 if (P.get("gender") or r["gender"]) == "Female" else 0, key=k + "_g")'),
    ("profile age", '"Your real age", 1, 100, age_mid(r["age"]), key=k + "_a")',
     '"Your real age", 1, 100, int(P.get("age") or age_mid(r["age"])), key=k + "_a")'),
    ("profile weight", '20.0, 250.0, 65.0, key=k + "_w")', '20.0, 250.0, float(P.get("weight") or 65.0), key=k + "_w")'),
    ("profile height", '100.0, 230.0, 170.0, key=k + "_h")', '100.0, 230.0, float(P.get("height") or 170.0), key=k + "_h")'),
    ("profile activity", 'ACTIVITY, index=1, key=k + "_act")',
     'ACTIVITY, index=ACTIVITY.index(P["activity"]) if P.get("activity") in ACTIVITY else 1, key=k + "_act")'),
]
for name, old, new in EDITS:
    if new in text:
        print(f"  already done: {name}")
    elif old in text:
        text = text.replace(old, new, 1)
        print(f"  OK: {name}")
    else:
        print(f"  NOT FOUND: {name}")
LIVE.write_text(text, encoding="utf-8")
print("Done.")