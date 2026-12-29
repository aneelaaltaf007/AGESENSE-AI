import os, re, sys, tempfile, threading, time
from collections import Counter
from pathlib import Path
import av, cv2, numpy as np, streamlit as st
from streamlit_webrtc import webrtc_streamer, VideoProcessorBase
from runtime_config import get_setting
import history_store as hs

HERE = Path(__file__).resolve()
sys.path.append(str(HERE.parents[2] / "app_pro")); sys.path.append(str(HERE.parents[1]))
from app_live import AgeEngine, overlap
from skin_extra import skin_tone, texture_score
from skin_advice import color_advice, skin_concerns, undertone, exercise_plan
from health_rules import age_group_tips, bmi, bmi_category, daily_calories, sleep_range, water_litres
from report_pdf import make_pdf

st.set_page_config(page_title="Face, Skin and Health Studio", layout="wide")
ACTIVITY = ["Sedentary", "Light", "Moderate", "Active"]  # same choices as src\app.py

@st.cache_resource(show_spinner="Loading AI models (first time takes a few minutes)...")
def get_engine():
    return AgeEngine()

@st.cache_resource
def get_gender_model():
    from face_utils import load_model
    return load_model()

class _Lazy:
    def __getattr__(self, name):
        return getattr(get_engine(), name)
engine = _Lazy()


def _rtc_configuration():
    ice_servers = [{"urls": ["stun:stun.l.google.com:19302"]}]
    turn_urls = [
        url.strip()
        for url in get_setting("WEBRTC_TURN_URLS").split(",")
        if url.strip()
    ]
    if turn_urls:
        username = get_setting("WEBRTC_TURN_USERNAME")
        credential = get_setting("WEBRTC_TURN_CREDENTIAL")
        if username and credential:
            ice_servers.append(
                {"urls": turn_urls, "username": username, "credential": credential}
            )
        else:
            st.warning(
                "TURN URLs are set, but both WEBRTC_TURN_USERNAME and "
                "WEBRTC_TURN_CREDENTIAL are required."
            )
    return {"iceServers": ice_servers}


def age_mid(label):
    n = [int(x) for x in re.findall(r"\d+", label)]
    return 75 if ("more" in label or "+" in label or len(n) < 2) else int(sum(n[:2]) / 2) or 1

def kface(img, box):
    from face_utils import crop_face
    x1, y1, x2, y2 = box
    try:
        return crop_face(img, (x1, y1, x2 - x1, y2 - y1))
    except Exception:
        return img[y1:y2, x1:x2]

def gender_of(face):
    try:
        from face_utils import predict_age_gender
        g, c, _ = predict_age_gender(get_gender_model(), face)
        return g, float(c) * 100
    except Exception as err:
        st.session_state["gerr"] = str(err)
        return "?", 0.0

def vote(t, g, c):
    s = t.setdefault("g", {}).setdefault(g, [0.0, 0]); s[0] += c; s[1] += 1

def gender_result(t):
    g = t.get("g")
    if not g: return "?", 0
    k = max(g, key=lambda x: g[x][1]); return k, round(g[k][0] / g[k][1])

