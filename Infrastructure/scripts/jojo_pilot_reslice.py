import os, sys, subprocess
from pathlib import Path
ROOT = Path(r"D:\Project\AITutors")
md = ROOT / "Question Core" / "runs" / "jojo_practice_import_01" / "ocr" / "数学" / "25高一期中数学.md"
out = ROOT / "Question Core" / "runs" / "jojo_practice_import_01" / "reslice" / "数学" / "25高一期中数学"
out.mkdir(parents=True, exist_ok=True)
cfg = (ROOT / "Preprocessing" / "data" / ".llm_config").read_text(encoding="utf-8-sig", errors="replace").splitlines()
vals = {}
for line in cfg:
    if "=" in line:
        k, v = line.split("=", 1); vals.setdefault(k.strip(), v.strip())
env = os.environ.copy()
env.update({"LLM_PROVIDER": "mimo", "MIMO_API_KEY": vals.get("api_key", ""),
            "MIMO_BASE_URL": vals.get("base_url", "https://api.xiaomimimo.com/v1"),
            "MIMO_MODEL": "mimo-v2.6-flash",
            "RESLICE_LOCK_DIR": str(out.parent / "locks"),
            "RESLICE_LOG_DIR": str(out.parent / "logs"),
            "RESLICE_DATA_DIR": str(out.parent / "data"),
            "PYTHONIOENCODING": "utf-8"})
r = subprocess.run([sys.executable, str(ROOT / "Preprocessing" / "scripts" / "reslice_pipeline.py"),
                    "--file", str(md), "--out", str(out)], env=env, capture_output=True,
                   text=True, encoding="utf-8", errors="replace")
print("rc", r.returncode)
print((r.stdout or "")[-2000:])
print((r.stderr or "")[-2000:])
print(list(out.glob("*")))

