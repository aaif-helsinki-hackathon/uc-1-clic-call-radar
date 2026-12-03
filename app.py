"""EU call screener for CLIC Innovation: a local web app.

    uv run python app.py        # then open http://localhost:8765
"""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from calls import load_calls, refresh_calls
from score import load_scores, score_calls
from themes import THEMES

PORT = 8765
INDEX = Path(__file__).parent / "web" / "index.html"
refresh = {"running": False, "stage": "", "done": 0, "total": 0, "error": ""}
refresh_lock = threading.Lock()


def payload():
    """Everything the page ranks on: calls without their full text, joined with scores."""
    calls, scores = load_calls(), load_scores()
    judged = [
        {**{k: v for k, v in call.items() if k != "text"}, **scores[call["id"]]}
        for call in calls
        if call["id"] in scores
    ]
    themes = {k: {"label": t["label"], "weight": t["default_weight"]} for k, t in THEMES.items()}
    return {"themes": themes, "calls": judged, "unjudged": len(calls) - len(judged)}


def run_refresh():
    def progress(done, total):
        refresh.update(stage="judging", done=done, total=total)

    try:
        refresh.update(stage="fetching", done=0, total=0, error="")
        calls = refresh_calls()
        refresh.update(stage="judging")
        _, failed = score_calls(calls, on_progress=progress)
        if failed:
            refresh["error"] = f"{failed} calls could not be judged. Refresh again to retry them."
    except Exception as error:  # shown in the page instead of dying silently in a thread
        refresh["error"] = f"Refresh failed: {error}"
    finally:
        refresh["running"] = False


class Handler(BaseHTTPRequestHandler):
    def send(self, body, content_type="application/json", status=200):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.send(INDEX.read_bytes(), "text/html")
        elif url.path == "/api/calls":
            self.send(payload())
        elif url.path == "/api/status":
            self.send(refresh)
        elif url.path == "/api/text":
            wanted = parse_qs(url.query).get("id", [""])[0]
            text = next((c["text"] for c in load_calls() if c["id"] == wanted), None)
            self.send({"text": text}, status=200 if text is not None else 404)
        else:
            self.send({"error": "not found"}, status=404)

    def do_POST(self):
        # A refresh spends model calls: only this page may start one, not another site.
        origin = self.headers.get("Origin")
        if self.path != "/api/refresh" or (origin and urlparse(origin).netloc != self.headers.get("Host")):
            return self.send({"error": "not allowed"}, status=403)
        with refresh_lock:
            if not refresh["running"]:
                refresh["running"] = True
                threading.Thread(target=run_refresh, daemon=True).start()
        self.send(refresh)

    def log_message(self, *args):  # keep the terminal for errors
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    # Local only by default; a container sets HOST=0.0.0.0 to be reachable from outside.
    host = os.environ.get("HOST", "127.0.0.1")
    print(f"EU call screener: http://localhost:{port}", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
