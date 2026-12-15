import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAK_DIR = r"C:\SovereignCore_Quarantine_Copies\assimilated_core_backup"
GI_FP = os.path.join(ROOT, ".gitignore")

# A. Ensure generated Printify PNGs and token files stay git-ignored
existing = open(GI_FP, encoding="utf-8-sig", errors="replace").read() if os.path.exists(GI_FP) else ""
needed = [
    "deliverables/printify_art/*.png",
    "config/x_oauth2_token.json",
    "config/*token*.json",
]
add = [p for p in needed if p not in existing]
if add:
    with open(GI_FP, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n# Printify Art & OAuth Token Hygiene\n" + "\n".join(add) + "\n")
    print(f"[GITIGNORE] Added {len(add)} protection rule(s)")

# B. Safely snapshot modified/untracked files inside modules/assimilated_core before restoring
st = subprocess.check_output(["git", "status", "--porcelain", "modules/assimilated_core"], cwd=ROOT, text=True)
moved_untracked = 0
backed_modified = 0
for ln in st.splitlines():
    if len(ln) < 4:
        continue
    code, rel = ln[:2], ln[3:].strip().strip('"')
    src = os.path.join(ROOT, rel)
    dst = os.path.join(BAK_DIR, rel)
    if os.path.isfile(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        if code == "??":
            os.remove(src)
            moved_untracked += 1
        else:
            backed_modified += 1

if backed_modified > 0:
    subprocess.run(["git", "restore", "modules/assimilated_core"], cwd=ROOT, check=False)

print(f"[GIT HYGIENE] Backed up & restored {backed_modified} modified file(s), quarantined {moved_untracked} untracked file(s) -> {BAK_DIR}")
