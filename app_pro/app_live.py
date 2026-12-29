"""Live multi-face age estimation (YuNet detector + Vision Transformer).
Run: python app_live.py   then open http://127.0.0.1:5000
"""
import os, threading, time, urllib.request
import cv2
import torch
from flask import Flask, Response, jsonify
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification

MODEL = "nateraw/vit-age-classifier"
YUNET = "face_detection_yunet_2023mar.onnx"
YUNET_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/" + YUNET
HERE = os.path.dirname(os.path.abspath(__file__))

class AgeEngine:
    def __init__(self):
        path = os.path.join(HERE, YUNET)
        if not os.path.exists(path):
            urllib.request.urlretrieve(YUNET_URL, path)
        self.detector = cv2.FaceDetectorYN.create(path, "", (320, 320), 0.8)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.proc = AutoImageProcessor.from_pretrained(MODEL)
        self.model = AutoModelForImageClassification.from_pretrained(MODEL, use_safetensors=True).to(self.device).eval()
        self.labels = [self.model.config.id2label[i] for i in range(len(self.model.config.id2label))]

    def detect(self, frame):
        h, w = frame.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(frame)
        boxes = []
        for f in ([] if faces is None else faces):
            x, y, bw, bh = f[:4]
            m = 0.25  # margin around the face
            x1, y1 = max(0, int(x - m * bw)), max(0, int(y - m * bh))
            x2, y2 = min(w, int(x + (1 + m) * bw)), min(h, int(y + (1 + m) * bh))
            if x2 - x1 > 30 and y2 - y1 > 30:
                boxes.append((x1, y1, x2, y2))
        return boxes

    @torch.no_grad()
    def classify(self, crops):
        images = [Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB)) for c in crops]
        inputs = self.proc(images=images, return_tensors="pt").to(self.device)
        return self.model(**inputs).logits.softmax(1).cpu()

app = Flask(__name__)
lock = threading.Lock()
state = {"jpeg": None, "faces": [], "error": ""}

def overlap(a, b):
    x = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = x * y
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / union if union else 0

def camera_loop(engine):
    cam = cv2.VideoCapture(0)
    tracks, next_id, n = [], 1, 0
    while True:
        ok, frame = cam.read()
        if not ok:
            state["error"] = "Camera not available. Close other camera apps and restart."
            time.sleep(1)
            cam.release(); cam = cv2.VideoCapture(0)
            continue
        state["error"] = ""
        boxes = engine.detect(frame)
        free, current = list(tracks), []
        for box in boxes:
            best = max(free, key=lambda t: overlap(t["box"], box), default=None)
            if best and overlap(best["box"], box) > 0.3:
                free.remove(best)
                best["box"] = box
            else:
                best = {"id": next_id, "box": box, "probs": None}
                next_id += 1
            current.append(best)
        tracks = current
        if tracks and (n % 5 == 0 or any(t["probs"] is None for t in tracks)):
            crops = [frame[t["box"][1]:t["box"][3], t["box"][0]:t["box"][2]] for t in tracks]
            for t, p in zip(tracks, engine.classify(crops)):
                t["probs"] = p if t["probs"] is None else 0.7 * t["probs"] + 0.3 * p
        n += 1
        result = []
        for t in tracks:
            x1, y1, x2, y2 = t["box"]
            conf, i = t["probs"].max(0)
            age, conf = engine.labels[int(i)], round(float(conf) * 100)
            text = f"#{t['id']}  {age}" if conf >= 40 else f"#{t['id']}  {age} ?"
            cv2.rectangle(frame, (x1, y1), (x2, y2), (200, 170, 40), 2)
            cv2.rectangle(frame, (x1, max(0, y1 - 26)), (x1 + 11 * len(text) + 8, y1), (200, 170, 40), -1)
            cv2.putText(frame, text, (x1 + 4, max(18, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (20, 20, 20), 2)
            result.append({"id": t["id"], "age": age, "confidence": conf})
        jpeg = cv2.imencode(".jpg", frame)[1].tobytes()
        with lock:
            state["jpeg"], state["faces"] = jpeg, result

PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Age Estimation Studio</title><style>
:root{--bg:#eef1f4;--card:#fff;--ink:#14222e;--accent:#0f7c8c}
@media(prefers-color-scheme:dark){:root{--bg:#101a22;--card:#1a2833;--ink:#e6edf2;--accent:#45bccc}}
body{margin:0;padding:24px;background:var(--bg);color:var(--ink);font:16px "Segoe UI",sans-serif}
main{display:flex;flex-wrap:wrap;gap:20px}
section{flex:3 1 480px}aside{flex:1 1 260px;background:var(--card);border-radius:12px;padding:18px}
img{width:100%;border-radius:12px;background:#000}
#count{font-size:44px;color:var(--accent);font-weight:600}
.face{padding:10px 0;border-bottom:1px solid var(--bg)}
meter{width:100%}a{color:var(--accent)}
</style><h1>Age Estimation Studio</h1><main>
<section><img src="/video" alt="Live camera"><p><a href="/snapshot" download="snapshot.jpg">Save snapshot</a></p></section>
<aside><div id="count">0</div>faces in view<div id="list"></div>
<p><small>Ages are estimates. A ? on the video means low confidence.</small></p></aside></main>
<script>
setInterval(async()=>{try{
const d=await (await fetch('/stats')).json();
count.textContent=d.faces.length;
list.innerHTML=d.error||d.faces.map(f=>`<div class="face">Person ${f.id}: <b>${f.age}</b> years<meter max="100" value="${f.confidence}"></meter><small>${f.confidence}% confidence</small></div>`).join('')||'<p>Look at the camera to start.</p>';
}catch(e){list.textContent='Server stopped. Run app_live.py again.'}},700);
</script>"""

@app.route("/")
def home():
    return PAGE

@app.route("/video")
def video():
    def frames():
        while True:
            if state["jpeg"]:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + state["jpeg"] + b"\r\n"
            time.sleep(0.04)
    return Response(frames(), mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route("/snapshot")
def snapshot():
    return Response(state["jpeg"] or b"", mimetype="image/jpeg")

@app.route("/stats")
def stats():
    with lock:
        return jsonify(faces=state["faces"], error=state["error"])

if __name__ == "__main__":
    threading.Thread(target=camera_loop, args=(AgeEngine(),), daemon=True).start()
    app.run(host="127.0.0.1", port=5000, threaded=True)