def analyse_image(img):
    s = 1280 / max(img.shape[:2])
    if s < 1: img = cv2.resize(img, None, fx=s, fy=s)
    boxes, results, shown = engine.detect(img), [], img.copy()
    if boxes:
        probs = engine.classify([img[y1:y2, x1:x2] for x1, y1, x2, y2 in boxes])
        for i, (b, p) in enumerate(zip(boxes, probs), 1):
            top, face = p.topk(2), kface(img, b)
            gen, gc = gender_of(face)
            r = dict(id=i, age=engine.labels[int(top.indices[0])], conf=round(float(top.values[0]) * 100),
                     alt=engine.labels[int(top.indices[1])], gender=gen, gconf=round(gc), face=face)
            results.append(r)
            cv2.rectangle(shown, b[:2], b[2:], (200, 170, 40), 3)
            cv2.putText(shown, f"#{i} {r['age']} {gen}", (b[0] + 4, max(20, b[1] - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 170, 40), 2)
    return shown, results

def swatch_row(title, items):
    import html as _h
    st.markdown(f"**{title}**")
    out = ""
    for item in items:
        if isinstance(item, (tuple, list)) and len(item) > 1:
            name, col = str(item[0]), item[1]
        else:
            name, col = str(item), "#cccccc"
        col = col if isinstance(col, str) and col.startswith("#") else "#cccccc"
        out += (f'<div class="swatch-item"><span class="swatch-sample" style="background:{col}"></span>'
                f'{_h.escape(name)}</div>')
    st.markdown(f'<div class="swatch-list">{out}</div>', unsafe_allow_html=True)

UNDERTONE_TIPS = {
    "warm": "Warm undertone: gold jewellery, earthy and warm shades, olive, coral and cream usually suit you.",
    "cool": "Cool undertone: silver jewellery, blue, emerald, plum and true red usually suit you.",
    "neutral": "Neutral undertone: both gold and silver work, and you can wear most colours.",
}

def render_skin(face):
    lines = []
    try:
        tone, tex = skin_tone(face), texture_score(face)
        concerns, under = skin_concerns(face), undertone(face)
        palette, note = color_advice(tone["ita"] if tone else None, under)
    except Exception as err:
        st.warning(f"Skin analysis failed: {err}"); return lines
    a, b = st.columns(2)
    with a:
        for name, (score, level, tip) in concerns.items():
            st.progress(int(min(max(score, 0), 100)), text=f"{name}: {level} ({score:.0f}/100)"); st.caption(tip)
            lines.append(f"{name}: {level} ({score:.0f}/100)")
    with b:
        if tone:
            st.markdown(f'<span style="display:inline-block;width:50px;height:24px;border-radius:6px;background:{tone["hex"]};'
                        f'vertical-align:middle;margin-right:8px"></span>**{tone["category"]}** (ITA {tone["ita"]:.0f}°)', unsafe_allow_html=True)
            st.caption(tone["advice"]); lines.append(f"Skin tone: {tone['category']}")
        st.write(f"Undertone: **{under}**"); st.caption(note)
        st.markdown("**Colours**")
        swatch_row("Colours that suit you", palette["best"])
        st.caption(UNDERTONE_TIPS.get(str(under).lower(), ""))
        swatch_row("Colours to avoid near your face", palette["avoid"])
        st.write(f"Forehead texture: **{tex:.0f}/100** (rough estimate)")
        lines.append(f"Undertone: {under}")
    return lines

def health_block(r, tag):
    k = f"{tag}_h{r['id']}"
    res_key = k + "_result"
    try:
        from auth_simple import get_profile
        P = get_profile() if r["id"] == 1 else {}
    except Exception:
        P = {}
    with st.form(k):
        c = st.columns(3)
        name = c[0].text_input("Name", f"Person {r['id']}")
        gender = c[1].selectbox("Gender", ["Male", "Female"], index=1 if r["gender"] == "Female" else 0)
        age = c[2].number_input("Age", 1, 100, age_mid(r["age"]))
        c = st.columns(3)
        weight = c[0].number_input("Weight (kg)", 20.0, 250.0, 65.0)
        height = c[1].number_input("Height (cm)", 100.0, 230.0, 170.0)
        act = c[2].selectbox("Activity", ACTIVITY, index=1)
        sleep = st.slider("Hours you sleep", 3.0, 12.0, 7.0, 0.5)
        go = st.form_submit_button("Analyse health")
    if go:
        try:
            bm = bmi(weight, height)
            lo, hi = sleep_range(age)
            st.session_state[res_key] = dict(
                name=name, age=age, bmi=bm, cat=bmi_category(bm),
                cal=daily_calories(weight, height, age, gender, act)[1],
                water=water_litres(weight), sleep=(lo, hi, sleep),
                tips=age_group_tips(age), exercise=exercise_plan(age, bm, act), weight=weight, height=height, gender=gender, act=act)
        except Exception as err:
            st.error(f"Health calculation failed: {err}")
    return st.session_state.get(res_key)

def render_results(shown, results, tag):
    if shown is not None:
        st.markdown('<span class="agesense-result-marker"></span>', unsafe_allow_html=True)
        st.image(cv2.cvtColor(shown, cv2.COLOR_BGR2RGB), width=560)
    if not results:
        st.warning("No face found. Use better light and face the camera.")
        return
    history_key = f"_history_saved_{tag}"
    if st.session_state.get(history_key) is not results:
        hs.record_scan(st.session_state.get("user"), tag, shown, results)
        st.session_state[history_key] = results
    if st.session_state.get("gerr"):
        st.warning(f"Gender model problem: {st.session_state['gerr']}")
    for r in results:
        with st.expander(f"Person {r['id']}: age {r['age']}, {r['gender']} ({r['gconf']}%)",
                         expanded=len(results) == 1):
            st.markdown("#### Age & gender")
            m = st.columns(4)
            m[0].metric("Age group", r["age"])
            m[1].metric("Age confidence", f"{r['conf']}%")
            m[2].metric("Gender", r["gender"])
            m[3].metric("Gender confidence", f"{r['gconf']}%")
            if r["conf"] < 40:
                st.info(f"The model is unsure. Second guess: {r['alt']}.")
            st.markdown("#### Skin")
            skin_lines = render_skin(r["face"])
            st.markdown("#### Health")
            h = health_block(r, tag)
            if h:
                n = st.columns(4)
                n[0].metric("BMI", f"{h['bmi']:.1f}", h["cat"])
                n[1].metric("Calories/day", f"{h['cal']:.0f}")
                n[2].metric("Water (L)", h["water"])
                n[3].metric("Sleep goal", f"{h['sleep'][0]}-{h['sleep'][1]} h")
                st.write("**Exercise:** " + "; ".join(map(str, h["exercise"])))
                st.write("**Tips:** " + "; ".join(map(str, h["tips"])))
                try:
                    from dashboard_ui import render_dashboard
                    render_dashboard(r, h, tag)
                except Exception as err:
                    st.warning(f"Dashboard unavailable: {err}")
                try:
                    sec = {
                        "Face analysis": [f"Age group {r['age']} ({r['conf']}%)",
                                          f"Gender {r['gender']} ({r['gconf']}%)"],
                        "Skin": skin_lines,
                        "Health": [f"BMI {h['bmi']:.1f} ({h['cat']})",
                                   f"Calories {h['cal']:.0f} kcal",
                                   f"Water {h['water']} L/day",
                                   f"Sleep goal {h['sleep'][0]}-{h['sleep'][1]} h"],
                        "Exercise plan": h["exercise"],
                        "Tips": h["tips"],
                    }
                    st.download_button(
                        "Download PDF report",
                        make_pdf({"name": h["name"], "sections": sec}),
                        file_name=f"report_person_{r['id']}.pdf",
                        mime="application/pdf",
                        key=f"{tag}_pdf{r['id']}",
                    )
                except Exception as err:
                    st.warning(f"PDF failed: {err}")

class Processor(VideoProcessorBase):
    def __init__(self):
        self.tracks, self.next_id, self.n, self.latest = [], 1, 0, None
        self.faces, self.seen, self.lock = [], {}, threading.Lock()

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24"); raw = img.copy()
        free, current = list(self.tracks), []
        for box in engine.detect(img):
            best = max(free, key=lambda t: overlap(t["box"], box), default=None)
            if best and overlap(best["box"], box) > 0.3: free.remove(best); best["box"] = box
            else: best = {"id": self.next_id, "box": box, "probs": None}; self.next_id += 1
            current.append(best)
        self.tracks = current
        if current and (self.n % 5 == 0 or any(t["probs"] is None for t in current)):
            crops = [img[t["box"][1]:t["box"][3], t["box"][0]:t["box"][2]] for t in current]
            for t, p in zip(current, engine.classify(crops)):
                t["probs"] = p if t["probs"] is None else 0.7 * t["probs"] + 0.3 * p
        for t in current:
            if self.n % 10 == 0 or "g" not in t: vote(t, *gender_of(kface(img, t["box"])))
        self.n += 1
        result = []
        for t in current:
            x1, y1, x2, y2 = t["box"]; conf, i = t["probs"].max(0)
            age, conf = engine.labels[int(i)], round(float(conf) * 100); gen, gc = gender_result(t)
            cv2.rectangle(img, (x1, y1), (x2, y2), (200, 170, 40), 2)
            cv2.putText(img, f"#{t['id']} {age} {gen} {gc}%", (x1 + 2, max(18, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 170, 40), 2)
            result.append(dict(id=t["id"], age=age, confidence=conf, gender=gen, gconf=gc))
        with self.lock:
            self.faces, self.latest = result, raw
            for f in result: self.seen[f["id"]] = f["age"]
        return av.VideoFrame.from_ndarray(img, format="bgr24")

def cached(tag, key, fn):
    s = st.session_state
    if s.get(tag + "_key") != key: s[tag + "_key"] = key; s[tag] = fn()
    return s.get(tag)

st.title("Face, Skin and Health Studio")
st.caption("Age group, gender and skin results are estimates, not medical facts. Health numbers are general wellness guidance.")
t_cam, t_photo, t_video, t_live = st.tabs(["Take photo", "Upload photo", "Upload video", "Live camera"])

with t_cam:
    cam = st.camera_input("Take a photo (everyone should face the camera)")
    if cam:
        data = cam.getvalue()
        res = cached("cam", hash(data), lambda: analyse_image(cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)))
        render_results(*res, "cam")

with t_photo:
    up = st.file_uploader("Photo with one or more faces", type=["jpg", "jpeg", "png"])
    if up:
        data = up.getvalue()
        res = cached("photo", hash(data), lambda: analyse_image(cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)))
        render_results(*res, "photo")

