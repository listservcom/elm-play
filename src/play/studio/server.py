"""The studio: a page in your browser for looking at runs.

    play studio        then open http://127.0.0.1:8765

The page asks this small server for runs as JSON. The server only reads and deletes run
folders in work/runs/; it knows nothing the command line doesn't.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from play import runs

PAGE = Path(__file__).with_name("page.html")


def text_of(path: Path) -> str | None:
    return path.read_text() if path.exists() else None


def run_info(folder: Path) -> dict:
    """Everything the page shows for one run."""
    summary = json.loads((folder / "summary.json").read_text())
    graph = runs.graph_of(folder)
    call = text_of(folder / "4-extract" / "call.json")
    originals = sorted((folder / "1-read").glob("original.*"))
    return {
        "summary": summary,
        "read": {
            "original": text_of(originals[0]) if originals else None,
            "text": text_of(folder / "1-read" / "text.txt"),
        },
        "extract": {
            "prompt": text_of(folder / "4-extract" / "prompt.md"),
            "call": json.loads(call) if call else None,
            "graph": {
                "compact": graph.model_dump(by_alias=True),
                "full": graph.model_dump(),
            }
            if graph
            else None,
        },
    }


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data: object, status: int = 200) -> None:
        self.send(status, json.dumps(data).encode())

    def run_name(self) -> str:
        return unquote(self.path.removeprefix("/api/runs/"))

    def do_GET(self) -> None:
        try:
            if self.path == "/":
                self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/runs":
                self.send_json([s.model_dump(mode="json") for s in runs.all_runs()])
            elif self.path.startswith("/api/runs/"):
                self.send_json(run_info(runs.find(self.run_name())))
            else:
                self.send_json({"error": "not found"}, 404)
        except FileNotFoundError as e:
            self.send_json({"error": str(e)}, 404)

    def do_DELETE(self) -> None:
        try:
            runs.delete(runs.find(self.run_name()))
            self.send_json({"deleted": self.run_name()})
        except FileNotFoundError as e:
            self.send_json({"error": str(e)}, 404)

    def log_message(self, format: str, *args: object) -> None:
        pass  # keep the terminal quiet


def serve(port: int = 8765) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"studio: http://127.0.0.1:{port}   (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
