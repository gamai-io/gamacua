import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120_v3.py")
dst = pathlib.Path("/tmp/hc_shots/d7120_v4.py")
s = src.read_text(encoding="utf-8", errors="replace")

OLD = '''def _physical_size():
    try:
        o = ps("Add-Type -AssemblyName System.Windows.Forms;"
               "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;"
               "\\"$($b.Width)x$($b.Height)\\"", 10)
        m = __import__("re").search(r"(\\d+)x(\\d+)", o or "")
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    return (0, 0)'''

NEW = '''def _physical_size():
    try:
        import ctypes
        u = ctypes.windll.user32
        try:
            u.SetProcessDPIAware()
        except Exception:
            pass
        w = int(u.GetSystemMetrics(0)); h = int(u.GetSystemMetrics(1))
        if w > 0 and h > 0:
            return (w, h)
    except Exception:
        pass
    return (0, 0)'''

assert OLD in s, "stari _physical_size nije nađen"
dst.write_text(s.replace(OLD, NEW), encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v4 OK:", len(dst.read_text(encoding='utf-8')), "B")
