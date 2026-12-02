import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120_v2.py")  # već ima handle_verified
dst = pathlib.Path("/tmp/hc_shots/d7120_v3.py")
s = src.read_text(encoding="utf-8", errors="replace")

HELPER = '''# ===== DPI_SCALE_V1 (2026-12-02): capture je skaliran, SendInput traži fizičke piksele =====
_DPI_CACHE = {}


def _physical_size():
    try:
        o = ps("Add-Type -AssemblyName System.Windows.Forms;"
               "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;"
               "\\"$($b.Width)x$($b.Height)\\"", 10)
        m = __import__("re").search(r"(\\d+)x(\\d+)", o or "")
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    return (0, 0)


def dpi_info():
    if _DPI_CACHE:
        return _DPI_CACHE
    pw, ph = _physical_size()
    cw, ch = 0, 0
    try:
        from PIL import Image
        if os.path.exists(SHOT):
            with Image.open(SHOT) as im:
                cw, ch = im.size
    except Exception:
        pass
    sx = round(pw / cw, 3) if (cw and pw) else 1.0
    sy = round(ph / ch, 3) if (ch and ph) else 1.0
    _DPI_CACHE.update({"captured": [cw, ch], "physical": [pw, ph], "scale": [sx, sy]})
    return _DPI_CACHE


'''

assert "def dpi_info" not in s
s = s.replace("def handle_verified(", HELPER + "def handle_verified(", 1)

# size -> dodaj dpi
OLD_SIZE = '''    if c == "size":'''
assert OLD_SIZE in s
s = s.replace(OLD_SIZE, '''    if c == "size":
        _d = dpi_info()
        return {"ok": True, "size": "%dx%d" % tuple(_d["captured"]) if _d["captured"][0] else "?",
                "physical": "%dx%d" % tuple(_d["physical"]) if _d["physical"][0] else "?",
                "scale": _d["scale"]}''', 1)

dst.write_text(s, encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v3 OK:", len(s), "B")
