import pathlib
import shutil
import time

SRC = pathlib.Path("/root/gama_hc_daemon.py")
BAK = SRC.with_suffix(f".py.bak_hardening_{time.strftime('%Y%m%d_%H%M')}")
s = SRC.read_text(encoding="utf-8", errors="replace")

OLD_RUN = '''class Client(threading.Thread):
    def __init__(self, conn, addr):
        super().__init__(daemon=True); self.c, self.a = conn, addr
    def run(self):
        f = self.c.makefile("rw", encoding="utf-8")
        for line in f:
            line=line.strip()
            if not line: continue
            try:
                req=json.loads(line); _cmd=req.get("cmd","")
                # HC_DAEMON_AUTH_V1: akcija bez ispravnog tokena -> odbij (HC_DUAL_TOKEN_V1: prihvati i stari)
                _tg = req.get("tok", "")
                _tok_ok = (_tg == HC_TOKEN) or (bool(HC_TOKEN_OLD) and _tg == HC_TOKEN_OLD)
                _peer = self.a[0] if self.a else ""
                _loop = _peer in _LOOPBACK_PEERS
                if HC_ENFORCE and HC_TOKEN and _needs_token(_cmd) and not _tok_ok:
                    res={"ok":False,"err":"token nije ispravan (auth)","host":HOSTNAME}
                elif HC_ENFORCE and HC_TOKEN and _needs_read_token(_cmd) and not _loop and not _tok_ok:
                    # HC_READ_AUTH_V1: citanje sa mreze (ne loopback) trazi token
                    res={"ok":False,"err":"token","host":HOSTNAME}
                else:
                    res=handle(_cmd)
                res["_ts"]=round(time.time(),3)
                f.write(json.dumps(res, ensure_ascii=False)+"\\n"); f.flush()
            except Exception as e:
                f.write(json.dumps({"ok":False,"err":str(e)[:150]})+"\\n"); f.flush()
        try: self.c.close()
        except: pass
'''

NEW_RUN = '''# ---------------------------------------------------------------- HC_HARDEN_V1
_HC_DENY = ("/etc/shadow", "/etc/gama", "/root/.ssh", "/root/.secrets",
            "/root/.gama_api_keys", "/root/.gama_hc_token", "/root/.config/gh")
_HC_SAFE = ("ping", "who", "caps", "capabilities")


def _hc_audit(rec):
    try:
        d = "/var/log/gama"
        if not os.path.isdir(d):
            d = "/tmp"
        with open(os.path.join(d, "hc_audit.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\\n")
    except Exception:
        pass


def _hc_denied(cmd):
    head = cmd.strip().split(" ", 1)[0].lower()
    if head.startswith("file_") or head in ("shell", "run"):
        return any(p in cmd for p in _HC_DENY)
    return False


class Client(threading.Thread):
    def __init__(self, conn, addr):
        super().__init__(daemon=True); self.c, self.a = conn, addr
    def run(self):
        f = self.c.makefile("rw", encoding="utf-8")
        for line in f:
            line=line.strip()
            if not line: continue
            _t0 = time.time()
            _peer = self.a[0] if self.a else ""
            _tok_ok = False; _loop = False; _cmd = ""
            try:
                req=json.loads(line); _cmd=req.get("cmd","")
                _tg = req.get("tok", "")
                _tok_ok = (_tg == HC_TOKEN) or (bool(HC_TOKEN_OLD) and _tg == HC_TOKEN_OLD)
                _loop = _peer in _LOOPBACK_PEERS
                _head = _cmd.strip().split(" ", 1)[0].lower()
                if not HC_TOKEN and _head not in _HC_SAFE:
                    res={"ok":False,"err":"HC_FAILCLOSED_V1: daemon bez tokena odbija komande","host":HOSTNAME}
                elif _hc_denied(_cmd):
                    res={"ok":False,"err":"HC_PATH_DENY_V1: zabranjena putanja","host":HOSTNAME}
                elif HC_ENFORCE and HC_TOKEN and _needs_token(_cmd) and not _tok_ok:
                    res={"ok":False,"err":"token nije ispravan (auth)","host":HOSTNAME}
                elif HC_ENFORCE and HC_TOKEN and _needs_read_token(_cmd) and not _loop and not _tok_ok:
                    res={"ok":False,"err":"token","host":HOSTNAME}
                else:
                    res=handle(_cmd)
                res["_ts"]=round(time.time(),3)
                _hc_audit({"ts": round(_t0,3), "peer": _peer, "loop": bool(_loop), "node": HOSTNAME,
                           "cmd": _cmd[:120], "tok_ok": bool(_tok_ok),
                           "ok": bool(res.get("ok")), "ms": int((time.time()-_t0)*1000)})
                f.write(json.dumps(res, ensure_ascii=False)+"\\n"); f.flush()
            except Exception as e:
                _hc_audit({"ts": round(_t0,3), "peer": _peer, "node": HOSTNAME, "cmd": _cmd[:120],
                           "err": str(e)[:80], "ok": False, "ms": int((time.time()-_t0)*1000)})
                f.write(json.dumps({"ok":False,"err":str(e)[:150]})+"\\n"); f.flush()
        try: self.c.close()
        except: pass
'''

assert OLD_RUN in s, "Client.run blok nije nađen"
shutil.copy2(SRC, BAK)
SRC.write_text(s.replace(OLD_RUN, NEW_RUN), encoding="utf-8")
print("patch primijenjen; backup:", BAK.name)
