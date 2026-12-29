"""Skin insights, care plan and AI assistant for FaceInsight AI."""
import re

from runtime_config import get_setting

SEV_COLOR = {"Mild": "#F59E0B", "Moderate": "#F97316", "High": "#EF4444"}
SEV_ORDER = {"High": 0, "Moderate": 1, "Mild": 2}

QUICK = ["What problems do I have?", "What should I do?", "Morning routine",
         "Night routine", "Which ingredients?", "Explain my scores"]

RULES = [
    {"key": "oil", "title": "Excess oil / shine",
     "amount": lambda s: s["oiliness"], "trigger": 40, "high": 70,
     "meaning": "Your face reflects a lot of light, which usually points to extra oil (sebum). Camera flash or strong light can exaggerate this.",
     "advice": "Cleanse twice a day with a gentle oil-free cleanser, but do not over-wash because that can increase oil. Use a light gel moisturiser and blot instead of scrubbing.",
     "look_for": "Niacinamide, low-strength salicylic acid (BHA), zinc, and a clay mask once a week."},
    {"key": "red", "title": "Redness",
     "amount": lambda s: s["redness"], "trigger": 55, "high": 80,
     "meaning": "There are stronger red tones across the face. Common causes are sensitivity, irritation, sun exposure, heat or flushing.",
     "advice": "Avoid harsh scrubs, hot water and strong actives for now. Use fragrance-free products and daily SPF. If redness comes with burning, itching or bumps for weeks, see a dermatologist.",
     "look_for": "Niacinamide, centella (cica), aloe, ceramides. Azelaic acid can help, but ask a pharmacist or doctor first."},
    {"key": "spots", "title": "Dark spots / uneven pigmentation",
     "amount": lambda s: min(100.0, s["spots"] * 5), "trigger": 40, "high": 80,
     "meaning": "Some areas are clearly darker than the rest of your skin. This can reflect sun-related pigmentation, old marks, or just shadows from the lighting.",
     "advice": "Use SPF 30+ every day and reapply outdoors. Do not pick at marks. Fading takes weeks to months, so stay consistent.",
     "look_for": "Vitamin C (morning), niacinamide, azelaic acid, alpha arbutin. A retinoid at night can help once your skin is used to it."},
    {"key": "texture", "title": "Rough texture",
     "amount": lambda s: 100 - s["smoothness"], "trigger": 45, "high": 65,
     "meaning": "The skin surface looks uneven in the photo. This is often linked to dryness, dead-skin build-up, visible pores or small bumps.",
     "advice": "Keep skin hydrated and exfoliate gently 1-2 times a week. Do not over-exfoliate, which damages the skin barrier.",
     "look_for": "Hyaluronic acid, glycerin, ceramides, and a mild acid such as lactic or mandelic acid."},
    {"key": "tone", "title": "Uneven skin tone",
     "amount": lambda s: 100 - s["evenness"], "trigger": 45, "high": 65,
     "meaning": "Brightness varies a lot across the face. This can come from uneven pigmentation, dullness, or uneven lighting in the photo.",
     "advice": "First retake the photo in soft, even, front-facing light. If it stays uneven, use daily SPF and a brightening routine.",
     "look_for": "Vitamin C, niacinamide, SPF 30+, gentle exfoliation."},
]


def age_group(age):
    if age < 13:
        return "Child"
    if age < 20:
        return "Teen"
    if age < 35:
        return "Young adult"
    if age < 55:
        return "Adult"
    return "Senior"


def find_issues(skin):
    if not skin:
        return []
    out = []
    for r in RULES:
        amount = float(r["amount"](skin))
        if amount < r["trigger"]:
            continue
        mid = (r["trigger"] + r["high"]) / 2
        sev = "High" if amount >= r["high"] else "Moderate" if amount >= mid else "Mild"
        out.append({"key": r["key"], "title": r["title"], "severity": sev,
                    "color": SEV_COLOR[sev], "amount": min(100.0, amount),
                    "meaning": r["meaning"], "advice": r["advice"], "look_for": r["look_for"]})
    out.sort(key=lambda i: (SEV_ORDER[i["severity"]], -i["amount"]))
    return out


