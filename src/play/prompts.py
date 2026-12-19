"""Prompts: named sections for each tool, each holding variants (one prompt text each).

    prompts/<tool>/<section>/index.json    id -> {name, file, notes, created_at, updated_at}
    prompts/<tool>/<section>/<name>.md     the text the model reads

A variant has a stable id, which references use, and a name, unique within its section, which people and
file names use. Renaming changes the name and the file, never the id. Old versions from before this layout
live under prompts/<tool>/_archive/ and are not read. See docs/play.md (Prompts).
"""

import json
import logging
import re
import secrets
from datetime import UTC, datetime
from pathlib import Path

PROMPTS = Path("prompts")
log = logging.getLogger("play.prompts")


def _root(root: Path | None) -> Path:
    """The folder to read: the given one, else PROMPTS as it is now (so a test can point it elsewhere)."""
    return PROMPTS if root is None else root
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,59}")
TOOLS = ("transcribe", "extract")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dir(tool: str, section: str, root: Path) -> Path:
    root = _root(root)
    return root / tool / section


# The sections a step may have, in order. A section is a unique name, not a type.
# Every tool has base and addon for now; a tool can get its own list in TOOL_SECTIONS later.
DEFAULT_SECTIONS = ("base", "addon")
TOOL_SECTIONS: dict[str, tuple[str, ...]] = {}


def sections_for(tool: str) -> tuple[str, ...]:
    """The sections a step may use, in order."""
    return TOOL_SECTIONS.get(tool, DEFAULT_SECTIONS)


def folders(tool: str, root: Path | None = None) -> list[str]:
    """The section folders on disk for a tool: folders with an index. Folders starting with _ are not sections."""
    root = _root(root)
    d = root / tool
    if not d.is_dir():
        return []
    return sorted(
        p.name
        for p in d.iterdir()
        if p.is_dir() and not p.name.startswith("_") and (p / "index.json").exists()
    )


def index(tool: str, section: str, root: Path | None = None) -> dict[str, dict]:
    """The section's variants by id. The .md files are the source of truth: see _sync."""
    root = _root(root)
    path = _dir(tool, section, root) / "index.json"
    idx = json.loads(path.read_text()) if path.exists() else {}
    return _sync(tool, section, idx, root)


