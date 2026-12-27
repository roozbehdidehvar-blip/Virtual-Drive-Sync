"""Private file relay. Run behind an HTTPS reverse proxy. Python 3.11+."""
import os, json, uuid, hmac, shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

TOKEN = os.environ.get("DRIVE_TOKEN", "")
if len(TOKEN) < 32:
    raise SystemExit("Set DRIVE_TOKEN to a random secret of at least 32 characters.")
ROOT = Path(os.environ.get("DRIVE_STORAGE", "drive-data")).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
LIMIT = int(os.environ.get("DRIVE_MAX_BYTES", str(1024**3)))

class Handler(BaseHTTPRequestHandler):
    def authorized(self):
        return hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + TOKEN)

    def reply(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def route(self):
        if not self.authorized():
            self.reply(401, {"error": "unauthorized"})
            return None
        return urlparse(self.path)

    def do_POST(self):
        u = self.route()
        if u is None: return
        if u.path != "/upload": return self.reply(404, {})
        try:
            size = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            return self.reply(400, {})
        if size < 0 or size > LIMIT: return self.reply(413, {})
        name = parse_qs(u.query).get("name", ["file"])[0][:200]
        ident = uuid.uuid4().hex
        tmp = ROOT / (ident + ".part")
        try:
            with tmp.open("wb") as out:
                left = size
                while left:
                    chunk = self.rfile.read(min(left, 1024*1024))
                    if not chunk: raise EOFError()
                    out.write(chunk)
                    left -= len(chunk)
            tmp.replace(ROOT / (ident + ".bin"))
            meta = ROOT / (ident + ".tmp")
            meta.write_text(json.dumps({"id": ident, "name": name, "size": size}), encoding="utf-8")
            meta.replace(ROOT / (ident + ".json"))
            self.reply(201, {"id": ident})
        except (OSError, EOFError):
            tmp.unlink(missing_ok=True)
            self.reply(500, {"error": "upload failed"})

    def do_GET(self):
        u = self.route()
        if u is None: return
        if u.path == "/files":
            items = []
            for p in ROOT.glob("*.json"):
                try: items.append(json.loads(p.read_text(encoding="utf-8")))
                except (OSError, ValueError): pass
            return self.reply(200, items)
        ident = u.path.removeprefix("/file/")
        if not u.path.startswith("/file/") or len(ident) != 32 or any(c not in "0123456789abcdef" for c in ident):
            return self.reply(404, {})
        p = ROOT / (ident + ".bin")
        if not p.exists(): return self.reply(404, {})
        with p.open("rb") as f:
            self.send_response(200)
            self.send_header("Content-Length", str(p.stat().st_size))
            self.send_header("Content-Type", "application/octet-stream")
            self.end_headers()
            shutil.copyfileobj(f, self.wfile)

    def do_DELETE(self):
        u = self.route()
        if u is None: return
        ident = u.path.removeprefix("/file/")
        if not u.path.startswith("/file/") or len(ident) != 32 or any(c not in "0123456789abcdef" for c in ident):
            return self.reply(404, {})
        (ROOT / (ident + ".json")).unlink(missing_ok=True)
        (ROOT / (ident + ".bin")).unlink(missing_ok=True)
        self.reply(200, {"ok": True})

if __name__ == "__main__":
    ThreadingHTTPServer((os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
