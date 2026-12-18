"""The studio: a page in your browser for looking at runs, and for starting new ones.

    play studio        then open http://127.0.0.1:8765

The page asks this small server for runs as JSON. The server reads and deletes run folders in
work/runs/, lists samples, saves uploads in work/samples/, and runs the steps in the background.
Keys are read from the environment the studio was started in. The page only learns whether each
key is set, never its value.
"""

import json
import mimetypes
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from play import batch, digest, prompts, runs, sweep
from play.ask import ask
from play.settings import Settings
from play.studio import play_api
from play.tools.read import IMAGE_FILES, TEXT_FILES

PAGE = Path(__file__).with_name("page.html")
PROMPT_TOOLS = ("transcribe", "extract")
UI_DIR = Path(__file__).with_name("ui")
STATIC_DIRS = {"ui": UI_DIR, "views": Path(__file__).with_name("views")}
UI_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}
SAMPLES = Path("work/samples")
ARCHIVED_SAMPLES = Path("work/archived-samples")  # a file taken off the list waits here
def archived_sample_names() -> list[str]:
    """Names of the files taken off the list, newest first."""
    if not ARCHIVED_SAMPLES.is_dir():
        return []
    files = [p for p in ARCHIVED_SAMPLES.iterdir() if p.is_file()]
    return [p.name for p in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)]


