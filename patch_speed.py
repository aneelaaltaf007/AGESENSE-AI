from pathlib import Path

ROOT = Path(__file__).resolve().parent
STUDIO = ROOT / "studio.py"
LIVE = ROOT / "src" / "pages" / "1_Live_Multi_Face.py"

HEADER = ('import os\n'
          'os.environ["HF_HUB_OFFLINE"] = "1"\n'
          'os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"\n'
          'os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"\n')

LIVE_EDITS = [
    ("remove top-level face_utils import",
     "from face_utils import crop_face, load_model, predict_age_gender\n", ""),
    ("lazy engine",
     "engine, gmodel = get_engine(), get_gender_model()",
     "class _Lazy:\n    def __getattr__(self, name):\n        return getattr(get_engine(), name)\nengine = _Lazy()"),
    ("lazy gender model",
     "def get_gender_model():\n    return load_model()",
     "def get_gender_model():\n    from face_utils import load_model\n    return load_model()"),
    ("lazy crop_face",
     "def kface(img, box):\n    x1, y1, x2, y2 = box",
     "def kface(img, box):\n    from face_utils import crop_face\n    x1, y1, x2, y2 = box"),
    ("lazy predict_age_gender",
     "        g, c, _ = predict_age_gender(gmodel, face)",
     "        from face_utils import predict_age_gender\n        g, c, _ = predict_age_gender(get_gender_model(), face)"),
    ("camera switch",
     "with t_live:\n",
     'with t_live:\n'
     '    if not st.toggle("Turn on live camera (loads the AI models)"):\n'
     '        st.info("Use Take photo or Upload photo for quick results. Turn this on for the live camera.")\n'
     '        st.stop()\n'
     '    get_engine(); get_gender_model()\n'),
]

def backup(p):
    b = p.with_suffix(p.suffix + ".bak")
    if not b.exists():
        b.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")

# studio.py
text = STUDIO.read_text(encoding="utf-8")
if "HF_HUB_OFFLINE" in text:
    print("studio.py: already patched")
else:
    backup(STUDIO)
    STUDIO.write_text(HEADER + text, encoding="utf-8")
    print("studio.py: speed settings added")

# live page
text = LIVE.read_text(encoding="utf-8")
backup(LIVE)
for name, old, new in LIVE_EDITS:
    if new in text and old not in text.replace(new, ""):
        print(f"  already done: {name}")
    elif old in text:
        text = text.replace(old, new, 1)
        print(f"  OK: {name}")
    else:
        print(f"  NOT FOUND: {name}  (tell me this line)")
LIVE.write_text(text, encoding="utf-8")
print("Done. Run: python -m streamlit run studio.py")