import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120_v5.py")
dst = pathlib.Path("/tmp/hc_shots/d7120_v6.py")
s = src.read_text(encoding="utf-8", errors="replace")

OLD = '''def handle_verified(cmd, timeout=25):
    is_act = any(cmd.startswith(p) for p in _ACT_PREFIX)'''
NEW = '''_HEAVY = ("shell ", "run ", "do ", "ocr", "uia", "job_", "rec_", "som", "open ", "screenshot")


def handle_verified(cmd, timeout=None):
    if timeout is None:
        timeout = 300 if any(cmd.startswith(p) for p in _HEAVY) else 25
    is_act = any(cmd.startswith(p) for p in _ACT_PREFIX)'''

assert OLD in s
dst.write_text(s.replace(OLD, NEW, 1), encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v6 OK:", len(dst.read_text(encoding='utf-8')), "B")
