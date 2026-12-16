"""Prompts: a base you keep stable, plus add-ons you try on top of it.

    prompts/<step>/base/<name>.md      the stable part
    prompts/<step>/addons/<name>.md    small pieces to try, added after the base in the order chosen

The prompt sent to the model is the base, then each add-on, separated by a blank line.
When a combination works, save it as a new base and start trying add-ons on that.
"""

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
