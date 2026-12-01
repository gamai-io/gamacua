# gamacua — verified desktop actions, with a receipt for every click

An MCP server that drives a real desktop through our HC daemon and **proves** what happened: every action returns
a hash-chained receipt with the screen state before and after, so "done" is a claim you can check offline.

```
cua_observe(node)                     → screenshot sha, size, OCR text, window titles
cua_click_text(node, text)            → click + receipt (changed: true/false)
cua_click_id(node, element_id, sha)   → click a set-of-marks id, refuses if the screenshot is stale
cua_type(node, text)                  → type + receipt
cua_verify(node, expect_text)         → wait for the expected state
cua_receipts_tail(n)                  → last n receipts (hash chain)
```

## Why this exists

Cloud computer-use agents cannot show that an action happened. Anthropic's own docs warn the model *"acts as if
its actions succeeded"*; in a published measurement an unwrapped agent reported "done" on **44/44** runs and passed
**0/44**. This server makes the opposite trade: an action only counts as done when the screen or the system of
record changed, and the proof is written to an append-only receipt chain.

## Install

```bash
pip install -e .
export GAMA_HC_TOKEN="$(cat /root/.gama_hc_token)"      # or ~/.gama_hc_token
export GAMACUA_ALLOW_ACTIONS=1                            # read-only unless set
```

MCP client config (Claude Desktop / Cursor / any MCP host):

```json
{
  "mcpServers": {
    "gamacua": {
      "command": "python3",
      "args": ["/root/gamacua/gamacua_mcp.py"],
      "env": { "GAMACUA_ALLOW_ACTIONS": "1" }
    }
  }
}
```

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

v0.1 — observe / click / type / verify / receipts working against the fleet (`--selftest contabo`).
Next: local set-of-marks fallback (no remote GPU), DPI/multi-monitor, replay compilation, audit report.

MIT.
