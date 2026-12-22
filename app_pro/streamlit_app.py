import threading, time
from collections import Counter
import av, cv2, numpy as np, streamlit as st
from streamlit_webrtc import webrtc_streamer, VideoProcessorBase
from app_live import AgeEngine, overlap

st.set_page_config(page_title="Age Estimation Studio", page_icon="🙂", layout="wide")

@st.cache_resource(show_spinner="Loading the AI models (first time takes a few minutes)...")
def get_engine():
    return AgeEngine()

engine = get_engine()

class Processor(VideoProcessorBase):
    def __init__(self):
        self.tracks, self.next_id, self.n = [], 1, 0
        self.faces, self.seen = [], {}
        self.lock = threading.Lock()

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")
        free, current = list(self.tracks), []
        for box in engine.detect(img):
            best = max(free, key=lambda t: overlap(t["box"], box), default=None)
            if best and overlap(best["box"], box) > 0.3:
                free.remove(best); best["box"] = box
            else:
                best = {"id": self.next_id, "box": box, "probs": None}; self.next_id += 1
            current.append(best)
        self.tracks = current
        if current and (self.n % 5 == 0 or any(t["probs"] is None for t in current)):
            crops = [img[t["box"][1]:t["box"][3], t["box"][0]:t["box"][2]] for t in current]
            for t, p in zip(current, engine.classify(crops)):
                t["probs"] = p if t["probs"] is None else 0.7 * t["probs"] + 0.3 * p
        self.n += 1
        result = []
        for t in current:
            x1, y1, x2, y2 = t["box"]
            conf, i = t["probs"].max(0)
            age, conf = engine.labels[int(i)], round(float(conf) * 100)
            text = f"#{t['id']} {age}" + ("" if conf >= 40 else " ?")
            cv2.rectangle(img, (x1, y1), (x2, y2), (200, 170, 40), 2)
            cv2.putText(img, text, (x1 + 2, max(18, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 170, 40), 2)
            result.append({"id": t["id"], "age": age, "confidence": conf})
        with self.lock:
            self.faces = result
            for f in result:
                self.seen[f["id"]] = f["age"]
        return av.VideoFrame.from_ndarray(img, format="bgr24")

st.sidebar.title("Age Estimation Studio")
page = st.sidebar.radio("Menu", ["Live Camera", "Upload Photo", "About"])

if page == "Live Camera":
    st.title("Live Camera")
    st.caption("Press START and allow camera access. Several faces are tracked at once.")
    left, right = st.columns([3, 2])
    with left:
        ctx = webrtc_streamer(key="age", video_processor_factory=Processor,
                              media_stream_constraints={"video": True, "audio": False},
                              async_processing=True)
    with right:
        count, people, chart = st.empty(), st.empty(), st.empty()
    while ctx.state.playing:
        proc = ctx.video_processor
        if proc:
            with proc.lock:
                faces, seen = list(proc.faces), dict(proc.seen)
            count.metric("Faces in view", len(faces))
            with people.container():
                for f in faces:
                    st.write(f"**Person {f['id']}**: {f['age']} years")
                    st.progress(f["confidence"], text=f"{f['confidence']}% confident")
            c = Counter(seen.values())
            chart.bar_chart({l: c.get(l, 0) for l in engine.labels})
        time.sleep(0.5)

elif page == "Upload Photo":
    st.title("Upload Photo")
    up = st.file_uploader("Choose a photo with one or more faces", type=["jpg", "jpeg", "png"])
    if up:
        img = cv2.imdecode(np.frombuffer(up.getvalue(), np.uint8), cv2.IMREAD_COLOR)
        s = 1280 / max(img.shape[:2])
        if s < 1:
            img = cv2.resize(img, None, fx=s, fy=s)
        boxes = engine.detect(img)
        if not boxes:
            st.warning("No face found. Try a clearer, front-facing photo.")
        else:
            probs = engine.classify([img[y1:y2, x1:x2] for x1, y1, x2, y2 in boxes])
            rows = []
            for i, ((x1, y1, x2, y2), p) in enumerate(zip(boxes, probs), 1):
                top = p.topk(2)
                age = engine.labels[int(top.indices[0])]
                rows.append((i, age, round(float(top.values[0]) * 100), engine.labels[int(top.indices[1])]))
                cv2.rectangle(img, (x1, y1), (x2, y2), (200, 170, 40), 3)
                cv2.putText(img, f"#{i} {age}", (x1 + 4, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 170, 40), 2)
            a, b = st.columns([3, 2])
            a.image(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            for i, age, conf, alt in rows:
                b.write(f"**Person {i}**: {age} years (or {alt})")
                b.progress(conf, text=f"{conf}% confident")
else:
    st.title("About")
    st.write("Faces are found with the YuNet detector. Each face is classified into an age range by a Vision Transformer.")
    st.write("Results are estimates, not exact ages. Accuracy drops with poor light, blur, side views, glasses or masks. A ? means the model is unsure.")
    st.caption("Everything runs on this computer. Images are not stored.")