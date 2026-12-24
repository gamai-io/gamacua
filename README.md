# gamacua — verified desktop actions, with a receipt for every click

> **Moved:** development continues in the unified repo **[gamai-io/gama-cua](https://github.com/gamai-io/gama-cua)** — HC/2 daemon (`hc2`) + this MCP server (now v1.0.0 with 12 tools, `cua_evidence`, NOCA-inspired controls) + ScreenSpot-Pro grounding evidence + one protocol (`PROTOCOL.md`).
> This repository stays online for `pip install gamacua` 0.1.8 and the MCP registry entry `io.github.gamai-io/gamacua`.

[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![M8ven Verified](https://m8ven.ai/badge/mcp/gamai-io/gamacua?variant=verified)](https://m8ven.ai/mcp/gamai-io/gamacua)

[![gamacua MCP server](https://glama.ai/mcp/servers/gamai-io/gamacua/badges/score.svg)](https://glama.ai/mcp/servers/gamai-io/gamacua)

<!-- mcp-name: io.github.gamai-io/gamacua -->

An MCP server that drives a real desktop through our HC daemon and **proves** what happened: every action returns
a hash-chained receipt with the screen state before and after, so "done" is a claim you can check offline.

```
cua_observe(node)                     → screenshot sha, size, OCR text, window titles
cua_click_text(node, text)            → click + receipt (changed: true/false)
cua_click_id(node, element_id, sha)   → click a set-of-marks id, refuses if the screenshot is stale
cua_type(node, text)                  → type + receipt
cua_verify(node, expect_text)         → wait for the expected state
cua_receipts_tail(n)                  → last n receipts (hash chain)
cua_receipts_verify()                 → offline chain check, no daemon needed
```

## Contract

`mcp_contract.json` is the machine-readable promise: server name, version, transport (`stdio`), and every tool with
its JSON Schema input plus a `tools_sha256` over the canonical tool list. The file is generated from the same code
that serves the tools, so it cannot drift:

```bash
gamacua --contract          # print the contract
gamacua --write-contract    # regenerate mcp_contract.json
gamacua --selftest          # {"ok": true, "tools": 9, "contract": "gamacua/0.1.8#…"}
gamacua --version           # gamacua 0.1.8
```

`--selftest` speaks JSON-RPC to a fresh stdio server (`initialize`, `tools/list`), validates every input schema and
compares it with the contract. It needs **no token, no HC daemon and no network**; a failing check exits `1`.

### Three calls

**1. A receipt with before/after state** — the action only counts if the screen sha changed:

```json
{"tool": "cua_click_label", "arguments": {"node": "kuca", "text": "Datoteka"}}
→ {"ok": true, "changed": true, "matched": "Datoteka",
   "receipt": {"tool": "tap", "before_sha": "c4f19beb…", "after_sha": "9b02c1d7…",
               "changed": true, "verdict": "ok", "prev_hash": "…", "hash": "96fdd339…"}}
```

**2. The hash chain** — each receipt commits to the previous one, so history cannot be rewritten silently:

```json
{"tool": "cua_receipts_tail", "arguments": {"n": 2}}
→ [{"tool": "tap", "prev_hash": "…", "hash": "96fdd339…"},
   {"tool": "key", "prev_hash": "96fdd339…", "hash": "09a67782…"}]
```

**3. Verification** — recompute the whole chain offline (works without the HC daemon):

```json
{"tool": "cua_receipts_verify", "arguments": {}}
→ {"ok": true, "count": 6, "broken_at": null, "head": "ff42f62c…", "file": "/root/.gamacua/receipts.jsonl"}
```

If anyone edits a receipt, the next line's `prev_hash` no longer matches and `broken_at` points at it.

## Why this exists

Cloud computer-use agents cannot show that an action happened. Anthropic's own docs warn the model *"acts as if
its actions succeeded"*; in a published measurement an unwrapped agent reported "done" on **44/44** runs and passed
**0/44**. This server makes the opposite trade: an action only counts as done when the screen or the system of
record changed, and the proof is written to an append-only receipt chain.

## Install

```bash
pip install -e .
export GAMA_HC_TOKEN="$(cat ~/.gama_hc_token)"            # or set it in the MCP config
export GAMACUA_ALLOW_ACTIONS=1                            # read-only unless set
```

MCP client config (Claude Desktop / Cursor / any MCP host). `pip install -e .`
installs a `gamacua` console script, so no absolute path is needed:

```json
{
  "mcpServers": {
    "gamacua": {
      "command": "gamacua",
      "env": { "GAMACUA_ALLOW_ACTIONS": "1" }
    }
  }
}
```

Without installing, point `python3` at the module inside the checkout:
`"command": "python3", "args": ["-m", "gamacua_mcp"]` run from the repo root.


## Demo (real Windows desktop, 2 Dec 2026)

`python3 demo_public.py --node kuca` — 10 steps, only Notepad and our own test text (no user files, no
accounts, no internal systems):

```
 1. observe (baseline)            ok   scale=[1.25,1.25]
 2. open notepad                  ok
 3. window present                ok   19 windows
 4. click label 'Datoteka'        ok   changed=true   ← OCR + DPI scaling + receipt
 5. key esc                       ok   changed=true
 6. type text                     ok   changed=true
 7. verify text via OCR           ok   found
 8. key enter                     ok   changed=true
 9. close notepad (alt+f4)        ok   changed=true
10. discard changes              ok   changed=true
```

6 receipts, hash chain verified (`prev_hash` of each row equals `hash` of the previous one):

```
tap    changed=True 96fdd339→09a67782
key    changed=True 143b6710→f064dab8
type   changed=True 30cc2499→8fe43e93
key    changed=True 54ed9438→1edc2f13
key    changed=True 028af98d→93e0e85a
tap    changed=True 63debd6c→ff42f62c
```

Artifacts: `demo/summary_public.json` and `demo/receipts_public.jsonl`.

## Receipts

`~/.gamacua/receipts.jsonl`, one JSON object per action:

```json
{"ts":"2026-12-02T21:04:00Z","node":"contabo","tool":"click_text","args_sha":"…",
 "before_sha":"c4f19beb…","after_sha":"…","changed":true,"proof":{"daemon":true},
 "verdict":"ok","prev_hash":"…","hash":"…"}
```

`hash = sha256(ts, node, tool, args_sha, before_sha, after_sha, changed, proof, verdict, prev_hash)` — tamper with
any earlier line and the chain breaks. `gama-mandate` is used when present to sign the whole chain with Ed25519.

## Safety

- token is read from `GAMA_HC_TOKEN` or `~/.gama_hc_token`, never from code;
- **read-only by default**: actions require `GAMACUA_ALLOW_ACTIONS=1`;
- `cua_click_id` refuses to act when the current screen sha differs from the one the model looked at;
- no shell, no file writes outside the receipts file.

## Status

v0.1.8 — observe / click / click_text / click_id / click_label / type / tap / verify / receipts / offline chain
verification; protocol-only `--selftest` and `mcp_contract.json` (generated from the same code that serves the tools);
action path covered by a test that runs without a daemon (receipt written, chain verified, tamper detected).
Next: local set-of-marks fallback (no remote GPU), DPI/multi-monitor, replay compilation, audit report.

MIT.

## Links

- Site — https://gamai.io
- GitHub — https://github.com/gamai-io
- Models and datasets — https://huggingface.co/BH-Language-AI
- Writing — https://dev.to/renatoschustdot
- X — https://x.com/gamai_io
- LinkedIn — https://www.linkedin.com/company/gamai-io/
- The receipt format and the benchmark for the same failure mode: https://github.com/gamai-io/crossnode-bench

## Examples

**1. Click by text and get a receipt**

```python
import gamacua_mcp as m
m.ALLOW = True                      # or GAMACUA_ALLOW_ACTIONS=1 in the environment
print(m.click_text("dispecer", "Save"))
# {"ok": true, "changed": true,
#  "receipt": {"tool": "click_text", "before_sha": "...", "after_sha": "...",
#              "changed": true, "prev_hash": "...", "hash": "..."}}
```

`changed` is the honest part: it is `false` when the screen hash did not move, which is
exactly the case a log-only system reports as success.

**2. Read the chain**

```python
import gamacua_mcp as m
print([r["hash"][:12] for r in m.receipts_tail(5)])
```

Each record carries `prev_hash`, so the tail is a hash chain; a missing link is visible.

**3. Use it from an MCP client**

```json
{"mcpServers": {"gamacua": {"command": "gamacua"}}}
```

The client calls `cua_observe`, `cua_click_text`, `cua_type`; observation works without any
token, and actions stay off until `GAMACUA_ALLOW_ACTIONS=1`.
