#!/usr/bin/env python3
"""Windows demo/test za gamacua: 10 koraka sa receipt lancem.

Radi samo na čvoru sa VIDLJIVIM, otključanim desktopom (dispecer ili kuća kad je ekran otvoren).
Koristi: shot_meta, windows, uiatree, open, focus, type, uiact, wait_for_window.

Pokretanje:  python3 demo_win.py --node dispecer
"""
import argparse
import importlib.util
import json
import os
import pathlib
import time

BASE = pathlib.Path(__file__).resolve().parent
os.environ.setdefault("GAMACUA_RECEIPTS", str(BASE / "demo" / "receipts_win.jsonl"))
(BASE / "demo").mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("g", str(BASE / "gamacua_mcp.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

ap = argparse.ArgumentParser()
ap.add_argument("--node", default="dispecer")
a = ap.parse_args()
N = a.node

pathlib.Path(os.environ["GAMACUA_RECEIPTS"]).unlink(missing_ok=True)
steps = []


def rec(name, ok, before=None, after=None, extra=None):
    r = g.receipt(N, name, extra or {}, before, after, (before != after), {"detail": extra or {}},
                  "ok" if ok else "fail")
    steps.append({"step": name, "ok": bool(ok), "changed": before != after if before else None,
                  "hash": r["hash"][:12]})
    print(f"  {len(steps):2d}. {name:28s} ok={ok} changed={before != after if before else '-'}")
    return r


def shot():
    d = g.hc(N, "shot_meta")
    return (d.get("sha256") or "")[:16] if d.get("ok") else ""


def windows():
    d = g.hc(N, "windows")
    return [w.get("title", "") for w in (d.get("windows") or [])] if d.get("ok") else []


def uia_value(needle):
    d = g.hc(N, "uiatree", timeout=60)
    for x in (d.get("nodes") or []):
        blob = json.dumps(x, ensure_ascii=False)
        if needle.lower() in blob.lower():
            return x
    return None


# 1-2: baseline
s0 = shot()
rec("observe (before)", bool(s0), s0, s0, {"sha": s0, "windows": windows()[:4]})
rec("windows listed", bool(windows()), None, None, {"count": len(windows())})

# 3: otvori Notepad
r = g.hc(N, "open notepad")
time.sleep(2.0)
rec("open notepad", bool(r.get("ok")), None, None, {"daemon": r.get("ok")})

# 4: sačekaj prozor
r = g.hc(N, "wait_for_window Notepad", timeout=25)
ok_w = bool(r.get("ok"))
titles = windows()
rec("wait_for_window", ok_w or any("Notepad" in t for t in titles), None, None, {"titles": titles[:3]})

# 5: fokus
r = g.hc(N, "focus Notepad")
time.sleep(0.5)
rec("focus Notepad", bool(r.get("ok")), None, None, {"daemon": r.get("ok")})

# 6: upiši tekst
s_before = shot()
r = g.hc(N, f"type gamacua-{int(time.time())%100000}")
time.sleep(0.8)
s_after = shot()
rec("type text", bool(r.get("ok")), s_before, s_after, {"typed": r.get("typed")})

# 7: provjeri da je ekran promijenjen (dokaz efekta)
rec("verify screen changed", s_before != s_after and bool(s_after), s_before, s_after, {"before": s_before, "after": s_after})

# 8: provjeri UIA stablo za tekst
node = uia_value("gamacua")
rec("verify via UIA", node is not None, None, None, {"node": str(node)[:120] if node else None})

# 9: screenshot poslije
s1 = shot()
rec("shot after", bool(s1), s_after, s1, {"sha": s1})

# 10: summary
summary = {
    "node": N, "steps": len(steps),
    "ok_steps": sum(1 for s in steps if s["ok"]),
    "changed_steps": sum(1 for s in steps if s["changed"]),
    "receipts": len(open(os.environ["GAMACUA_RECEIPTS"]).read().strip().splitlines()),
}
(BASE / "demo" / "summary_win.json").write_text(json.dumps({"summary": summary, "steps": steps}, indent=1))
print("\nSUMMARY:", json.dumps(summary, ensure_ascii=False))
