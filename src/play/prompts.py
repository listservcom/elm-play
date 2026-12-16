"""Prompts: a base you keep stable, plus add-ons you try on top of it.

    prompts/<step>/base/<name>.md      the stable part
    prompts/<step>/addons/<name>.md    small pieces to try, added after the base in the order chosen

The prompt sent to the model is the base, then each add-on, separated by a blank line.
When a combination works, save it as a new base and start trying add-ons on that.
"""

import re
from pathlib import Path

PROMPTS = Path("prompts")


def names(step: str, part: str, root: Path = PROMPTS) -> list[str]:
    """The bases or add-ons there are for a step. part is 'base' or 'addons'."""
    return sorted(p.stem for p in (root / step / part).glob("*.md"))


def read(step: str, part: str, name: str, root: Path = PROMPTS) -> str:
    path = root / step / part / f"{name}.md"
    if not path.exists():
        have = ", ".join(names(step, part, root)) or "none"
        raise FileNotFoundError(f"no {part} called {name!r} for {step} (there is: {have})")
    return path.read_text().strip()


def compose(step: str, base: str, addons: list[str], root: Path = PROMPTS) -> str:
    """The whole prompt: the base, then each add-on."""
    parts = [read(step, "base", base, root)] + [read(step, "addons", a, root) for a in addons]
    return "\n\n".join(parts) + "\n"


def write(step: str, part: str, name: str, text: str, root: Path = PROMPTS) -> Path:
    """Save new text for a base or add-on that already exists. Names are never made up here."""
    if name not in names(step, part, root):
        raise FileNotFoundError(f"no {part} called {name!r} for {step}")
    path = root / step / part / f"{name}.md"
    path.write_text(text.strip() + "\n")
    return path


def save_base(step: str, name: str, text: str, root: Path = PROMPTS) -> Path:
    """Save text as a new base. Refuses to overwrite one that exists."""
    path = root / step / "base" / f"{name}.md"
    if path.exists():
        raise FileExistsError(f"there is already a base called {name!r}")
    path.write_text(text)
    return path


# Versions: a named copy of every base (or every add-on) for a step. Runs always read the live files,
# so choosing a version copies its files over the live ones. Saving copies the live files into a new version.
#
#     prompts/<step>/versions/<part>/<name>/<prompt>.md
#     prompts/<step>/versions/<part>/_current      the name of the version in use

VERSION_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,39}")


def _vdir(step: str, part: str, root: Path) -> Path:
    return root / step / "versions" / part


def versions(step: str, part: str, root: Path = PROMPTS) -> list[str]:
    d = _vdir(step, part, root)
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []


def current(step: str, part: str, root: Path = PROMPTS) -> str | None:
    path = _vdir(step, part, root) / "_current"
    if not path.exists():
        return None
    name = path.read_text().strip()
    return name if name in versions(step, part, root) else None


def _set_current(step: str, part: str, name: str, root: Path) -> None:
    (_vdir(step, part, root) / "_current").write_text(name + "\n")


def save_version(step: str, part: str, name: str, root: Path = PROMPTS) -> None:
    """Copy the live files of a part into a new version, and make it the current one."""
    name = name.strip()
    if not VERSION_NAME.fullmatch(name):
        raise ValueError(
            "a version name is 1 to 40 letters, numbers, spaces, dots, dashes or underscores"
        )
    if name.casefold() in {v.casefold() for v in versions(step, part, root)}:
        raise FileExistsError(f"there is already a version called {name!r}")
    stems = names(step, part, root)
    if not stems:
        raise FileNotFoundError(f"there are no {part} prompts to save for {step}")
    target = _vdir(step, part, root) / name
    target.mkdir(parents=True)
    for stem in stems:
        (target / f"{stem}.md").write_text((root / step / part / f"{stem}.md").read_text())
    _set_current(step, part, name, root)


def save_current(step: str, part: str, root: Path = PROMPTS) -> None:
    """Copy the live files over the selected version, so that version holds what is on the page."""
    name = current(step, part, root)
    if name is None:
        raise FileNotFoundError(f"no version is selected for {step} {part}: save as a new version")
    target = _vdir(step, part, root) / name
    for stem in names(step, part, root):
        (target / f"{stem}.md").write_text((root / step / part / f"{stem}.md").read_text())


def ensure_versions(root: Path = PROMPTS) -> None:
    """Every base and add-on set has a version. The live files become v1 the first time."""
    for step in ("transcribe", "extract"):
        for part in ("base", "addons"):
            if names(step, part, root) and not versions(step, part, root):
                save_version(step, part, "v1", root)


def use_version(step: str, part: str, name: str, root: Path = PROMPTS) -> None:
    """Copy a version over the live files, so the next run uses it."""
    if name not in versions(step, part, root):
        raise FileNotFoundError(f"no version called {name!r} for {step} {part}")
    for path in (_vdir(step, part, root) / name).glob("*.md"):
        (root / step / part / path.name).write_text(path.read_text())
    _set_current(step, part, name, root)
