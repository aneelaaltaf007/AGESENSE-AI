import html
import streamlit as st
import plotly.graph_objects as go
from themes import THEMES

ACTIVITY = ["Sedentary", "Light", "Moderate", "Active"]

def _t():
    return THEMES.get(st.session_state.get("ui_theme", "Clean medical"), THEMES["Clean medical"])

def _style(fig, height):
    t = _t()
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=t["text"]), title_font=dict(size=14))
    return fig

def _bars(items):
    t = _t()
    out = ""
    for label, pct, text in items:
        out += (f'<div style="margin:9px 0"><div style="display:flex;justify-content:space-between;font-size:13px">'
                f'<span>{html.escape(str(label))}</span><span style="color:{t["muted"]}">{html.escape(str(text))}</span></div>'
                f'<div style="height:8px;border-radius:6px;background:{t["border"]}">'
                f'<div style="width:{max(3, min(100, pct)):.0f}%;height:8px;border-radius:6px;background:{t["accent"]}"></div></div></div>')
    st.markdown(out, unsafe_allow_html=True)

def _safe(fn, *args):
    try:
        fn(*args)
    except Exception as err:
        st.caption(f"This panel is unavailable: {err}")

def panel_skin(r, h, key):
    from skin_advice import skin_concerns
    st.markdown("**Skin scores**")
    items = [(n, float(sc), f"{lvl}, {sc:.0f}/100") for n, (sc, lvl, tip) in skin_concerns(r["face"]).items()]
    _bars(items)
    st.caption("Higher means more of that concern. Estimated from the photo, so light and camera change it.")

def panel_nutrition(r, h, key):
    t = _t()
    cal = float(h["cal"])
    parts = [("Carbs", 0.5, 4), ("Protein", 0.2, 4), ("Fat", 0.3, 9)]
    fig = go.Figure(go.Pie(labels=[p[0] for p in parts], values=[p[1] * cal for p in parts], hole=0.64, sort=False,
                           marker=dict(colors=[t["accent"], "#F4A261", "#8AB17D"]), textinfo="label+percent",
                           textfont=dict(color="#FFFFFF" if t["on"] != "#FFFFFF" else t["text"], size=11)))
    fig.update_layout(showlegend=False, title="Daily nutrition plan", annotations=[
        dict(text=f"<b>{cal:.0f}</b><br>kcal", x=0.5, y=0.5, showarrow=False, font=dict(size=15, color=t["text"]))])
    st.plotly_chart(_style(fig, 260), width="stretch", key=key + "_nut")
    g = [cal * p[1] / p[2] for p in parts]
    st.caption(f"About {g[0]:.0f} g carbs, {g[1]:.0f} g protein, {g[2]:.0f} g fat. A typical balanced split, not a personal prescription.")

def panel_profile(r, h, key):
    st.markdown(f"**{h.get('name') or 'Person ' + str(r['id'])}**")
    c = st.columns(2)
    c[0].metric("Age", f"{h['age']}")
    c[1].metric("Gender", r["gender"])
    c = st.columns(2)
    c[0].metric("Looks like", r["age"])
    c[1].metric("BMI", f"{h['bmi']:.1f}")
    st.caption(f"BMI category: {h['cat']}. Age gap {h.get('gap', 0):+.0f} years. {h.get('msg', '')}")

def panel_calories(r, h, key):
    from health_rules import daily_calories
    t = _t()
    vals = [float(daily_calories(h["weight"], h["height"], h["age"], h["gender"], a)[1]) for a in ACTIVITY]
    colors = [t["accent"] if a == h.get("act") else t["border"] for a in ACTIVITY]
    fig = go.Figure(go.Bar(x=ACTIVITY, y=vals, marker_color=colors, text=[f"{v:.0f}" for v in vals], textposition="outside"))
    fig.update_layout(title="Calories needed by activity level", yaxis=dict(visible=False), xaxis=dict(showgrid=False))
    st.plotly_chart(_style(fig, 270), width="stretch", key=key + "_cal")
    st.caption("Highlighted bar is the activity level you chose.")

def panel_sleep(r, h, key):
    t = _t()
    lo, hi, slept = h["sleep"]
    pct = min(100.0, 100.0 * float(slept) / ((float(lo) + float(hi)) / 2))
    fig = go.Figure(go.Indicator(mode="gauge+number", value=pct, number=dict(suffix="%", font=dict(color=t["text"])),
                                 gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=t["accent"]), bgcolor=t["border"])))
    fig.update_layout(title="Sleep goal progress")
    st.plotly_chart(_style(fig, 230), width="stretch", key=key + "_slp")
    st.caption(f"You sleep {slept} h. The goal for your age is {lo}-{hi} h.")

def panel_risk(r, h, key):
    st.markdown("**Health screening**")
    if h.get("risk"):
        _bars([(k.title() + " risk", v * 100, f"{v * 100:.0f}%") for k, v in h["risk"].items()])
        st.caption("Screening estimates from simple ML models, not a diagnosis. See a doctor for any concern.")
    else:
        st.caption("No risk models found. Add diabetes.joblib and heart.joblib to the models folder to enable this panel.")

def panel_plan(r, h, key):
    st.markdown("**Exercise plan**")
    st.markdown("\n".join(f"- {x}" for x in h.get("exercise", [])))
    st.markdown("**Tips for your age**")
    st.markdown("\n".join(f"- {x}" for x in h.get("tips", [])))

def panel_models(r, h, key):
    st.markdown("**How this was made**")
    lines = ["Face detection: YuNet neural network",
             f"Age group: Vision Transformer ({r['conf']}% sure)"]
    if r.get("ml2"):
        lines.append(f"Second opinion: your classical ML model ({r['ml2'][0]}, {r['ml2'][1]}%)")
    lines += [f"Gender: your Keras model ({r['gconf']}% sure)", "Skin and tone: image analysis (colour spaces)"]
    if h.get("risk"):
        lines.append("Screening: your trained ML models")
    st.markdown("\n".join(f"- {x}" for x in lines))

def render_dashboard(r, h, tag):
    key = f"{tag}_{r['id']}"
    st.markdown("#### Health dashboard")
    a, b, c = st.columns([1.1, 1.1, 1])
    for col, fn in ((a, panel_skin), (b, panel_nutrition), (c, panel_profile)):
        with col, st.container(border=True):
            _safe(fn, r, h, key)
    d, e = st.columns([1.6, 1])
    with d, st.container(border=True):
        _safe(panel_calories, r, h, key)
    with e, st.container(border=True):
        _safe(panel_sleep, r, h, key)
    f, g, i = st.columns(3)
    for col, fn in ((f, panel_risk), (g, panel_plan), (i, panel_models)):
        with col, st.container(border=True):
            _safe(fn, r, h, key)