with t_video:
    vid = st.file_uploader("Short video with faces", type=["mp4", "mov", "avi", "mkv"])
    if vid and st.button("Analyse video", type="primary"):
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=Path(vid.name).suffix); tmp.write(vid.getvalue()); tmp.close()
        cap = cv2.VideoCapture(tmp.name); fps = cap.get(cv2.CAP_PROP_FPS) or 25
        step, total = max(1, int(fps * 0.5)), int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        tracks, nid, idx, samples, bar = [], 1, 0, 0, st.progress(0, text="Analysing video...")
        while samples < 150:
            ok, frame = cap.read()
            if not ok: break
            if idx % step == 0:
                samples += 1; s = 960 / max(frame.shape[:2])
                if s < 1: frame = cv2.resize(frame, None, fx=s, fy=s)
                boxes = engine.detect(frame)
                if boxes:
                    probs, used = engine.classify([frame[y1:y2, x1:x2] for x1, y1, x2, y2 in boxes]), []
                    for box, p in zip(boxes, probs):
                        t = max([t for t in tracks if t not in used], key=lambda t: overlap(t["box"], box), default=None)
                        if not t or overlap(t["box"], box) < 0.2:
                            t = {"id": nid, "psum": 0, "n": 0, "area": 0}; nid += 1; tracks.append(t)
                        used.append(t); t["box"], t["psum"], t["n"] = box, t["psum"] + p, t["n"] + 1
                        f = kface(frame, box); vote(t, *gender_of(f)); area = (box[2] - box[0]) * (box[3] - box[1])
                        if area > t["area"]: t["area"], t["face"] = area, f
            idx += 1; bar.progress(min(idx / total, 1.0), text="Analysing video...")
        cap.release(); os.remove(tmp.name); bar.empty()
        people = [t for t in tracks if t["n"] >= 2 and "face" in t] or [t for t in tracks if "face" in t]
        out = []
        for t in people:
            m = t["psum"] / t["n"]; top = m.topk(2); gen, gc = gender_result(t)
            out.append(dict(id=t["id"], age=engine.labels[int(top.indices[0])], conf=round(float(top.values[0]) * 100),
                            alt=engine.labels[int(top.indices[1])], gender=gen, gconf=gc, face=t["face"]))
        st.session_state["video"] = (None, out)
    if "video" in st.session_state and vid:
        st.caption("People are matched by position. Someone who leaves and returns may be counted twice.")
        render_results(*st.session_state["video"], "video")

