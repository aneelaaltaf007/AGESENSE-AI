from pathlib import Path

ROOT = Path(__file__).resolve().parent
THEMES = ROOT / "themes.py"
LIVE = ROOT / "src" / "pages" / "1_Live_Multi_Face.py"

def edit(path, name, old, new):
    text = path.read_text(encoding="utf-8")
    bak = Path(str(path) + ".bak4")
    if not bak.exists():
        bak.write_text(text, encoding="utf-8")
    if new in text:
        print(f"  already done: {name}")
    elif old in text:
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
        print(f"  OK: {name}")
    else:
        print(f"  NOT FOUND: {name}")

edit(THEMES, "sidebar colours",
     "header[data-testid='stHeader']{{background:transparent;}}",
     "header[data-testid='stHeader']{{background:transparent;}}\n"
     "section[data-testid='stSidebar']{{background:{t['card']};border-right:1px solid {t['border']};}}")

HOOK = '''    try:
        from history_store import record_scan
        if st.session_state.get("_saved_" + tag) is not results:
            st.session_state["_saved_" + tag] = results
            record_scan(st.session_state.get("user"), tag, shown, results)
    except Exception:
        pass
'''
edit(LIVE, "save scans to history",
     '    if st.session_state.get("gerr"):\n',
     HOOK + '    if st.session_state.get("gerr"):\n')
print("Done.")