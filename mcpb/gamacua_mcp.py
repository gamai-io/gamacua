#!/usr/bin/env python3
"""gamacua MCP — verified Windows/desktop actions over the HC fleet, with receipts.

Alat izlaže: observe, click_text, click_id, type_into, verify, receipt, run (sekvenca sa verifikacijom).
Svaka akcija koja mijenja stanje piše potpisan zapis (hash lanac) u ~/.gamacua/receipts.jsonl.

Sigurnost:
  · token se čita iz GAMA_HC_TOKEN ili /root/.gama_hc_token (nikad iz koda)
  · podrazumijevano READ-ONLY: akcije su dozvoljene samo uz GAMACUA_ALLOW_ACTIONS=1
  · svaki zapis sadrži: ts, node, tool, args_sha, before_sha, after_sha, changed, proof, prev_hash, hash
"""
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.request

FLEET = os.environ.get("GAMACUA_FLEET", "http://127.0.0.1:7200/fleet")
RECEIPTS = pathlib.Path(os.environ.get("GAMACUA_RECEIPTS", str(pathlib.Path.home() / ".gamacua" / "receipts.jsonl")))
ALLOW = os.environ.get("GAMACUA_ALLOW_ACTIONS") == "1"


def _tok():
    t = os.environ.get("GAMA_HC_TOKEN")
    if t:
        return t.strip()
    for p in ("/root/.gama_hc_token", str(pathlib.Path.home() / ".gama_hc_token")):
        try:
            return pathlib.Path(p).read_text().strip()
        except Exception:
            pass
    return ""


TOK = _tok()


def hc(node, cmd, timeout=180):
    body = json.dumps({"cmd": cmd, "tok": TOK, "to": node}).encode()
    req = urllib.request.Request(FLEET, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace"))
    except Exception as e:
        return {"ok": False, "err": str(e)[:160]}
    if isinstance(r, dict) and "results" in r and isinstance(r["results"], dict):
        r = r["results"].get(node, r)
    return r


def sha(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode("utf-8", "replace"))
        h.update(b"\x00")
    return h.hexdigest()[:32]


def receipt(node, tool, args, before, after, changed, proof, verdict="ok"):
    RECEIPTS.parent.mkdir(parents=True, exist_ok=True)
    prev = ""
    if RECEIPTS.exists():
        try:
            last = RECEIPTS.read_text(encoding="utf-8").strip().splitlines()[-1]
            prev = json.loads(last).get("hash", "")
        except Exception:
            prev = ""
    rec = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "node": node, "tool": tool, "args_sha": sha(tool, json.dumps(args, sort_keys=True)),
        "before_sha": before, "after_sha": after, "changed": bool(changed),
        "proof": proof, "verdict": verdict, "prev_hash": prev,
    }
    rec["hash"] = sha(rec["ts"], rec["node"], rec["tool"], rec["args_sha"], rec["before_sha"],
                      rec["after_sha"], rec["changed"], rec["proof"], rec["verdict"], prev)
    with RECEIPTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def observe(node):
    """Vrati stanje ekrana: sha slike, dimenzije, OCR tekst (kratko) i naslove prozora."""
    meta = hc(node, "shot_meta")
    if not (isinstance(meta, dict) and meta.get("ok")):
        # OBSERVE_FP_V1: čvor bez shot_meta (npr. podrum) → fingerprint iz OCR teksta
        o = hc(node, "ocr_win")
        boxes = (o.get("boxes") or []) if isinstance(o, dict) else []
        txt = " ".join((b.get("text") or "") for b in boxes)
        import hashlib as _hl
        meta = {"ok": True, "via": "ocr_fingerprint",
                "sha256": _hl.sha256((txt + "|" + str(len(boxes))).encode()).hexdigest(),
                "size": None, "ocr_text": txt[:400]}
    t = hc(node, "ocr_fast")
    w = hc(node, "windows_json")
    text = ""
    if isinstance(t, dict):
        text = (t.get("text") or t.get("ocr") or t.get("out") or "")[:800]
    sz = hc(node, "size")
    scale = sz.get("scale") if isinstance(sz, dict) else None
    return {
        "ok": True, "node": node, "scale": scale,
        "physical": (sz.get("physical") if isinstance(sz, dict) else None),
        "shot_sha": meta.get("sha") or meta.get("md5") or sha(meta.get("size"), meta.get("ts")),
        "size": meta.get("size"), "ms": meta.get("ms"),
        "ocr": text,
        "windows": (w.get("windows") or w.get("out") or [])[:6] if isinstance(w, dict) else [],
    }


def _require_actions():
    if not ALLOW:
        return {"ok": False, "err": "actions disabled: set GAMACUA_ALLOW_ACTIONS=1"}
    return None


def click_text(node, text):
    blocked = _require_actions()
    if blocked:
        return blocked
    before = observe(node)
    r = hc(node, f"click_text {json.dumps(text)}")
    time.sleep(0.8)
    after = observe(node)
    changed = before.get("shot_sha") != after.get("shot_sha")
    rec = receipt(node, "click_text", {"text": text}, before.get("shot_sha"), after.get("shot_sha"), changed,
                  {"daemon": r.get("ok"), "detail": str(r)[:200]}, "ok" if r.get("ok") else "fail")
    return {"ok": bool(r.get("ok")), "changed": changed, "receipt": rec, "daemon": r}


def click_id(node, element_id, shot_sha):
    blocked = _require_actions()
    if blocked:
        return blocked
    r = hc(node, f"click_id {element_id} {shot_sha}")
    time.sleep(0.8)
    after = observe(node)
    changed = after.get("shot_sha") != shot_sha
    rec = receipt(node, "click_id", {"id": element_id}, shot_sha, after.get("shot_sha"), changed,
                  {"daemon": r.get("ok")}, "ok" if r.get("ok") else "fail")
    return {"ok": bool(r.get("ok")), "changed": changed, "receipt": rec, "daemon": r}


