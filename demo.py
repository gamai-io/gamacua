#!/usr/bin/env python3
"""gamacua demo: 10 koraka sa receipt lancem na stvarnom desktopu (contabo).

Svaki ciklus: podigni xmessage prozor -> observe -> klikni "Confirm" -> verify da je prozor nestao.
Sve akcije idu kroz HC daemon; svaki korak dobija hash-lančani receipt.
"""
import importlib.util
import json
import os
import pathlib
import time

os.environ["GAMACUA_ALLOW_ACTIONS"] = "1"
BASE = pathlib.Path(__file__).resolve().parent
os.environ.setdefault("GAMACUA_RECEIPTS", str(BASE / "demo" / "receipts.jsonl"))
(BASE / "demo").mkdir(parents=True, exist_ok=True)
pathlib.Path(os.environ["GAMACUA_RECEIPTS"]).unlink(missing_ok=True)

spec = importlib.util.spec_from_file_location("g", str(BASE / "gamacua_mcp.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

NODE = "contabo"
steps = []


def step(name, res):
    steps.append({"step": name, "ok": bool(res.get("ok")), "changed": res.get("changed"),
                  "hash": (res.get("receipt") or {}).get("hash", "")[:12]})
    print(f"  {len(steps):2d}. {name:26s} ok={res.get('ok')} changed={res.get('changed')}")
    return res


# 1-2: baseline observe
step("observe (before)", g.observe(NODE))
step("verify idle", g.verify(NODE))

for i in (1, 2, 3):
    msg = f"gamacua demo step {i}: press Confirm"
    # 3: podigni prozor kroz HC (run) - bez shell=True u daemonu
    r = g.hc(NODE, f'run xmessage -center -buttons "Confirm:0,Cancel:1" "{msg}"')
    time.sleep(1.2)
    # 4: observe -> vidi prozor
    g.hc(NODE, "window_focus_title xmessage")
    time.sleep(0.6)
    obs = g.observe(NODE)
    titles = [w.get("title", "") for w in (obs.get("windows") or [])]
    step(f"observe window pass {i}", {"ok": any("xmessage" in t.lower() for t in titles),
                                      "changed": True if any("xmessage" in t.lower() for t in titles) else False})
    # 5: klik na Confirm (verifikovano: sha prije/poslije)
    step(f"click Confirm pass {i}", g.click_text(NODE, "Confirm"))
    # 6: verify da je prozor nestao
    time.sleep(0.8)
    obs2 = g.observe(NODE)
    gone = not any("xmessage" in (w.get("title", "").lower()) for w in (obs2.get("windows") or []))
    step(f"verify closed pass {i}", {"ok": gone, "changed": gone})

summary = {
    "node": NODE,
    "steps": len(steps),
    "ok_steps": sum(1 for s in steps if s["ok"]),
    "changed_steps": sum(1 for s in steps if s["changed"]),
    "receipts": len(open(os.environ["GAMACUA_RECEIPTS"]).read().strip().splitlines()),
    "receipts_file": os.environ["GAMACUA_RECEIPTS"],
}
(BASE / "demo" / "summary.json").write_text(json.dumps({"summary": summary, "steps": steps}, indent=1))
print("\nSUMMARY:", json.dumps(summary, ensure_ascii=False))
