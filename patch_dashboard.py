import re
from pathlib import Path

LIVE = Path(__file__).resolve().parent / "src" / "pages" / "1_Live_Multi_Face.py"
text = LIVE.read_text(encoding="utf-8")
bak = Path(str(LIVE) + ".bak6")
if not bak.exists():
    bak.write_text(text, encoding="utf-8")

# 1. keep the form values so the charts can use them
extra = ", weight=weight, height=height, gender=gender, act=act"
if "weight=weight, height=height" in text:
    print("  already done: form values")
elif "exercise=exercise_plan(age, bm, act)" in text:
    text = text.replace("exercise=exercise_plan(age, bm, act)", "exercise=exercise_plan(age, bm, act)" + extra, 1)
    print("  OK: form values")
else:
    print("  NOT FOUND: form values (the line with exercise=exercise_plan(age, bm, act))")

# 2. show the dashboard after the line that prints the tips
if "render_dashboard" in text:
    print("  already done: dashboard")
else:
    lines = text.split("\n")
    idx = next((i for i, l in enumerate(lines) if '**Tips:**' in l), None)
    if idx is None:
        print('  NOT FOUND: dashboard (no line containing **Tips:**)')
    else:
        pad = re.match(r"\s*", lines[idx]).group(0)
        block = [pad + "try:",
                 pad + "    from dashboard_ui import render_dashboard",
                 pad + "    render_dashboard(r, h, tag)",
                 pad + "except Exception as err:",
                 pad + '    st.warning(f"Dashboard unavailable: {err}")']
        lines[idx + 1:idx + 1] = block
        text = "\n".join(lines)
        print("  OK: dashboard")
LIVE.write_text(text, encoding="utf-8")
print("Done.")