def type_into(node, text):
    blocked = _require_actions()
    if blocked:
        return blocked
    before = observe(node)
    r = hc(node, f"type_into {json.dumps(text)}")
    time.sleep(0.5)
    after = observe(node)
    changed = before.get("shot_sha") != after.get("shot_sha")
    rec = receipt(node, "type_into", {"len": len(text)}, before.get("shot_sha"), after.get("shot_sha"), changed,
                  {"daemon": r.get("ok")}, "ok" if r.get("ok") else "fail")
    return {"ok": bool(r.get("ok")), "changed": changed, "receipt": rec, "daemon": r}


def scale_of(node):
    sz = hc(node, "size")
    try:
        sc = sz.get("scale") or [1.0, 1.0]
        return float(sc[0]), float(sc[1])
    except Exception:
        return 1.0, 1.0


def tap(node, x, y):
    """Klik na koordinate IZ SNIMKA (skalira u fizičke piksele)."""
    blocked = _require_actions()
    if blocked:
        return blocked
    sx, sy = scale_of(node)
    before = observe(node)
    r = hc(node, f"tap {int(round(x * sx))} {int(round(y * sy))}")
    after = observe(node)
    changed = before.get("shot_sha") != after.get("shot_sha")
    rec = receipt(node, "tap", {"x": x, "y": y, "scale": [sx, sy]},
                  before.get("shot_sha"), after.get("shot_sha"), changed,
                  {"daemon": r.get("ok"), "daemon_changed": r.get("changed")},
                  "ok" if (r.get("ok") and changed) else "fail")
    return {"ok": bool(r.get("ok")) and changed, "changed": changed, "receipt": rec,
            "scaled": [int(round(x * sx)), int(round(y * sy))], "daemon": r}


def click_text_ocr(node, text):
    """Nađi tekst preko OCR-a na snimku, klikni centar (uz DPI skaliranje), vrati receipt."""
    blocked = _require_actions()
    if blocked:
        return blocked
    d = hc(node, "ocr_win")
    boxes = (d.get("boxes") or []) if isinstance(d, dict) else []
    needle = text.strip().lower()
    hit = None
    for b in boxes:
        t = (b.get("text") or "").lower()
        if needle and needle in t:
            hit = b
            break
    if not hit:
        return {"ok": False, "err": "tekst nije nadjen (ocr_win)", "target": text,
                "boxes": len(boxes), "sample": [b.get("text") for b in boxes[:6]]}
    x = float(hit.get("x", 0)) + float(hit.get("w", 0)) / 2.0
    y = float(hit.get("y", 0)) + float(hit.get("h", 0)) / 2.0
    r = tap(node, x, y)
    r["matched"] = hit.get("text")
    return r


def verify(node, expect_text=None, wait_s=5):
    r = hc(node, f"wait_text {json.dumps(expect_text)}" if expect_text else "wait_idle")
    return {"ok": bool(r.get("ok")), "detail": str(r)[:300]}


def selftest(node="contabo"):
    out = {"token": bool(TOK), "actions_allowed": ALLOW, "node": node}
    out["observe"] = observe(node)
    out["receipts_file"] = str(RECEIPTS)
    return out


def main():
    if "--selftest" in sys.argv:
        node = sys.argv[sys.argv.index("--selftest") + 1] if len(sys.argv) > sys.argv.index("--selftest") + 1 else "contabo"
        print(json.dumps(selftest(node), ensure_ascii=False, indent=1)[:2000])
        return
    # MCP stdio server
    try:
        from mcp.server.fastmcp import FastMCP
    except Exception as e:
        print(json.dumps({"ok": False, "err": f"mcp not available: {e}"}))
        return
    mcp = FastMCP("gamacua")

    @mcp.tool()
    def cua_observe(node: str = "contabo") -> dict:
        """Read screen state: screenshot sha, size, OCR text, window titles."""
        return observe(node)

    @mcp.tool()
    def cua_click_text(node: str, text: str) -> dict:
        """Click a visible label and return a signed receipt proving whether the screen changed."""
        return click_text(node, text)

    @mcp.tool()
    def cua_click_id(node: str, element_id: int, shot_sha: str) -> dict:
        """Click a set-of-marks element id from a specific screenshot sha (refuses if stale)."""
        return click_id(node, element_id, shot_sha)

    @mcp.tool()
    def cua_type(node: str, text: str) -> dict:
        """Type into the focused field and receipt it."""
        return type_into(node, text)

    @mcp.tool()
    def cua_click_label(node: str, text: str) -> dict:
        """Find a visible label via Windows OCR, click its centre (DPI-scaled), receipt it."""
        return click_text_ocr(node, text)

    @mcp.tool()
    def cua_tap(node: str, x: int, y: int) -> dict:
        """Click at screenshot coordinates; DPI scaling is applied automatically."""
        return tap(node, x, y)

    @mcp.tool()
    def cua_verify(node: str, expect_text: str = "", wait_s: int = 5) -> dict:
        """Wait for text/idle and report whether the expected state appeared."""
        return verify(node, expect_text or None, wait_s)

    @mcp.tool()
    def cua_receipts_tail(n: int = 5) -> list:
        """Last receipts (hash-chained) for audit."""
        if not RECEIPTS.exists():
            return []
        return [json.loads(l) for l in RECEIPTS.read_text(encoding="utf-8").strip().splitlines()[-n:]]

    mcp.run()


if __name__ == "__main__":
    main()
