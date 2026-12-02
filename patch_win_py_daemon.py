import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120.py")
dst = pathlib.Path("/tmp/hc_shots/d7120_v2.py")
s = src.read_text(encoding="utf-8", errors="replace")

HELPER = '''# ===== HC_VERIFY_V1 (2026-12-02): timeout po komandi + changed dokaz =====
_ACT_PREFIX = ("type ", "tap ", "click ", "key ", "key_combo ", "drag ", "scroll ", "uiact ")


def _sha_now():
    try:
        if shot():
            return __import__("hashlib").sha256(open(SHOT, "rb").read()).hexdigest()[:16]
    except Exception:
        pass
    return ""


def handle_verified(cmd, timeout=25):
    is_act = any(cmd.startswith(p) for p in _ACT_PREFIX)
    h0 = _sha_now() if is_act else ""
    box = {}

    def _run():
        try:
            box["r"] = handle(cmd)
        except Exception as e:
            box["r"] = {"ok": False, "err": str(e)[:150]}

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        return {"ok": False, "err": "timeout", "cmd": cmd[:60], "changed": False}
    r = box.get("r") or {"ok": False, "err": "no result"}
    if is_act and h0:
        time.sleep(0.35)
        h1 = _sha_now()
        if h1:
            ch = (h0 != h1)
            try:
                r["changed"] = ch
                if (not ch) and r.get("ok") is True:
                    r["ok"] = False
                    r["why"] = "no_visual_change"
            except Exception:
                pass
    return r


'''

assert "def handle_verified" not in s
s = s.replace("def client(conn, addr):", HELPER + "def client(conn, addr):", 1)
assert "res = handle(_cmd)" in s
s = s.replace("res = handle(_cmd)", "res = handle_verified(_cmd)", 1)

dst.write_text(s, encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v2 OK:", len(s), "B, kompajlira se")
