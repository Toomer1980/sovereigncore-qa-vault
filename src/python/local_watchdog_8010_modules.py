import os, subprocess, sys, time, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
LAUNCHER = os.path.join(ROOT, "modules", "run_local_8010.py")
try:
    if requests.get("http://127.0.0.1:8010/api/streams/status", timeout=4).status_code == 200:
        sys.exit(0)
except Exception:
    pass
subprocess.Popen([PYW, LAUNCHER], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
