"""Game Bar-style overlay (Windows). Back+Start on the controller shows/hides a small always-on-top
window; D-pad moves, A selects, B closes. Everything it shows comes from the same Flask memory routes."""
import ctypes, logging, os, re, shutil, subprocess, threading, time
from ctypes import wintypes

log = logging.getLogger("overlay")
TITLE = "Game Overlay"
state = {"visible": False, "game": None, "profile": None, "detected": False, "events": []}
BTN = {0x1: "up", 0x2: "down", 0x4: "left", 0x8: "right", 0x1000: "A", 0x2000: "B"}


class _Pad(ctypes.Structure):
    _fields_ = [("buttons", wintypes.WORD), ("lt", ctypes.c_ubyte), ("rt", ctypes.c_ubyte),
                ("lx", ctypes.c_short), ("ly", ctypes.c_short), ("rx", ctypes.c_short), ("ry", ctypes.c_short)]


class _State(ctypes.Structure):
    _fields_ = [("packet", wintypes.DWORD), ("pad", _Pad)]


def _buttons(xi):
    for i in range(4):  # first connected controller
        s = _State()
        if xi.XInputGetState(i, ctypes.byref(s)) == 0:
            return s.pad.buttons
    return None


def _browser():
    for p in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
              r"%LocalAppData%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
              r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"):
        p = os.path.expandvars(p)
        if os.path.exists(p):
            return p


def _detect(names):
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=0x08000000).stdout
    run = {re.sub(r"[^a-z0-9]", "", ln.split('","')[0].strip('"').lower().removesuffix(".exe")) for ln in out.splitlines() if ln}
    for n in names:
        k = re.sub(r"[^a-z0-9]", "", n.lower())
        if k and any(k in r for r in run):
            return n


def _run(profile, names_for):
    u = ctypes.windll.user32
    u.FindWindowW.restype = wintypes.HWND
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    xi = next((ctypes.WinDLL(d) for d in ("xinput1_4", "xinput1_3", "xinput9_1_0") if not _try(d)), None)
    exe = _browser()
    if not (xi and exe):
        log.warning("Overlay off: needs Windows, an XInput controller and Chrome or Edge")
        return
    w = u.GetSystemMetrics(0)
    subprocess.Popen([exe, "--app=http://127.0.0.1:5000/overlay", "--window-size=480,700", f"--window-position={w - 510},40",
                      f"--user-data-dir={os.path.join(os.environ.get('TEMP', '.'), 'gamehub-overlay')}", "--no-first-run"])
    hwnd = None
    for _ in range(100):
        hwnd = u.FindWindowW(None, TITLE)
        if hwnd:
            break
        time.sleep(0.2)
    if not hwnd:
        log.warning("Overlay window not found")
        return
    show = lambda on: (u.ShowWindow(hwnd, 4), u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)) if on else u.ShowWindow(hwnd, 0)
    show(False)
    log.info("Overlay ready: press Back + Start on your controller")
    prev = 0
    while True:
        time.sleep(0.03)
        b = _buttons(xi)
        if b is None:
            continue
        new, prev = b & ~prev, b
        if b & 0x30 == 0x30 and new & 0x30:  # Back + Start
            if state["visible"]:
                state["visible"] = False; show(False)
            else:
                names = names_for(profile)
                g = _detect(names)
                state.update(detected=bool(g), game=g or state["game"] or (names[0] if names else None), visible=True, events=[])
                show(True)
        elif state["visible"]:
            for bit, name in BTN.items():
                if new & bit:
                    if name == "B":
                        state["visible"] = False; show(False)
                    else:
                        state["events"].append(name)


def _try(dll):
    try:
        ctypes.WinDLL(dll); return False
    except OSError:
        return True


def start(profile, names_for):
    if os.name != "nt" or os.getenv("OVERLAY", "1") == "0":
        return
    state["profile"] = profile
    threading.Thread(target=_run, args=(profile, names_for), daemon=True).start()
