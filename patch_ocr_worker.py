import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120_v7.py")
dst = pathlib.Path("/tmp/hc_shots/d7120_v8.py")
s = src.read_text(encoding="utf-8", errors="replace")

START = s.index('    if c == "ocr_win" or c == "ocr":')
END = s.index('    if c.startswith("sister "):', START)
OLD = s[START:END]

NEW = '''    if c == "ocr_win" or c == "ocr":
        if not shot(): return {"ok": False, "err": "screenshot failed"}
        return _ocr_inproc(SHOT)

'''

assert "rapidocr_onnxruntime" in OLD

HELPER = '''# ===== OCR_INPROC_V1 (2026-12-02): model se ucita jednom, OCR ~0.3 s po pozivu =====
_OCR_ENGINE = None
_OCR_LOCK = __import__("threading").Lock()


def _ocr_boxes(png):
    global _OCR_ENGINE
    with _OCR_LOCK:
        try:
            if _OCR_ENGINE is None:
                from rapidocr_onnxruntime import RapidOCR
                _OCR_ENGINE = RapidOCR()
        except Exception as e:
            return None, str(e)[:120]
        try:
            r, _ = _OCR_ENGINE(png)
        except Exception as e:
            return None, str(e)[:120]
    boxes = []
    for item in (r or []):
        try:
            pts, txt = item[0], item[1]
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            boxes.append({"text": txt, "x": int(min(xs)), "y": int(min(ys)),
                          "w": int(max(xs) - min(xs)), "h": int(max(ys) - min(ys))})
        except Exception:
            continue
    return boxes, ""


def _ocr_inproc(png):
    boxes, err = _ocr_boxes(png)
    if boxes is None:
        return {"ok": False, "err": "ocr nedostupan: " + err}
    return {"ok": True, "via": "rapidocr-inproc", "boxes": boxes}


def _ocr_warmup():
    try:
        _ocr_boxes(SHOT)
    except Exception:
        pass


'''

assert "_ocr_inproc" not in s
s = s[:START] + NEW + s[END:]
s = s.replace("def handle_verified(", HELPER + "def handle_verified(", 1)

# warmup poslije definicija (na kraju, prije main())
s = s.replace("def main():", '''try:
    threading.Thread(target=_ocr_warmup, daemon=True).start()
except Exception:
    pass


def main():''', 1)

dst.write_text(s, encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v8 OK:", len(s), "B")