def care_plan(issues, age):
    keys = {i["key"] for i in issues}
    oily, red = "oil" in keys, "red" in keys
    am = ["Cleanse with a gentle " + ("oil-free gel " if oily else "hydrating ")
          + "cleanser (water only is fine if your skin feels tight)."]
    if keys & {"oil", "red", "tone"}:
        am.append("Niacinamide serum (2-5%) to balance oil and calm the skin.")
    if keys & {"spots", "tone"}:
        am.append("Vitamin C serum. Start with 2-3 mornings a week if your skin is sensitive.")
    if oily:
        am.append("Moisturise with a light gel moisturiser.")
    elif keys & {"texture", "red"}:
        am.append("Moisturise with a ceramide-based cream.")
    else:
        am.append("Moisturise with a simple, fragrance-free moisturiser.")
    am.append("Finish with broad-spectrum SPF 30+ (about two finger-lengths) and reapply every 2-3 hours outdoors.")

    pm = ["Cleanse well. Use a second cleanse if you wore sunscreen or makeup."]
    if red:
        pm.append("Soothing serum with centella or aloe. Skip strong actives until the redness settles.")
    elif keys & {"texture", "spots", "tone"} and age >= 18:
        pm.append("1-2 nights a week: a mild exfoliating acid (lactic or mandelic). Do not combine it with a retinoid on the same night.")
    if age >= 30 and not red:
        pm.append("Optional: a retinoid, pea-sized, 2 nights a week to start. Not for pregnancy. Ask a doctor or pharmacist first.")
    pm.append("Moisturise with a barrier-friendly cream.")

    weekly = ["Patch-test every new product on your jawline or inner arm for 24-48 hours.",
              "Change your pillowcase and clean your phone screen weekly."]
    if "texture" in keys:
        weekly.insert(0, "Hydrating mask once or twice a week.")
    if oily:
        weekly.insert(0, "Clay mask once a week on the oily areas only.")
    return {"am": am, "pm": pm, "weekly": weekly}


def lifestyle_tips():
    return ["Drink water regularly through the day.",
            "Sleep 7-9 hours. Skin repairs itself at night.",
            "Eat plenty of fruit, vegetables and healthy fats; limit very sugary and highly processed food.",
            "Avoid touching or picking your face, and do not smoke.",
            "Wear sunglasses and a hat in strong sun, on top of SPF.",
            "Manage stress with walking, exercise or breathing breaks."]


def age_note(age):
    base = "Your age is an AI estimate (usually within about 5 years). "
    if age < 20:
        return base + "For teens and children keep care simple: gentle cleanser, moisturiser and SPF. Avoid strong acids and retinoids unless a doctor advises them."
    if age < 35:
        return base + "Focus on prevention: daily SPF, an antioxidant such as vitamin C, and a consistent, simple routine."
    if age < 55:
        return base + "Add barrier support and hydration. Sun protection is the biggest factor for slowing visible ageing. A retinoid is the most researched option, but ask a professional first."
    return base + "Skin tends to be drier and thinner. Use richer moisturisers, gentle cleansing and strict SPF, and have any new or changing spot or mole checked by a dermatologist."


# ---------------------------------------------------------------- assistant
SYSTEM = (
    "You are the skin-care assistant inside the FaceInsight AI dashboard. "
    "You only know the numeric analysis results given below; you cannot see the photo. "
    "Answer clearly and practically in short sections or bullets. Explain what the results suggest, "
    "what the person can do, and what ingredients or habits help. "
    "Be honest that these are image-based estimates affected by lighting, camera and makeup, "
    "and that this is not a medical diagnosis. You cannot diagnose acne, rashes, moles or diseases; "
    "for painful, spreading, bleeding or changing spots, or anything persistent, recommend a dermatologist. "
    "Do not guess ethnicity, ancestry or health conditions. Keep answers under about 250 words."
)

NO_SKIN = ("Skin analysis is not available for this photo (it is turned off, or not enough skin was visible). "
           "Turn it on in Settings and retake the photo in soft, even, front-facing light.")


def ai_mode():
    return "Claude" if get_setting("ANTHROPIC_API_KEY") else "Offline"


