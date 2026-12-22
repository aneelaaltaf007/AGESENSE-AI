"""Age Estimation Studio: run  python app_pro\\app_studio.py  ->  http://127.0.0.1:5000"""
import base64, threading
from collections import Counter
import cv2, numpy as np
from flask import Flask, Response, jsonify, request
import time
from app_live import AgeEngine, camera_loop, state, lock

app = Flask(__name__)
engine = AgeEngine()
seen = {}  # person id -> latest age group (this session only)

PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Age Estimation Studio</title><style>
:root{--bg:#eef1f4;--card:#fff;--ink:#14222e;--mute:#5d6b77;--line:#dde3e8;--accent:#0f7c8c;--on:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#0f1a22;--card:#192733;--ink:#e6edf2;--mute:#9aabb8;--line:#2a3b49;--accent:#45bccc;--on:#08222a}}
*{box-sizing:border-box}body{margin:0;display:flex;min-height:100vh;background:var(--bg);color:var(--ink);font:16px "Segoe UI",system-ui,sans-serif}
nav{width:220px;background:var(--card);border-right:1px solid var(--line);padding:20px 12px;position:sticky;top:0;height:100vh}
nav h1{font-size:18px;margin:0 8px 20px}
nav button{display:block;width:100%;text-align:left;padding:11px 12px;margin-bottom:4px;border:0;border-radius:8px;background:none;color:var(--ink);font:inherit;cursor:pointer}
nav button:hover{background:var(--bg)}nav button.on{background:var(--accent);color:var(--on)}
main{flex:1;padding:28px;min-width:0}h2{margin:0 0 16px}
.page{display:none}.page.on{display:block}
.grid{display:flex;flex-wrap:wrap;gap:20px}.grid>.big{flex:3 1 460px}.grid>.side{flex:1 1 260px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px}
img.v{width:100%;border-radius:10px;background:#000;display:block}
.num{font-size:44px;font-weight:600;color:var(--accent)}
.face{padding:10px 0;border-bottom:1px solid var(--line)}meter{width:100%}small,.mute{color:var(--mute)}
.btn{background:var(--accent);color:var(--on);border:0;border-radius:8px;padding:10px 16px;font:inherit;cursor:pointer;text-decoration:none;display:inline-block}
.row{display:flex;align-items:center;gap:10px;margin:8px 0}.row span:first-child{width:90px}
.bar{height:18px;background:var(--accent);border-radius:4px;min-width:2px}
@media(max-width:700px){body{display:block}nav{width:auto;height:auto;position:static;display:flex;flex-wrap:wrap}nav h1{width:100%}nav button{width:auto}}
</style>
<nav><h1>Age Estimation Studio</h1>
<button class="on" data-p="live">Live Camera</button><button data-p="upload">Upload Photo</button>
<button data-p="insights">Insights</button><button data-p="about">About</button></nav>
<main>
<div class="page on" id="live"><h2>Live Camera</h2><div class="grid">
<div class="big card"><img class="v" src="/video" alt="Live camera"><p><a class="btn" href="/snapshot" download="snapshot.jpg">Save snapshot</a></p></div>
<div class="side card"><div class="num" id="count">0</div>faces in view<div id="list"></div></div></div></div>
<div class="page" id="upload"><h2>Upload Photo</h2><div class="card">
<p class="mute">Choose a photo with one or more faces. It is analysed on this computer and not saved.</p>
<input type="file" id="file" accept="image/*"> <button class="btn" onclick="send()">Analyse</button>
<p id="msg" class="mute"></p><div class="grid"><div class="big"><img class="v" id="out" hidden></div><div class="side" id="res"></div></div></div></div>
<div class="page" id="insights"><h2>Insights</h2><div class="card">
<p><span class="num" id="people">0</span> different people seen this session</p><div id="bars"></div>
<p><button class="btn" onclick="fetch('/reset',{method:'POST'})">Reset</button></p></div></div>
<div class="page" id="about"><h2>About</h2><div class="card">
<p>Faces are found with the YuNet detector. Each face is classified into an age range by a Vision Transformer (ViT).</p>
<p>Results are estimates, not exact ages. Accuracy drops with poor light, blur, side views, glasses or masks. A “?” means the model is unsure.</p>
<p class="mute">Everything runs on this computer. Camera images are not stored.</p></div></div>
</main>
<script>
const $=id=>document.getElementById(id);
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
document.querySelectorAll('nav button,.page').forEach(e=>e.classList.remove('on'));
b.classList.add('on');$(b.dataset.p).classList.add('on')});
const row=f=>`<div class="face">Person ${f.id}: <b>${f.age}</b> years<meter max="100" value="${f.confidence}"></meter><small>${f.confidence}% confident${f.alt?' · or '+f.alt:''}</small></div>`;
setInterval(async()=>{try{const d=await (await fetch('/stats')).json();
$('count').textContent=d.faces.length;
$('list').innerHTML=d.error||d.faces.map(row).join('')||'<p class="mute">Look at the camera to start.</p>'}catch(e){}
if($('insights').classList.contains('on')){const d=await (await fetch('/insights')).json();
$('people').textContent=d.people;const m=Math.max(1,...d.counts);
$('bars').innerHTML=d.labels.map((l,i)=>`<div class="row"><span>${l}</span><div class="bar" style="width:${d.counts[i]/m*60}%"></div><span>${d.counts[i]}</span></div>`).join('')}},800);
async function send(){const f=$('file').files[0];if(!f){$('msg').textContent='Choose a photo first.';return}
$('msg').textContent='Analysing…';const fd=new FormData();fd.append('image',f);
const r=await fetch('/api/analyze',{method:'POST',body:fd});const d=await r.json();
if(d.error){$('msg').textContent=d.error;return}
$('out').src=d.image;$('out').hidden=false;
$('msg').textContent=d.faces.length?d.faces.length+' face(s) found.':'No face found. Try a clearer, front-facing photo.';
$('res').innerHTML=d.faces.map(row).join('')}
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
        faces, err = list(state["faces"]), state["error"]
    for f in faces:
        seen[f["id"]] = f["age"]
    return jsonify(faces=faces, error=err)

