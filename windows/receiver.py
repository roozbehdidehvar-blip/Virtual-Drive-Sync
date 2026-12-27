"""Run with Python 3.11+. Downloads new files to DRIVE_FOLDER."""
import os, time, json, urllib.request, urllib.parse, re
from pathlib import Path

BASE = os.environ["DRIVE_URL"].rstrip("/")
TOKEN = os.environ["DRIVE_TOKEN"]
DEST = Path(os.environ.get("DRIVE_FOLDER", str(Path.home() / "VirtualDrive")))
if not BASE.startswith("https://"):
    raise SystemExit("DRIVE_URL must use HTTPS")
DEST.mkdir(parents=True, exist_ok=True)
STATE = DEST / ".received-ids.json"
def request(path, method="GET"):
    req = urllib.request.Request(BASE + path, method=method, headers={"Authorization": "Bearer " + TOKEN})
    return urllib.request.urlopen(req, timeout=120)
def safe_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name)).strip(" .")[:150]
    if not name or name.split(".")[0].upper() in {"CON","PRN","AUX","NUL", *("COM"+str(i) for i in range(1,10)), *("LPT"+str(i) for i in range(1,10))}: name = "_" + name
    return name
def run():
    done = set(json.loads(STATE.read_text()) if STATE.exists() else [])
    while True:
        try:
            with request("/files") as r: items = json.load(r)
            for item in items:
                ident = item["id"]
                if not re.fullmatch("[0-9a-f]{32}", ident): continue
                if ident not in done:
                    name = safe_name(item["name"])
                    target = DEST / name
                    if target.exists(): target = DEST / (ident[:8] + "_" + name)
                    if target.exists(): target = DEST / (ident + "_" + name)
                    temp = DEST / (ident + ".partial")
                    with request("/file/" + ident) as r, temp.open("wb") as f:
                        while chunk := r.read(1024*1024): f.write(chunk)
                    if temp.stat().st_size != item["size"]: raise IOError("size mismatch")
                    temp.replace(target)
                    done.add(ident)
                    state_tmp = STATE.with_suffix(".tmp")
                    state_tmp.write_text(json.dumps(sorted(done)))
                    state_tmp.replace(STATE)
                    print("Saved", target, flush=True)
                # Remove relay copy only after local download and state are saved.
                with request("/file/" + ident, "DELETE") as r: r.read()
        except Exception as e: print("Retry:", e, flush=True)
        time.sleep(10)
if __name__ == "__main__": run()
