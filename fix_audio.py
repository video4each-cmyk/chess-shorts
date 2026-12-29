# Bekleyen eski videolari guncel tasarimla (aciklamali, muziksiz) yeniden uretir. Her video bir kez.
import json, os, subprocess, sys

REPO = os.environ["GITHUB_REPOSITORY"]

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout

todo = {}
for r in json.loads(run("gh", "api", f"repos/{REPO}/releases?per_page=100")):
    if not (r.get("name") or "").endswith("v2") and "sent-to-buffer" not in (r.get("body") or ""):
        todo[r["tag_name"].replace("puzzle-", "")] = r["tag_name"]
if not todo:
    sys.exit(0)

rows = {}
with subprocess.Popen(["zstd", "-dc", "p.zst"], stdout=subprocess.PIPE, text=True) as z:
    for line in z.stdout:
        pid = line.split(",", 1)[0]
        if pid in todo:
            rows[pid] = line

for pid, line in rows.items():
    p = subprocess.run([sys.executable, "make_video.py"], input=line, text=True, env={**os.environ, "USED": ""})
    if p.returncode:
        print("Atlandi:", pid)
        continue
    run("gh", "release", "upload", todo[pid], "short.mp4", "--clobber")
    run("gh", "release", "edit", todo[pid], "--title", pid + " v2")
    print("Yenilendi:", pid)
