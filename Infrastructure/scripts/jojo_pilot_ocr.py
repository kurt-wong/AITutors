import os, sys
from pathlib import Path
ROOT = Path(r"D:\Project\AITutors")
sys.path.insert(0, str(ROOT / "Preprocessing" / "ocr_service"))
import batch_convert_pdf as B
B.session.proxies = {}
B.session.verify = False
B.TOKEN = os.environ.get("OCR_API_TOKEN") or __import__("subprocess").check_output(
    ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')"],
    text=True).strip()
pdf = ROOT / "Preprocessing" / "original" / "Jojo统练" / "数学" / "25高一期中数学.pdf"
out = ROOT / "Question Core" / "runs" / "jojo_practice_import_01" / "ocr" / "数学"
out.mkdir(parents=True, exist_ok=True)
B.LOG_FILE = str(out / "ocr_batch_internal.log")
good, pages = B.process_pdf(str(pdf), str(out), pdf.name, {})
print({"good": good, "pages": pages, "out": str(out)})
