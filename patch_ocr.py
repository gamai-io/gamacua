import pathlib
import py_compile

src = pathlib.Path("/tmp/hc_shots/d7120_v6.py")
dst = pathlib.Path("/tmp/hc_shots/d7120_v7.py")
s = src.read_text(encoding="utf-8", errors="replace")

OLD = '''    if c == "ocr_win" or c == "ocr":
        if not shot(): return {"ok": False, "err": "screenshot failed"}
        # brzi OCR preko RapidOCR ako ima python
        code = "import sys,json;from rapidocr_onnxruntime import RapidOCR;e=RapidOCR();r,_=e(sys.argv[1]);print(json.dumps([{'t':x[1],'x':int(x[0][0][0]),'y':int(x[0][0][1])} for x in (r or [])]))"
        out = sh("python -c \\"%s\\" \\"%s\\"" % (code, SHOT), 40)'''

NEW = '''    if c == "ocr_win" or c == "ocr":
        if not shot(): return {"ok": False, "err": "screenshot failed"}
        # OCR_RAPID_V2: puni put do python.exe (ne 'python' stub), w/h u boxevima, timeout 60
        _py = sys.executable.replace("pythonw.exe", "python.exe")
        code = ("import sys,json;from rapidocr_onnxruntime import RapidOCR;e=RapidOCR();r,_=e(sys.argv[1]);"
                "print(json.dumps([{'text':x[1],'x':int(min(p[0] for p in x[0])),'y':int(min(p[1] for p in x[0])),"
                "'w':int(max(p[0] for p in x[0])-min(p[0] for p in x[0])),"
                "'h':int(max(p[1] for p in x[0])-min(p[1] for p in x[0]))} for x in (r or [])]))")
        out = sh('"%s" -c "%s" "%s"' % (_py, code, SHOT), 60)'''

assert OLD in s, "OCR blok nije nađen"
s = s.replace(OLD, NEW, 1)
dst.write_text(s, encoding="utf-8")
py_compile.compile(str(dst), doraise=True)
print("v7 OK:", len(s), "B")
