"""Small public HTTP API so a web page can run the same NAFDAC check as the agent.

GET /api/check?q=<what is printed on the pack>  -> JSON
GET /health                                     -> {"ok": true}

Read-only: it only reads NAFDAC's public Greenbook. No login, no data stored.
CORS is open so the Authentick web page (built with Shelled) can call it from the browser.
"""
from __future__ import annotations

import json
import os
import threading
import time
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from checker import GREEN, RED_CLONE, UNSURE, check, norm_number
from greenbook import search, to_record
from nafdac_task import answer, is_non_drug, parse, real_registrations

WEB_DIR = Path(__file__).with_name("web") / "dist"   # the Authentick web page (built with Shelled)
STATIC = {"/app.js": "application/javascript; charset=utf-8", "/app.css": "text/css; charset=utf-8"}
# v4 scanner files (tesseract.js reader, engine and English data), served from our own domain
OCR_TYPES = {".js": "application/javascript; charset=utf-8", ".gz": "application/octet-stream"}
MAX_QUERY = 300
RATE_LIMIT = 30          # requests per minute per visitor
_hits: dict[str, deque] = defaultdict(deque)
_lock = threading.Lock()


def check_json(q: str) -> dict:
    """Same rules as the chat agent, returned as structured JSON for a UI."""
    started = time.perf_counter()
    q = (q or "").strip()[:MAX_QUERY]
    pack = parse(q)
    if pack is None:
        title, text, actions = answer(q, [])
        return {"verdict": "NON_DRUG" if is_non_drug(q) else "NEED_DETAILS", "title": title, "message": text, "actions": actions,
                "latency_ms": int((time.perf_counter() - started) * 1000)}

    rows = search(norm_number(pack["nafdac_number"]))          # one live Greenbook call
    records = [to_record(r) for r in rows if norm_number(r.get("NAFDAC")) == norm_number(pack["nafdac_number"])]

    genuine, name_rows = [], []
    if not records and is_non_drug(q):
        verdict, result = "NON_DRUG", {"problems": [], "warnings": [], "record": None, "checked": []}
    elif not records:
        verdict, result = "NOT_FOUND", {"problems": [], "warnings": [], "record": None, "checked": []}
    elif not pack["name"]:
        verdict = "NUMBER_ONLY"
        result = check({"nafdac_number": pack["nafdac_number"], "name": records[0]["product"]}, records)
        result = {**result, "checked": [], "problems": []}
    else:
        result = check(pack, records)
        verdict = {GREEN: "MATCH", RED_CLONE: "MISMATCH", UNSURE: "CHECK"}.get(result["verdict"], "NOT_FOUND")
        if verdict == "MISMATCH" and any(p.startswith("Name:") for p in result["problems"]):
            # Second live call, only on a name mismatch: what the pack's product is really registered as.
            try:
                name_rows = search(pack["name"], timeout=6)
            except Exception:
                name_rows = []
            genuine = real_registrations(pack, name_rows)
    title, text, actions = answer(q, rows, name_rows=name_rows)

    return {
        "verdict": verdict,              # MATCH | MISMATCH | NOT_FOUND | NUMBER_ONLY | NEED_DETAILS | NON_DRUG | CHECK
        "title": title,
        "message": text,                 # same Markdown the ASI:One agent sends
        "actions": actions,
        "pack": pack,                    # what we read from the input
        "record": result["record"],      # NAFDAC's official record (or null)
        "problems": result["problems"],
        "warnings": result["warnings"],
        "checked": result["checked"],
        "genuine": [{"nafdac_number": g["nafdac_number"], "product": g["product"], "manufacturer": g["manufacturer"]}
                    for g in genuine],
        "source": "NAFDAC Greenbook (live)",
        "latency_ms": int((time.perf_counter() - started) * 1000),
    }


def _allowed(ip: str) -> bool:
    now = time.time()
    with _lock:
        q = _hits[ip]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            return False
        q.append(now)
        return True


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: dict):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _file(self, name: str, ctype: str, max_age: int = 0):
        path = (WEB_DIR / name).resolve()
        if WEB_DIR.resolve() not in path.parents or not path.is_file():
            return self._send(404, {"error": "web page not built"})
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", f"public, max-age={max_age}" if max_age else "no-cache")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send(204, {})

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            return self._file("index.html", "text/html; charset=utf-8")
        if url.path in STATIC:
            return self._file(url.path.lstrip("/"), STATIC[url.path])
        if url.path.startswith("/ocr/"):
            ctype = OCR_TYPES.get(Path(url.path).suffix)
            if not ctype:
                return self._send(404, {"error": "not found"})
            return self._file(url.path.lstrip("/"), ctype, max_age=86400)
        if url.path == "/health":
            return self._send(200, {"ok": True, "service": "Authentick API",
                                    "try": "/api/check?q=B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical"})
        if url.path != "/api/check":
            return self._send(404, {"error": "not found"})
        ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
        if not _allowed(ip):
            return self._send(429, {"error": "Too many checks. Wait a minute and try again."})
        q = (parse_qs(url.query).get("q") or [""])[0]
        if not q.strip():
            return self._send(400, {"error": "Add ?q= with the NAFDAC number and name from the pack."})
        try:
            return self._send(200, check_json(q))
        except Exception:
            return self._send(502, {"error": "NAFDAC's Greenbook did not answer. Try again in a moment."})

    def log_message(self, *args):
        pass


def start_api(port: int | None = None) -> ThreadingHTTPServer:
    port = port or int(os.getenv("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Authentick API on port {port}: /api/check?q=...")
    return server


if __name__ == "__main__":
    start_api().serve_forever()
