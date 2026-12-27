import os, json, pathlib, tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, queue

config = pathlib.Path(os.environ.get("LOCALAPPDATA", str(pathlib.Path.home()))) / "VirtualDriveSync" / "config.json"
try:
    settings = json.loads(config.read_text(encoding="utf-8"))
except (OSError, ValueError):
    settings = {}
root = tk.Tk()
root.title("Virtual Drive Sync")
root.geometry("560x320")
url = tk.StringVar(value=settings.get("url", ""))
token = tk.StringVar(value=settings.get("token", ""))
folder = tk.StringVar(value=settings.get("folder", str(pathlib.Path.home() / "VirtualDrive")))
status = tk.StringVar(value="Ready")
frame = ttk.Frame(root, padding=16)
frame.pack(fill="both", expand=True)
for label, var, secret in [("HTTPS relay URL", url, False), ("Access token", token, True), ("Destination folder", folder, False)]:
    ttk.Label(frame, text=label).pack(anchor="w")
    ttk.Entry(frame, textvariable=var, show="*" if secret else "").pack(fill="x", pady=(0,8))
def browse():
    p = filedialog.askdirectory()
    if p: folder.set(p)
ttk.Button(frame, text="Browse folder", command=browse).pack(anchor="w")
events = queue.Queue()
running = False
def start():
    global running
    if running: return
    u, t, f = url.get().strip().rstrip("/"), token.get().strip(), folder.get().strip()
    if not u.startswith("https://") or not t or not f:
        messagebox.showerror("Settings", "Enter an HTTPS URL, token and folder.")
        return
    try:
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps({"url":u,"token":t,"folder":f}), encoding="utf-8")
    except OSError as e:
        messagebox.showerror("Settings", str(e)); return
    os.environ.update(DRIVE_URL=u, DRIVE_TOKEN=t, DRIVE_FOLDER=f)
    running = True
    button.config(state="disabled")
    status.set("Sync running. Keep this window open.")
    def worker():
        try:
            import receiver
            receiver.run()
        except Exception as e:
            events.put(str(e))
    threading.Thread(target=worker, daemon=True).start()
def poll():
    global running
    try:
        err = events.get_nowait()
        status.set("Error: " + err)
        running = False
        button.config(state="normal")
    except queue.Empty: pass
    root.after(500, poll)
button = ttk.Button(frame, text="Save and start sync", command=start)
button.pack(anchor="w", pady=8)
ttk.Label(frame, textvariable=status, wraplength=500).pack(anchor="w")
poll()
root.mainloop()
