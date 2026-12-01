import pathlib
import shutil
import time

SRC = pathlib.Path("/root/gama_hc_daemon.py")
s = SRC.read_text(encoding="utf-8", errors="replace")

OLD = '''    if c.startswith("click_text "):
        # click_text <tekst> -> OCR nadji tekst i klikni centar
        target = c[11:].strip().lower()
        try:
            boxes = ocr_boxes() if "ocr_boxes" in globals() else []'''
NEW = '''    if c.startswith("click_text "):
        # click_text <tekst> -> OCR nadji tekst i klikni centar
        # CLICK_TEXT_FIX_V1 (2026-12-02): ocr_boxes trazi png; uzmi svjez screenshot
        target = c[11:].strip().strip('"').strip("'").lower()
        try:
            _png = screenshot()
            boxes = ocr_boxes(_png) if "ocr_boxes" in globals() else []'''

assert OLD in s, "blok nije nađen"
shutil.copy2(SRC, SRC.with_suffix(f".py.bak_clicktext_{time.strftime('%H%M')}"))
SRC.write_text(s.replace(OLD, NEW), encoding="utf-8")
print("click_text popravljen")
