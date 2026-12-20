import json, logging, os, random
from pathlib import Path
from urllib.parse import quote
import httpx
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

load_dotenv()
from src.memory import memory  # noqa: E402
from src.server import overlay  # noqa: E402

log = logging.getLogger("gamehub")
ROOT = Path(__file__).resolve().parents[2]
STATIC, LIB = ROOT / "src" / "app", ROOT / "data" / "library.json"
app = Flask(__name__, static_folder=str(STATIC), static_url_path="")

PROFILES = [p.strip() for p in os.getenv("PROFILES", "ethasham,friend").split(",") if p.strip()]
SGDB_KEY = os.getenv("STEAMGRIDDB_API_KEY", "")
DEFAULTS = [{"name": "Sekiro"}, {"name": "Subnautica"}]
G = "Only about {g}: "
PROMPTS = {
    "summary": G + "in at most 4 short bullet points, what have I done so far and what do I still need to do next? If nothing is known, say so in one line.",
    "coach": G + "using my history, give at most 3 short bullets labelled Collect, Go to, Fight (what to gather, where to head next, what to fight and how). Skip a label if memory has nothing for it.",
    "did": G + "in short bullets, what did I do and what did I say in my own notes? Use my words where you can.",
}


def load():
    return json.loads(LIB.read_text()) if LIB.exists() else {}


def games_of(profile):
    return load().get(profile) or [dict(g) for g in DEFAULTS]


def put_games(profile, games):
    lib = load(); lib[profile] = games
    LIB.parent.mkdir(exist_ok=True); LIB.write_text(json.dumps(lib))


def sgdb(path):
    r = httpx.get("https://www.steamgriddb.com/api/v2" + path, headers={"Authorization": f"Bearer {SGDB_KEY}"}, timeout=10)
    r.raise_for_status()
    return r.json().get("data") or []


def wallpapers(sid):
    items = sgdb(f"/heroes/game/{sid}") or sgdb(f"/grids/game/{sid}")
    return [i["url"] for i in items if i.get("url")]


def fetch_art(e):
    """Fill sgdb_id, grid (600x900 poster) and hero (wide banner) for a game when missing."""
    if not SGDB_KEY:
        return e
    try:
        if not e.get("sgdb_id"):
            hits = sgdb(f"/search/autocomplete/{quote(e['name'])}")
            if hits:
                e["sgdb_id"] = hits[0]["id"]
        sid = e.get("sgdb_id")
        if sid:
            if not e.get("grid"):
                gs = sgdb(f"/grids/game/{sid}?dimensions=600x900") or sgdb(f"/grids/game/{sid}")
                e["grid"] = gs[0]["url"] if gs else ""
            if not e.get("hero"):
                e["hero"] = e.get("bg") or (wallpapers(sid) or [""])[0]
    except Exception as ex:
        log.warning("Art fetch failed for %s: %s", e.get("name"), ex)
    e["art_tried"] = True
    return e


def guarded(fn):
    def wrapper():
        d = request.get_json(silent=True) or {}
        profile, game = d.get("profile") or request.args.get("profile"), d.get("game") or request.args.get("game")
        if profile not in PROFILES or (game and game not in [g["name"] for g in games_of(profile)]):
            return jsonify(error="Unknown profile or game"), 400
        try:
            return jsonify(fn(profile, game, d))
        except Exception as e:
            log.error("Error (request id %s): %s", getattr(e, "request_id", "n/a"), e)
            return jsonify(error=f"Problem: {e}"), 502
    wrapper.__name__ = fn.__name__
    return wrapper


@app.get("/")
def index():
    return send_from_directory(STATIC, "index.html")


@app.get("/api/profiles")
def profiles():
    return jsonify(profiles=PROFILES)


@app.get("/api/library")
@guarded
def library(profile, game, d):
    games, changed = games_of(profile), False
    for e in games:
        if SGDB_KEY and not e.get("art_tried"):
            fetch_art(e); changed = True
    if changed:
        put_games(profile, games)
    return {"games": games}


@app.get("/api/search")
@guarded
def search(profile, game, d):
    q = (request.args.get("q") or "").strip()
    if not SGDB_KEY or len(q) < 2:
        return {"results": [], "nokey": not SGDB_KEY}
    return {"results": [{"id": i["id"], "name": i["name"]} for i in sgdb(f"/search/autocomplete/{quote(q)}")[:6]]}


@app.post("/api/library/add")
@guarded
def add(profile, game, d):
    name = (d.get("name") or "").strip()[:60]
    if not name:
        raise ValueError("Type a game name")
    games = games_of(profile)
    if name.lower() in [g["name"].lower() for g in games]:
        return {"games": games}
    entry = fetch_art({"name": name, **({"sgdb_id": d["sgdb_id"]} if d.get("sgdb_id") else {})})
    put_games(profile, games + [entry])
    return {"games": games_of(profile)}


@app.post("/api/wallpaper")
@guarded
def wallpaper(profile, game, d):
    games = games_of(profile)
    g = next(x for x in games if x["name"] == game)
    if not g.get("sgdb_id"):
        raise ValueError("Add this game through search to get wallpapers")
    g["hero"] = random.choice(wallpapers(g["sgdb_id"]))
    put_games(profile, games)
    return {"hero": g["hero"]}


@app.post("/api/library/remove")
@guarded
def remove(profile, game, d):
    put_games(profile, [g for g in games_of(profile) if g["name"] != game])
    return {"ok": True}


@app.get("/overlay")
def overlay_page():
    return send_from_directory(STATIC, "overlay.html")


@app.get("/api/overlay/poll")
def overlay_poll():
    s = dict(overlay.state); s["events"] = list(overlay.state["events"]); overlay.state["events"].clear()
    return jsonify(s)


@app.get("/api/recall")
@guarded
def recall(profile, game, d):
    return {"briefing": memory.recall(profile, game) or "Nothing saved yet."}


@app.post("/api/save")
@guarded
def save(profile, game, d):
    text = (d.get("text") or "").strip()
    if not text:
        raise ValueError("Write something first")
    memory.remember(profile, game, d.get("kind", "note"), text)
    return {"ok": True}


@app.post("/api/ask")
@guarded
def ask(profile, game, d):
    return {"answer": memory.answer(profile, PROMPTS[d.get("mode", "summary")].format(g=game))}


@app.post("/api/forget")
@guarded
def forget(profile, game, d):
    memory.forget(profile)
    return {"ok": True}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    overlay.start(os.getenv("OVERLAY_PROFILE", PROFILES[0]), lambda p: [g["name"] for g in games_of(p)])
    app.run(host="127.0.0.1", port=5000)