HIDDEN = Path("work/hidden-samples.json")  # examples taken off the list (they stay in examples/)
EXAMPLES = Path("examples")
SAMPLE_SUFFIXES = TEXT_FILES | set(IMAGE_FILES) | {".pdf"}
UPLOAD_LIMIT = 30 * 1024 * 1024
ASK = ask  # tests replace this, so they never call a model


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
    f = {tool: folder / name for tool, name in runs.FOLDERS.items()}
    info: dict = {"summary": summary, "steps": {}, "log": runs.read_run_log(folder)}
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
    if f["compress"].exists():
        info["steps"]["compress"] = {
            "pages": pages_in(f["compress"]),
            "sizes": json_of(f["compress"] / "sizes.json") or [],
        }
    for tool in ("transcribe", "extract"):
        if f[tool].exists():
            info["steps"][tool] = {
                "prompt": text_of(f[tool] / "prompt.md"),
                "call": json_of(f[tool] / "call.json"),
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


def prompt_texts() -> dict:
    """The text of every variant in the base and add-on sections, by name, for the steps that ask a model."""
    return {
        tool: {
            section: {
                v["name"]: prompts.read(tool, section, v["id"])
                for v in prompts.variants(tool, section)
            }
            for section in prompts.sections_for(tool)
        }
        for tool in PROMPT_TOOLS
    }


def prompt_options() -> dict:
    """The variants in each section, with their ids, notes and times, for the steps that ask a model."""
    return {
        tool: {
            section: [
                {k: v[k] for k in ("id", "name", "notes", "created_at", "updated_at")}
                for v in prompts.variants(tool, section)
            ]
            for section in prompts.sections_for(tool)
        }
        for tool in PROMPT_TOOLS
    }


def keys_status() -> dict:
    """Whether each key is set where the studio runs. Never the key itself."""
    return {
        "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "openai": bool(os.environ.get("OPENAI_API_KEY")),
    }


def hidden_samples() -> set[str]:
    return set(json.loads(HIDDEN.read_text())) if HIDDEN.is_file() else set()


def sample_names() -> list[str]:
    found: set[str] = set()
    for folder in (EXAMPLES, SAMPLES):
        if folder.is_dir():
            found |= {
                p.name
                for p in folder.iterdir()
                if p.is_file() and p.suffix.lower() in SAMPLE_SUFFIXES
            }
    return sorted(found - hidden_samples())


SAMPLE_TYPES = {
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


def find_sample(name: str) -> Path:
    base = Path(name).name  # a sample is named, never reached through folders
    for folder in (SAMPLES, EXAMPLES):
        if base and (folder / base).is_file():
            return folder / base
    raise ValueError(f"no sample called {name!r}")


def save_upload(filename: str, data: bytes) -> str:
    """Keep an uploaded sample in work/samples/ under a clean name. Returns that name."""
    base = Path(filename).name
    suffix = Path(base).suffix.lower()
    if suffix not in SAMPLE_SUFFIXES:
        raise ValueError(f"{base}: can't read {suffix or 'files with no extension'}")
    clean = re.sub(r"[^A-Za-z0-9._-]+", "-", Path(base).stem).strip("-") or "sample"
    SAMPLES.mkdir(parents=True, exist_ok=True)
    name, n = f"{clean}{suffix}", 1
    while (SAMPLES / name).exists():
        n += 1
        name = f"{clean}-{n}{suffix}"
    (SAMPLES / name).write_bytes(data)
    return name


def start_run(body: dict) -> str:
    """Start the steps in the background. Returns the run's folder name as soon as the folder
    exists. With from_run, the steps before from_step are copied from that run. The run keeps
    going, and its summary says when it is done."""
    if body.get("from_run"):
        found = runs.find(str(body["from_run"]))
        start = str(body.get("from_step") or "extract")
        recorded = Path(json.loads((found / "summary.json").read_text())["sample"])
        if start == "read":  # the whole run again, from the sample itself
            origin, sample = None, find_sample(recorded.name)
        else:
            origin, sample = found, recorded
    else:
        origin, start = None, "read"
        sample = find_sample(str(body.get("sample", "")))
    settings = Settings.model_validate(body.get("settings") or {})
    started = threading.Event()
    result: dict = {}

    def on_folder(folder: Path) -> None:
        result["run"] = folder.name
        started.set()

    def work() -> None:
        try:
            runs.run_sample(
                sample, settings, ask=ASK, on_folder=on_folder, origin=origin, start=start
            )
        except Exception as e:  # shown to the page, not lost in a thread
            result["error"] = f"{type(e).__name__}: {e}"
        finally:
            started.set()

    threading.Thread(target=work, daemon=True).start()
    started.wait(30)
    if "run" not in result:
        raise ValueError(result.get("error", "the run did not start"))
    return result["run"]


def start_batch(body: dict) -> str:
    """Run a set (or just the files named in the body) several times. Returns the batch id."""
    name = str(body.get("set", ""))
    files = body.get("files") or batch.read_set(name)
    return batch.start(
        name,
        [str(f) for f in files],
        Settings.model_validate(body.get("settings") or {}),
        int(body.get("repeats", 5)),
        str(body.get("repeat_from", "extract")),
        int(body.get("concurrency", 2)),
        find_sample,
        ASK,
    )


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_static(self) -> None:
        """/ui/<file> and /views/<file>: the shared look and the studio's view scripts. Only .css and .js files, one folder deep."""
        folder, _, name = unquote(self.path.lstrip("/")).partition("/")
        if folder not in STATIC_DIRS:
            raise FileNotFoundError(name)
        path = STATIC_DIRS[folder] / name
        if "/" in name or path.suffix not in UI_TYPES or not path.is_file():
            raise FileNotFoundError(name)
        self.send(200, path.read_bytes(), UI_TYPES[path.suffix])

    def send_json(self, data: object, status: int = 200) -> None:
        self.send(status, json.dumps(data).encode())

    def run_name(self) -> str:
        return unquote(self.path.removeprefix("/api/runs/"))

    def send_file(self) -> None:
        """/files/<run>/<tool folder>/<file>: a page or the original, as saved in the run."""
        run, tool, name = unquote(self.path.removeprefix("/files/")).split("/")
        path = runs.find(run) / Path(tool).name / Path(name).name
        if not path.is_file():
            raise FileNotFoundError(name)
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send(200, path.read_bytes(), kind)

    def send_sample(self) -> None:
        """/samples/<name>: an original sample, for the viewer. Only samples and examples are served."""
        path = find_sample(unquote(self.path.removeprefix("/samples/")))
        kind = (
            SAMPLE_TYPES.get(path.suffix.lower())
            or mimetypes.guess_type(path.name)[0]
            or "application/octet-stream"
        )
        self.send(200, path.read_bytes(), kind)

    def do_GET(self) -> None:
        try:
            if self.path == "/":
                self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path.startswith(("/ui/", "/views/")):
                self.send_static()
            elif self.path == "/api/status":
                self.send_json(
                    {"keys": keys_status(), "samples": sample_names(), "prompts": prompt_options(),
                     "defaults": Settings().model_dump(mode="json")}
                )
            elif self.path == "/api/runs":
                self.send_json([s.model_dump(mode="json") for s in runs.all_runs()])
            elif self.path == "/api/prompts":
                self.send_json(prompt_texts())
            elif self.path == "/api/archive":
                self.send_json([s.model_dump(mode="json") for s in runs.archived_runs()])
            elif self.path == "/api/archived-samples":  # files taken off the list, with no run to show
                self.send_json(archived_sample_names())
            elif self.path == "/api/sets":
                self.send_json([{"name": n, "files": batch.read_set(n)} for n in batch.set_names()])
            elif self.path == "/api/batches":
                self.send_json(
                    [
                        (b := batch.read_batch(i)) | {"files": list(b["files"])}
                        for i in batch.batch_ids()
                    ]
                )
            elif self.path.startswith("/api/digest"):
                q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
                if "run" in q:
                    text = digest.run_digest(q["run"])
                elif "file" in q:
                    text = digest.file_digest(q["batch"], q["file"])
                else:
                    text = digest.set_digest(q["set"], batch.read_set(q["set"]))
                self.send_json({"text": text})
            elif self.path.startswith("/api/logs"):
                ids = parse_qs(urlparse(self.path).query).get("ids", [""])[0].split(",")
                self.send_json(batch.read_log([i for i in ids if i]))
            elif self.path.startswith("/api/stable/"):
                bid, _, file = unquote(self.path.removeprefix("/api/stable/")).partition("/")
                self.send_json(batch.stable(bid, file))
            elif self.path.startswith("/api/batches/"):
                self.send_json(batch.info(unquote(self.path.removeprefix("/api/batches/"))))
            elif self.path.startswith("/files/"):
                self.send_file()
            elif self.path.startswith("/samples/"):
                self.send_sample()
            elif self.path.startswith("/api/runs/"):
                self.send_json(run_info(runs.find(self.run_name())))
            elif self.path.startswith("/api/play/"):  # the play view: see play_api.py
                self.send_json(play_api.get(self.path))
            else:
                self.send_json({"error": "not found"}, 404)
        except (FileNotFoundError, ValueError) as e:
            self.send_json({"error": str(e)}, 404)

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > UPLOAD_LIMIT:
                raise ValueError("that file is too big (over 30 MB)")
            data = self.rfile.read(length)
            if self.path == "/api/runs":
                self.send_json({"run": start_run(json.loads(data or b"{}"))})
            elif self.path.startswith("/api/samples/") and self.path.endswith("/archive"):
                name = Path(
                    unquote(self.path.removeprefix("/api/samples/").removesuffix("/archive"))
                ).name
                if not (SAMPLES / name).is_file() and not (EXAMPLES / name).is_file():
                    raise FileNotFoundError(f"no sample called {name!r} to archive")
                if (SAMPLES / name).is_file():  # an upload moves out of the way
                    ARCHIVED_SAMPLES.mkdir(parents=True, exist_ok=True)
                    os.replace(SAMPLES / name, ARCHIVED_SAMPLES / name)
                if (EXAMPLES / name).is_file():  # an example stays in examples/, but is hidden
                    HIDDEN.parent.mkdir(parents=True, exist_ok=True)
                    HIDDEN.write_text(json.dumps(sorted(hidden_samples() | {name})))
                self.send_json({"archived": name})
            elif self.path.startswith("/api/archive/") and self.path.endswith("/restore"):
                name = unquote(self.path.removeprefix("/api/archive/").removesuffix("/restore"))
                runs.restore(runs.find(name, runs.ARCHIVE))
                self.send_json({"restored": name})
            elif self.path.startswith("/api/archived-samples/") and self.path.endswith("/restore"):
                name = Path(unquote(self.path.removeprefix("/api/archived-samples/").removesuffix("/restore"))).name
                if name not in archived_sample_names():
                    raise FileNotFoundError(f"no archived file called {name!r}")
                if (SAMPLES / name).exists():
                    raise FileExistsError(f"a file called {name!r} is already on the list")
                SAMPLES.mkdir(parents=True, exist_ok=True)
                os.replace(ARCHIVED_SAMPLES / name, SAMPLES / name)
                for s in runs.archived_runs():  # the runs archived with the file come back too
                    if Path(s.sample).name == name:
                        runs.restore(runs.find(s.run, runs.ARCHIVE))
                self.send_json({"restored": name})
            elif self.path.startswith("/api/runs/") and self.path.endswith("/cancel"):
                name = unquote(self.path.removeprefix("/api/runs/").removesuffix("/cancel"))
                self.send_json({"cancelling": runs.request_cancel(name)})
            elif self.path.startswith("/api/runs/") and self.path.endswith("/archive"):
                name = unquote(self.path.removeprefix("/api/runs/").removesuffix("/archive"))
                runs.archive(runs.find(name))
                self.send_json({"archived": name})
            elif self.path.startswith("/api/prompts/"):
                # /api/prompts/<tool>/<section> makes a variant; /api/prompts/<tool>/<section>/<ref> changes one
                rest = [unquote(x) for x in self.path.removeprefix("/api/prompts/").split("/")]
                if (
                    len(rest) < 2
                    or rest[0] not in PROMPT_TOOLS
                    or rest[1] not in prompts.sections_for(rest[0])
                ):
                    raise ValueError("no such prompt")
                tool, section, body = rest[0], rest[1], json.loads(data or b"{}")
                if len(rest) == 2:
                    vid = prompts.create(
                        tool, section, body["name"], body.get("text", ""), body.get("notes", "")
                    )
                    self.send_json({"created": vid})
                elif len(rest) == 3:
                    prompts.update(
                        tool,
                        section,
                        rest[2],
                        text=body.get("text"),
                        notes=body.get("notes"),
                        name=body.get("name"),
                    )
                    self.send_json({"saved": rest[2]})
                else:
                    raise ValueError("no such prompt")
            elif self.path == "/api/sweep":
                self.send_json(sweep.sweep())
            elif self.path.startswith("/api/sets/"):
                name = unquote(self.path.removeprefix("/api/sets/"))
                batch.write_set(name, json.loads(data or b"{}").get("files", []))
                self.send_json({"saved": name.strip()})
            elif self.path == "/api/batches":
                self.send_json({"batch": start_batch(json.loads(data or b"{}"))})
            elif self.path == "/api/samples":
                name = save_upload(unquote(self.headers.get("X-Filename", "")), data)
                self.send_json({"sample": name})
            elif self.path.startswith("/api/play/"):  # the play view: see play_api.py
                self.send_json(play_api.post(self.path, json.loads(data or b"{}")))
            else:
                self.send_json({"error": "not found"}, 404)
        except (
            ValueError,
            KeyError,
            FileNotFoundError,
            FileExistsError,
            json.JSONDecodeError,
        ) as e:  # a pydantic ValidationError is a ValueError
            self.send_json({"error": str(e)}, 400)

    def do_DELETE(self) -> None:
        try:
            if self.path == "/api/archive":  # delete every archived run and file for good
                for s in runs.archived_runs():
                    runs.delete(runs.find(s.run, runs.ARCHIVE))
                for name in archived_sample_names():
                    (ARCHIVED_SAMPLES / name).unlink()
                self.send_json({"deleted": "all archived"})
            elif self.path.startswith("/api/archived-samples/"):
                name = Path(unquote(self.path.removeprefix("/api/archived-samples/"))).name
                if name not in archived_sample_names():
                    raise FileNotFoundError(f"no archived file called {name!r}")
                (ARCHIVED_SAMPLES / name).unlink()
                self.send_json({"deleted": name})
            elif self.path.startswith("/api/prompts/"):  # /api/prompts/<tool>/<section>/<ref> takes a variant off the list
                rest = [unquote(x) for x in self.path.removeprefix("/api/prompts/").split("/")]
                if len(rest) != 3 or rest[0] not in PROMPT_TOOLS or rest[1] not in prompts.sections_for(rest[0]):
                    raise FileNotFoundError("no such prompt")
                prompts.remove(rest[0], rest[1], rest[2])
                self.send_json({"removed": rest[2]})
            elif self.path.startswith("/api/archive/"):
                name = unquote(self.path.removeprefix("/api/archive/"))
                runs.delete(runs.find(name, runs.ARCHIVE))
                self.send_json({"deleted": name})
            elif self.path.startswith("/api/sets/"):
                name = unquote(self.path.removeprefix("/api/sets/"))
                batch.delete_set(name)
                self.send_json({"deleted": name})
            else:
                runs.delete(runs.find(self.run_name()))
                self.send_json({"deleted": self.run_name()})
        except FileNotFoundError as e:
            self.send_json({"error": str(e)}, 404)

    def log_message(self, format: str, *args: object) -> None:
        pass  # keep the terminal quiet


def serve(port: int = 8765) -> None:
    for name in runs.close_stale():  # runs a stopped server left marked running
        print(f"closed a run the studio stopped during: {name}")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"studio: http://127.0.0.1:{port}   (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