def _sync(tool: str, section: str, idx: dict, root: Path) -> dict:
    """Make the index match the folder. A .md with no entry gets one: a new id, its file name as the name, and
    its modification time as created_at, set once (so the oldest base stays the oldest). An entry whose file is
    gone is dropped, with a warning, rather than failing. Nothing else in the index changes."""
    d = _dir(tool, section, root)
    if not d.is_dir():
        return idx
    changed = False
    on_disk = {path.name: path for path in d.glob("*.md")}
    for vid in list(idx):
        if idx[vid]["file"] not in on_disk:
            log.warning("%s/%s: %s (%s) has no file %s, so it is dropped from the index",
                        tool, section, idx[vid]["name"], vid, idx[vid]["file"])
            del idx[vid]
            changed = True
    listed = {e["file"] for e in idx.values()}
    for file, path in sorted(on_disk.items()):
        if file in listed:
            continue
        try:
            name = _check_name(path.stem)
        except ValueError:
            log.warning("%s/%s: %s has a name that can't be used, so it is not read", tool, section, file)
            continue
        if any(e["name"].casefold() == name.casefold() for e in idx.values()):
            log.warning("%s/%s: %s has the same name as another variant, so it is not read", tool, section, file)
            continue
        stamp = datetime.fromtimestamp(path.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        idx[_new_id(idx)] = {"name": name, "file": file, "notes": "", "created_at": stamp, "updated_at": stamp}
        changed = True
    if changed:
        _save_index(tool, section, idx, root)
    return idx


def _save_index(tool: str, section: str, data: dict, root: Path) -> None:
    root = _root(root)
    d = _dir(tool, section, root)
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def default_base(tool: str, root: Path | None = None) -> str:
    """The base a run uses when its settings name none: the oldest base the folder has.
    No name is fixed in the code, so whatever prompts/<tool>/base/ holds is what runs. "" when empty."""
    root = _root(root)
    idx = index(tool, "base", root)
    if not idx:
        return ""
    return min(idx.values(), key=lambda e: (e.get("created_at", ""), e["name"].casefold()))["name"]


def variants(tool: str, section: str, root: Path | None = None) -> list[dict]:
    """Every variant in a section, by name, each with its id."""
    root = _root(root)
    return [
        {"id": vid, **entry}
        for vid, entry in sorted(
            index(tool, section, root).items(), key=lambda kv: kv[1]["name"].casefold()
        )
    ]


def find(tool: str, section: str, ref: str, root: Path | None = None) -> tuple[str, dict]:
    """A variant by its id, or by its name."""
    root = _root(root)
    idx = index(tool, section, root)
    if ref in idx:
        return ref, idx[ref]
    for vid, entry in idx.items():
        if entry["name"] == ref:
            return vid, entry
    have = ", ".join(sorted(e["name"] for e in idx.values())) or "none"
    raise FileNotFoundError(f"no variant {ref!r} in {tool} {section} (there is: {have})")


def read(tool: str, section: str, ref: str, root: Path | None = None) -> str:
    root = _root(root)
    _, entry = find(tool, section, ref, root)
    return (_dir(tool, section, root) / entry["file"]).read_text().strip()


def _check_name(name: str) -> str:
    name = name.strip()
    if not NAME.fullmatch(name):
        raise ValueError("a name is 1 to 60 letters, numbers, spaces, dots, dashes or underscores")
    return name


def _new_id(taken: dict) -> str:
    while True:
        vid = "v_" + secrets.token_hex(3)
        if vid not in taken:
            return vid


def create(
    tool: str, section: str, name: str, text: str, notes: str = "", root: Path | None = None
) -> str:
    """A new variant in a section. Returns its id. Names are unique within the section."""
    root = _root(root)
    name = _check_name(name)
    idx = index(tool, section, root)
    if any(e["name"].casefold() == name.casefold() for e in idx.values()):
        raise FileExistsError(f"there is already a variant called {name!r} in {section}")
    d = _dir(tool, section, root)
    d.mkdir(parents=True, exist_ok=True)
    file = f"{name}.md"
    if (d / file).exists():
        raise FileExistsError(f"there is already a file {file} in {section}")
    (d / file).write_text(text.strip() + "\n")
    vid = _new_id(idx)
    now = _now()
    idx[vid] = {
        "name": name,
        "file": file,
        "notes": notes.strip(),
        "created_at": now,
        "updated_at": now,
    }
    _save_index(tool, section, idx, root)
    return vid


def update(
    tool: str,
    section: str,
    ref: str,
    text: str | None = None,
    notes: str | None = None,
    name: str | None = None,
    root: Path | None = None,
) -> None:
    """Change a variant's text, notes or name. Only what is given changes; updated_at moves when anything does."""
    root = _root(root)
    vid, entry = find(tool, section, ref, root)
    d = _dir(tool, section, root)
    idx = index(tool, section, root)
    changed = False
    if text is not None:
        new = text.strip() + "\n"
        if (d / entry["file"]).read_text() != new:
            (d / entry["file"]).write_text(new)
            changed = True
    if notes is not None and notes.strip() != entry["notes"]:
        entry["notes"] = notes.strip()
        changed = True
    if name is not None and name.strip() != entry["name"]:
        new_name = _check_name(name)
        clash = [
            e for v, e in idx.items() if v != vid and e["name"].casefold() == new_name.casefold()
        ]
        if clash:
            raise FileExistsError(f"there is already a variant called {new_name!r} in {section}")
        new_file = f"{new_name}.md"
        if (d / new_file).exists() and new_file != entry["file"]:
            raise FileExistsError(f"there is already a file {new_file} in {section}")
        (d / entry["file"]).rename(d / new_file)
        entry["name"], entry["file"] = new_name, new_file
        changed = True
    if changed:
        entry["updated_at"] = _now()
        idx[vid] = entry
        _save_index(tool, section, idx, root)


def remove(tool: str, section: str, ref: str, root: Path | None = None) -> None:
    """Take a variant off the list. Its file moves to _archive/ with its id, so nothing is lost."""
    root = _root(root)
    vid, entry = find(tool, section, ref, root)
    d = _dir(tool, section, root)
    idx = index(tool, section, root)
    archive = d / "_archive"
    archive.mkdir(parents=True, exist_ok=True)
    (d / entry["file"]).rename(archive / f"{vid}-{entry['file']}")
    del idx[vid]
    _save_index(tool, section, idx, root)


def compose(tool: str, base: str, addon: str | None, root: Path | None = None) -> str:
    """The whole prompt for the steps that ask a model: the base, then the add-on if there is one."""
    root = _root(root)
    parts = [read(tool, "base", base, root)] + ([read(tool, "addon", addon, root)] if addon else [])
    return "\n\n".join(parts) + "\n"


def used(tool: str, base: str, addon: str | None, root: Path | None = None) -> dict:
    """What a run records: the id and name of the base and of the add-on it used (None if no add-on)."""
    root = _root(root)

    def ref(section: str, name: str) -> dict:
        vid, entry = find(tool, section, name, root)
        return {"id": vid, "name": entry["name"]}

    return {"base": ref("base", base), "addon": ref("addon", addon) if addon else None}


def record(settings, root: Path | None = None) -> dict:
    """What a run or batch records as prompts_used: the prompt for each tool that asks a model.

    A name that is no longer there records as None, so an old settings file still runs its history.
    """
    root = _root(root)
    out = {}
    for tool in TOOLS:
        s = getattr(settings, tool)
        try:
            out[tool] = used(tool, s.base, s.addon, root)
        except FileNotFoundError:
            out[tool] = None
    return out


def check(tool: str, root: Path | None = None) -> list[str]:
    """Problems in a step's sections: index entries with no file, files with no index entry, and folders
    that are not sections the tool may use."""
    root = _root(root)
    problems = []
    for folder in folders(tool, root):
        if folder not in sections_for(tool):
            problems.append(f"{tool}/{folder} is a folder but not a section of {tool}")
    for section in folders(tool, root):
        d = _dir(tool, section, root)
        raw = d / "index.json"  # as written, before index() brings it into line with the folder
        idx = json.loads(raw.read_text()) if raw.exists() else {}
        listed = {e["file"] for e in idx.values()}
        for vid, e in idx.items():
            if not (d / e["file"]).exists():
                problems.append(
                    f"{tool}/{section}: {e['name']} ({vid}) is in the index but {e['file']} is missing"
                )
        for path in sorted(d.glob("*.md")):
            if path.name not in listed:
                problems.append(f"{tool}/{section}: {path.name} has no index entry")
    return problems


def migrate(root: Path | None = None) -> list[str]:
    """Move the old layout to sections: index each existing section folder, and archive old versions.

    The live files stay where they are. Only the index is new. Safe to run twice.
    """
    root = _root(root)
    done = []
    now = _now()
    for tool in TOOLS:
        tool_dir = root / tool
        if not tool_dir.is_dir():
            continue
        if (tool_dir / "addons").is_dir() and not (tool_dir / "addon").exists():
            (tool_dir / "addons").rename(tool_dir / "addon")
            done.append(f"{tool}: addons renamed to addon")
        for section in sections_for(tool):
            d = tool_dir / section
            if not d.is_dir() or (d / "index.json").exists():
                continue
            idx = {}
            for path in sorted(d.glob("*.md")):
                idx[_new_id(idx)] = {
                    "name": path.stem,
                    "file": path.name,
                    "notes": "",
                    "created_at": now,
                    "updated_at": now,
                }
            _save_index(tool, section, idx, root)
            done.append(f"{tool}/{section}: {len(idx)} variant(s) indexed")
        old = tool_dir / "versions"
        if old.is_dir():
            archive = tool_dir / "_archive"
            archive.mkdir(exist_ok=True)
            old.rename(archive / "versions")
            done.append(f"{tool}: versions moved to _archive/versions")
    return done
