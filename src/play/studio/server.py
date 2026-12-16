"""The studio: a page in your browser for looking at runs.

    play studio        then open http://127.0.0.1:8765

The page asks this small server for runs as JSON. The server only reads and deletes run
folders in work/runs/; it knows nothing the command line doesn't.
"""

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from play import runs

PAGE = Path(__file__).with_name("page.html")


def text_of(path: Path) -> str | None:
    return path.read_text() if path.exists() else None


def json_of(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def pages_in(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.glob("page-*"))


def run_info(folder: Path) -> dict:
    """Everything the page shows for one run. Files (pages, the original) are fetched by name."""
    # validated, so runs saved before a field existed get its default (steps, pages, ...)
    summary = runs.Summary.model_validate_json((folder / "summary.json").read_text()).model_dump(
        mode="json"
    )
    f = {step: folder / name for step, name in runs.FOLDERS.items()}
    info: dict = {"summary": summary, "steps": {}}
    if f["read"].exists():
        originals = sorted(f["read"].glob("original.*"))
        original = originals[0] if originals else None
        info["steps"]["read"] = {
            "original": f"{runs.FOLDERS['read']}/{original.name}" if original else None,
            "original_text": text_of(original)
            if original and original.suffix in (".txt", ".md")
            else None,
            "text": text_of(f["read"] / "text.txt"),
            "pages": pages_in(f["read"]),
        }
    if f["shrink"].exists():
        info["steps"]["shrink"] = {
            "pages": pages_in(f["shrink"]),
            "sizes": json_of(f["shrink"] / "sizes.json") or [],
        }
    for step in ("transcribe", "extract"):
        if f[step].exists():
            info["steps"][step] = {
                "prompt": text_of(f[step] / "prompt.md"),
                "call": json_of(f[step] / "call.json"),
            }
    if "transcribe" in info["steps"]:
        info["steps"]["transcribe"]["text"] = text_of(f["transcribe"] / "text.txt")
    if "extract" in info["steps"]:
        graph = runs.graph_of(folder)
        info["steps"]["extract"]["graph"] = (
            {"compact": graph.model_dump(by_alias=True), "full": graph.model_dump()}
            if graph
            else None
        )
    return info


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

    def send_file(self) -> None:
        """/files/<run>/<step folder>/<file>: a page or the original, as saved in the run."""
        run, step, name = unquote(self.path.removeprefix("/files/")).split("/")
        path = runs.find(run) / Path(step).name / Path(name).name
        if not path.is_file():
            raise FileNotFoundError(name)
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send(200, path.read_bytes(), kind)

    def do_GET(self) -> None:
        try:
            if self.path == "/":
                self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/runs":
                self.send_json([s.model_dump(mode="json") for s in runs.all_runs()])
            elif self.path.startswith("/files/"):
                self.send_file()
            elif self.path.startswith("/api/runs/"):
                self.send_json(run_info(runs.find(self.run_name())))
            else:
                self.send_json({"error": "not found"}, 404)
        except (FileNotFoundError, ValueError) as e:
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