with t_live:
    if not st.toggle("Turn on live camera (loads the AI models)"):
        st.info("Use Take photo or Upload photo for quick results. Turn this on for the live camera.")
        st.stop()
    get_engine(); get_gender_model()
    st.caption("Press START and allow the camera. Click Capture to analyse everyone in view (age, gender, skin, health).")
    left, right = st.columns([3, 2])
    with left:
        ctx = webrtc_streamer(key="age", video_processor_factory=Processor,
                              rtc_configuration=_rtc_configuration(),
                              media_stream_constraints={
                                  "video": {"zoom": {"ideal": 1}},
                                  "audio": False,
                              }, async_processing=True,
                              video_html_attrs={"autoPlay": True, "controls": False, "muted": True},
                              translations={"select_device": "Change camera"})
    with right:
        count, people, chart = st.empty(), st.empty(), st.empty()
    if st.button("Capture photo and analyse", type="primary"):
        proc = ctx.video_processor
        if proc and proc.latest is not None:
            with proc.lock: frame = proc.latest.copy()
            st.session_state["live"] = analyse_image(frame)
        else:
            st.info("Press START first and wait until the video appears.")
    if "live" in st.session_state:
        render_results(*st.session_state["live"], "live")
    while ctx.state.playing:
        proc = ctx.video_processor
        if proc:
            with proc.lock: faces, seen = list(proc.faces), dict(proc.seen)
            count.metric("Faces in view", len(faces))
            with people.container():
                for f in faces:
                    st.write(f"**Person {f['id']}**: {f['age']} years, {f['gender']} ({f['gconf']}%)")
                    st.progress(f["confidence"], text=f"Age confidence {f['confidence']}%")
            c = Counter(seen.values())
            chart.bar_chart(
                {label: c.get(label, 0) for label in sorted(engine.labels, key=age_mid)},
                color="#0F766E",
            )
        time.sleep(0.5)