import json, os, time, uuid
from pathlib import Path
import cv2

DATA = Path(os.environ.get("AGESENSE_DATA_DIR", Path(__file__).resolve().parent / "data"))
THUMBS = DATA / "thumbs"
SOURCES = {"cam": "Camera photo", "photo": "Uploaded photo", "live": "Live capture", "video": "Video"}
MAX_ITEMS = 200

def _file(user):
    return DATA / f"history_{user}.json"

def load(user):
    try:
        return json.loads(_file(user).read_text(encoding="utf-8"))
    except Exception:
        return []

def _save(user, items):
    DATA.mkdir(parents=True, exist_ok=True)
    _file(user).write_text(json.dumps(items, indent=1), encoding="utf-8")

def _drop_thumb(item):
    if item.get("thumb"):
        try:
            (THUMBS / item["thumb"]).unlink()
        except Exception:
            pass

def record_scan(user, source, shown, results):
    if not user or not results:
        return
    sid = uuid.uuid4().hex[:10]
    img = shown if shown is not None else results[0].get("face")
    thumb = ""
    if img is not None:
        h, w = img.shape[:2]
        s = 240 / max(h, w)
        small = cv2.resize(img, None, fx=s, fy=s) if s < 1 else img
        THUMBS.mkdir(parents=True, exist_ok=True)
        thumb = f"{user}_{sid}.jpg"
        cv2.imwrite(str(THUMBS / thumb), small)
    people = [dict(id=r["id"], age=r["age"], conf=r["conf"], gender=r["gender"], gconf=r["gconf"]) for r in results]
    items = load(user)
    items.insert(0, dict(id=sid, ts=time.time(), source=source, people=people, thumb=thumb, pinned=False, archived=False))
    for old in items[MAX_ITEMS:]:
        _drop_thumb(old)
    _save(user, items[:MAX_ITEMS])

def toggle(user, sid, key):
    items = load(user)
    for it in items:
        if it["id"] == sid:
            it[key] = not it[key]
            if key == "archived" and it[key]:
                it["pinned"] = False
    _save(user, items)

def delete(user, sid):
    items = load(user)
    for it in items:
        if it["id"] == sid:
            _drop_thumb(it)
    _save(user, [i for i in items if i["id"] != sid])

def clear_archived(user):
    items = load(user)
    for it in items:
        if it["archived"]:
            _drop_thumb(it)
    _save(user, [i for i in items if not i["archived"]])