def context_text(p):
    s = p["skin"]
    lines = [f"Estimated age: {p['age']:.0f} years (about +/- 5)",
             f"Gender estimate: {p['gender']} ({p['conf'] * 100:.0f}% confidence)"]
    if s:
        lines += [f"Skin score: {s['overall']:.0f}/100", f"Skin tone label: {s['tone']}",
                  f"Evenness: {s['evenness']:.0f}/100 (higher is better)",
                  f"Smoothness: {s['smoothness']:.0f}/100 (higher is better)",
                  f"Redness: {s['redness']:.0f}/100 (lower is better)",
                  f"Oiliness/shine: {s['oiliness']:.0f}/100 (lower is better)",
                  f"Dark spots: {min(100, s['spots'] * 5):.0f}/100 (lower is better)",
                  f"Brightness: {s['brightness']:.0f}/100"]
        if p["issues"]:
            lines.append("Flagged concerns: " + "; ".join(f"{i['title']} ({i['severity']})" for i in p["issues"]))
        else:
            lines.append("Flagged concerns: none")
    else:
        lines.append("Skin analysis: not available for this photo")
    return "\n".join(lines)


def _clean_history(history):
    msgs = [{"role": m["role"], "content": m["content"]} for m in history][-10:]
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    return msgs


def claude_answer(history, p):
    key = get_setting("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        resp = client.messages.create(
            model=get_setting("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
            max_tokens=700,
            system=SYSTEM + "\n\nANALYSIS RESULTS:\n" + context_text(p),
            messages=_clean_history(history),
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
        return text or None
    except Exception:
        return None


def intro_message(p):
    n = len(p["issues"])
    s = p["skin"]
    line = f"I analysed your photo: about **{p['age']:.0f} years**, **{p['gender']}**"
    if s:
        line += f", skin score **{s['overall']:.0f}/100**, **{n} concern(s)** flagged"
    return (line + ". Ask me what the results mean, what problems you have, what to do, "
            "or which routine and ingredients suit you.")


def _issues_md(p):
    if not p["skin"]:
        return NO_SKIN
    if not p["issues"]:
        return ("Good news: no skin concern crossed the warning level in this photo. "
                "Keep up gentle cleansing, a moisturiser and daily SPF.")
    rows = [f"- **{i['title']}** ({i['severity']}): {i['meaning']}" for i in p["issues"]]
    return "Here is what I see in your results:\n\n" + "\n".join(rows) + "\n\nAsk me about any of them, or about your routine."


def _todo_md(p):
    if not p["skin"]:
        return NO_SKIN
    if not p["issues"]:
        return ("Nothing needs urgent attention. Maintain your basics: gentle cleanser, moisturiser, "
                "SPF 30+ every morning, enough water and sleep.")
    rows = [f"- **{i['title']}**: {i['advice']}" for i in p["issues"]]
    return ("What I would do, in order of priority:\n\n" + "\n".join(rows)
            + "\n\nFor everyone: SPF 30+ daily, introduce one new product at a time, and see a dermatologist if a concern persists or gets worse.")


def _routine_md(p, which):
    plan = care_plan(p["issues"], p["age"])
    out = []
    for key, title in (("am", "Morning routine"), ("pm", "Night routine")):
        if which in (key, "both"):
            out.append(f"**{title}**\n\n" + "\n".join(f"{n}. {t}" for n, t in enumerate(plan[key], 1)))
    return "\n\n".join(out)


def _ingredients_md(p):
    if not p["issues"]:
        return ("Basics that suit most skin: a gentle cleanser, a ceramide or hyaluronic moisturiser, "
                "and broad-spectrum SPF 30+. Add vitamin C in the morning if you want extra glow.")
    rows = [f"- **{i['title']}**: {i['look_for']}" for i in p["issues"]]
    return "Ingredients to look for:\n\n" + "\n".join(rows) + "\n\nIntroduce one new product at a time and patch-test first."


def _scores_md(p):
    s = p["skin"]
    if not s:
        return NO_SKIN
    return (f"- **Skin score {s['overall']:.0f}/100**: a blend of evenness, smoothness, redness, shine and dark areas.\n"
            f"- **Evenness {s['evenness']:.0f}**: how uniform your skin brightness is (higher is better).\n"
            f"- **Smoothness {s['smoothness']:.0f}**: how smooth the surface looks (higher is better).\n"
            f"- **Redness {s['redness']:.0f}**: strength of red tones (lower is better).\n"
            f"- **Oiliness {s['oiliness']:.0f}**: shiny, light-reflecting areas (lower is better).\n"
            f"- **Dark spots {min(100, s['spots'] * 5):.0f}**: share of clearly darker areas (lower is better).\n"
            f"- **Skin tone: {s['tone']}**: from the ITA angle ({s['ita']:.0f} deg), a measure of skin lightness.\n\n"
            "These are image-based estimates. Lighting, camera and makeup change them, and they are not a medical diagnosis.")


SPECIFIC = {
    "oil": ("oil", "shine", "greas"),
    "red": ("red", "irritat", "sensitiv"),
    "spots": ("spot", "dark", "pigment", "mark"),
    "texture": ("textur", "rough", "dry", "pore", "smooth"),
    "tone": ("uneven", "dull"),
}


def local_answer(q, p):
    t = q.lower().strip()

    def has(*words):
        return any(w in t for w in words)

    if t in ("hi", "hello", "hey") or t.startswith(("hi ", "hello ", "hey ")):
        return intro_message(p)
    if has("doctor", "dermatolog", "disease", "acne", "pimple", "rash", "mole", "cancer",
           "diagnos", "infection", "eczema", "psoria"):
        return ("I cannot diagnose skin conditions from a photo, and this tool only measures colour and texture. "
                "See a dermatologist for acne that is painful or scarring, rashes, itching, bleeding, or any mole or spot that "
                "is new, changing, asymmetric or growing. Early checks are worth it.")
    if has("wrinkle", "fine line", "ageing", "aging"):
        return ("Wrinkles and fine lines are not measured directly here. The age estimate comes from overall facial features. "
                "For visible ageing the best-supported steps are daily SPF, a retinoid (ask a professional) and good hydration.")
    if has("explain", "score", "metric", "skin tone", "number", "ita"):
        return _scores_md(p)
    if has("morning"):
        return _routine_md(p, "am")
    if has("night", "evening"):
        return _routine_md(p, "pm")
    if has("routine", "steps"):
        return _routine_md(p, "both")
    if has("ingredient", "product", "serum", "cream", "cleanser", "moistur", "sunscreen", "spf", "buy"):
        return _ingredients_md(p)
    if has("should i do", "what to do", "what can i do", "advice", "improve", "fix", "tips", "recommend", "need", "help"):
        return _todo_md(p)
    if has("problem", "issue", "concern", "wrong", "summary", "overview", "result"):
        return _issues_md(p)
    if re.search(r"\b(age|old|young|years)\b", t):
        a = p["age"]
        return (f"The model estimates about **{a:.0f} years** (typically within about 5 years either way, so roughly "
                f"{max(1, a - 5):.0f}-{a + 5:.0f}). It reads facial features, not your real age. Lighting, angle, makeup and glasses affect it.")
    for key, words in SPECIFIC.items():
        if has(*words):
            hit = [i for i in p["issues"] if i["key"] == key]
            if not p["skin"]:
                return NO_SKIN
            if not hit:
                return "I did not flag that concern in this photo. If you notice it in real life, retake the photo in better light and ask again."
            i = hit[0]
            return (f"**{i['title']}** ({i['severity']})\n\n{i['meaning']}\n\n**What to do:** {i['advice']}\n\n**Look for:** {i['look_for']}")
    if has("diet", "food", "eat", "water", "sleep", "stress", "lifestyle", "habit"):
        return "Habits that help skin:\n\n" + "\n".join("- " + x for x in lifestyle_tips())
    return (intro_message(p) + "\n\nTry: *What problems do I have?*, *What should I do?*, *Morning routine*, "
            "*Which ingredients?* or *Explain my scores*.")


def answer(history, p):
    text = claude_answer(history, p)
    if text:
        return text, "Claude"
    return local_answer(history[-1]["content"], p), "Offline"