@app.route("/insights")
def insights():
    c = Counter(seen.values())
    return jsonify(labels=engine.labels, counts=[c.get(l, 0) for l in engine.labels], people=len(seen))

@app.route("/reset", methods=["POST"])
def reset():
    seen.clear()
    return jsonify(ok=True)

@app.route("/api/analyze", methods=["POST"])
def analyze():
    up = request.files.get("image")
    img = cv2.imdecode(np.frombuffer(up.read(), np.uint8), cv2.IMREAD_COLOR) if up else None
    if img is None:
        return jsonify(error="Please upload a JPG or PNG photo."), 400
    s = 1280 / max(img.shape[:2])
    if s < 1:
        img = cv2.resize(img, None, fx=s, fy=s)
    boxes, faces = engine.detect(img), []
    if boxes:
        probs = engine.classify([img[y1:y2, x1:x2] for x1, y1, x2, y2 in boxes])
        for i, ((x1, y1, x2, y2), p) in enumerate(zip(boxes, probs), 1):
            top = p.topk(2)
            age = engine.labels[int(top.indices[0])]
            conf = round(float(top.values[0]) * 100)
            faces.append({"id": i, "age": age, "confidence": conf, "alt": engine.labels[int(top.indices[1])]})
            cv2.rectangle(img, (x1, y1), (x2, y2), (200, 170, 40), 3)
            cv2.putText(img, f"#{i} {age}", (x1 + 4, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 170, 40), 2)
    data = base64.b64encode(cv2.imencode(".jpg", img)[1].tobytes()).decode()
    return jsonify(image="data:image/jpeg;base64," + data, faces=faces)

if __name__ == "__main__":
    threading.Thread(target=camera_loop, args=(engine,), daemon=True).start()
    app.run(host="127.0.0.1", port=5000, threaded=True)