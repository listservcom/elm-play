"""Prompts: named sections for each tool, each holding variants (one prompt text each).

    prompts/<tool>/<section>/index.json    id -> {name, file, notes, created_at, updated_at}
    prompts/<tool>/<section>/<name>.md     the text the model reads

A variant has a stable id, which references use, and a name, unique within its section, which people and
file names use. Renaming changes the name and the file, never the id. Old versions from before this layout
live under prompts/<tool>/_archive/ and are not read. See docs/play.md (Prompts).
"""

import json
import re
import secrets
from datetime import UTC, datetime
from pathlib import Path

PROMPTS = Path("prompts")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,59}")
TOOLS = ("transcribe", "extract")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dir(tool: str, section: str, root: Path) -> Path:
    return root / tool / section


# The sections a step may have, in order. A section is a unique name, not a type.
# Every tool has base and addon for now; a tool can get its own list in TOOL_SECTIONS later.
DEFAULT_SECTIONS = ("base", "addon")
TOOL_SECTIONS: dict[str, tuple[str, ...]] = {}


def sections_for(tool: str) -> tuple[str, ...]:
    """The sections a step may use, in order."""
    return TOOL_SECTIONS.get(tool, DEFAULT_SECTIONS)


def folders(tool: str, root: Path = PROMPTS) -> list[str]:
    """The section folders on disk for a tool: folders with an index. Folders starting with _ are not sections."""
    d = root / tool
    if not d.is_dir():
        return []
    return sorted(
        p.name
        for p in d.iterdir()
        if p.is_dir() and not p.name.startswith("_") and (p / "index.json").exists()
    )


def index(tool: str, section: str, root: Path = PROMPTS) -> dict[str, dict]:
    path = _dir(tool, section, root) / "index.json"
    return json.loads(path.read_text()) if path.exists() else {}


def _save_index(tool: str, section: str, data: dict, root: Path) -> None:
    d = _dir(tool, section, root)
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def default_base(tool: str, root: Path = PROMPTS) -> str:
    """The base a run uses when its settings name none: the oldest base the folder has.
    No name is fixed in the code, so whatever prompts/<tool>/base/ holds is what runs. "" when empty."""
    idx = index(tool, "base", root)
    if not idx:
        return ""
    return min(idx.values(), key=lambda e: (e.get("created_at", ""), e["name"].casefold()))["name"]


def variants(tool: str, section: str, root: Path = PROMPTS) -> list[dict]:
    """Every variant in a section, by name, each with its id."""
    return [
        {"id": vid, **entry}
        for vid, entry in sorted(
            index(tool, section, root).items(), key=lambda kv: kv[1]["name"].casefold()
        )
    ]


def find(tool: str, section: str, ref: str, root: Path = PROMPTS) -> tuple[str, dict]:
    """A variant by its id, or by its name."""
    idx = index(tool, section, root)
    if ref in idx:
        return ref, idx[ref]
    for vid, entry in idx.items():
        if entry["name"] == ref:
            return vid, entry
    have = ", ".join(sorted(e["name"] for e in idx.values())) or "none"
    raise FileNotFoundError(f"no variant {ref!r} in {tool} {section} (there is: {have})")


def read(tool: str, section: str, ref: str, root: Path = PROMPTS) -> str:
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
    tool: str, section: str, name: str, text: str, notes: str = "", root: Path = PROMPTS
) -> str:
    """A new variant in a section. Returns its id. Names are unique within the section."""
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
    root: Path = PROMPTS,
) -> None:
    """Change a variant's text, notes or name. Only what is given changes; updated_at moves when anything does."""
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


def remove(tool: str, section: str, ref: str, root: Path = PROMPTS) -> None:
    """Take a variant off the list. Its file moves to _archive/ with its id, so nothing is lost."""
    vid, entry = find(tool, section, ref, root)
    d = _dir(tool, section, root)
    idx = index(tool, section, root)
    archive = d / "_archive"
    archive.mkdir(parents=True, exist_ok=True)
    (d / entry["file"]).rename(archive / f"{vid}-{entry['file']}")
    del idx[vid]
    _save_index(tool, section, idx, root)


def compose(tool: str, base: str, addon: str | None, root: Path = PROMPTS) -> str:
    """The whole prompt for the steps that ask a model: the base, then the add-on if there is one."""
    parts = [read(tool, "base", base, root)] + ([read(tool, "addon", addon, root)] if addon else [])
    return "\n\n".join(parts) + "\n"


def used(tool: str, base: str, addon: str | None, root: Path = PROMPTS) -> dict:
    """What a run records: the id and name of the base and of the add-on it used (None if no add-on)."""

    def ref(section: str, name: str) -> dict:
        vid, entry = find(tool, section, name, root)
        return {"id": vid, "name": entry["name"]}

    return {"base": ref("base", base), "addon": ref("addon", addon) if addon else None}


def record(settings, root: Path = PROMPTS) -> dict:
    """What a run or batch records as prompts_used: the prompt for each tool that asks a model.

    A name that is no longer there records as None, so an old settings file still runs its history.
    """
    out = {}
    for tool in TOOLS:
        s = getattr(settings, tool)
        try:
            out[tool] = used(tool, s.base, s.addon, root)
        except FileNotFoundError:
            out[tool] = None
    return out


def check(tool: str, root: Path = PROMPTS) -> list[str]:
    """Problems in a step's sections: index entries with no file, files with no index entry, and folders
    that are not sections the tool may use."""
    problems = []
    for folder in folders(tool, root):
        if folder not in sections_for(tool):
            problems.append(f"{tool}/{folder} is a folder but not a section of {tool}")
    for section in folders(tool, root):
        d = _dir(tool, section, root)
        idx = index(tool, section, root)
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


def migrate(root: Path = PROMPTS) -> list[str]:
    """Move the old layout to sections: index each existing section folder, and archive old versions.

    The live files stay where they are. Only the index is new. Safe to run twice.
    """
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
