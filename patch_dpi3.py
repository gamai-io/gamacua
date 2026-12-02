import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120_v4.py")
dst = pathlib.Path("/tmp/hc_shots/d7120_v5.py")
s = src.read_text(encoding="utf-8", errors="replace")

# 1) na vrh fajla: izračunaj fizičku rezoluciju odmah (DPI aware)
ANCHOR = "SHOT = os.path.join(os.environ.get(\"TEMP\", \".\"), \"gama_hc_shot.png\")"
assert ANCHOR in s
TOP = ANCHOR + '''

# ===== PHYS_SIZE_V1 (2026-12-02) =====
try:
    import ctypes as _ct
    _u32 = _ct.windll.user32
    try:
        _u32.SetProcessDPIAware()
    except Exception:
        pass
    PHYS_W = int(_u32.GetSystemMetrics(0))
    PHYS_H = int(_u32.GetSystemMetrics(1))
except Exception:
    PHYS_W, PHYS_H = 0, 0
'''
s = s.replace(ANCHOR, TOP, 1)

# 2) dpi_info koristi PHYS_W/H
OLD = '''    pw, ph = _physical_size()'''
NEW = '''    pw, ph = (PHYS_W, PHYS_H) if PHYS_W and PHYS_H else _physical_size()'''
assert OLD in s
s = s.replace(OLD, NEW, 1)

dst.write_text(s, encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v5 OK:", len(s), "B")
