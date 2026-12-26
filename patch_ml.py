from pathlib import Path

LIVE = Path(__file__).resolve().parent / "src" / "pages" / "1_Live_Multi_Face.py"
text = LIVE.read_text(encoding="utf-8")
bak = Path(str(LIVE) + ".bak5")
if not bak.exists():
    bak.write_text(text, encoding="utf-8")

old = '''            if r["conf"] < 40:
                st.info(f"The model is unsure. Second guess: {r['alt']}.")
'''
new = old + '''            try:
                if "ml2" not in r:
                    from second_opinion import classical_age
                    r["ml2"] = classical_age(r["face"])
                st.caption(f"Second opinion (your classical ML model): age group {r['ml2'][0]} ({r['ml2'][1]}%)")
            except Exception as err:
                st.caption(f"Second opinion unavailable: {err}")
'''
if "Second opinion" in text:
    print("already done")
elif old in text:
    LIVE.write_text(text.replace(old, new, 1), encoding="utf-8")
    print("OK: second opinion added")
else:
    print("NOT FOUND: could not find the low-confidence lines in render_results")