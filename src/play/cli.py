"""The command line.

    play run SAMPLE                  run the steps on a sample; saves the run in work/runs/
    play runs [WORD]                 list runs, newest first; WORD keeps only runs that mention it
    play show RUN                    show a run's graph again (RUN is a folder name, or 'last')
    play delete RUN ...              delete runs
    play delete --all                delete every run and start fresh
    play studio                      look at runs in your browser
    play prompt                      show the prompt that would be sent
    play prompt --save-as-base NAME  keep the base + add-ons you chose as a new base

Settings (for run and prompt): --model, --reasoning, --base, --addon (repeat for several).
Views (for run and show): --view compact (short keys, the default) or --view full.
"""

import argparse
import shutil
import sys
from pathlib import Path

from play import prompts, runs
from play.settings import Settings


def settings_from(args: argparse.Namespace) -> Settings:
    s = Settings()
    return s.model_copy(
        update={
            "model": args.model or s.model,
            "reasoning": args.reasoning or s.reasoning,
            "base": args.base or s.base,
            "addons": args.addon or s.addons,
        }
    )


def describe(s: runs.Summary) -> str:
    """One line for a run: what it used and what it found."""
    st = s.settings
    prompt = st.base + "".join(f" + {a}" for a in st.addons)
    if s.error:
        found = "ERROR"
    else:
        found = f"{s.nodes} nodes, {s.edges} edges"
        if s.problems:
            found += f", {len(s.problems)} problems"
        if s.extras:
            found += f", extras: {' '.join(s.extras)}"
    return f"{s.run}  {st.model} {st.reasoning}  {prompt}  →  {found}"


def print_run(folder: Path, view: str) -> None:
    s = runs.Summary.model_validate_json((folder / "summary.json").read_text())
    print(f"# {describe(s)}")
    graph = runs.graph_of(folder)
    if graph:
        print(graph.show(view))
    for p in s.problems:
        print(f"problem: {p}")
    if s.error:
        print(f"error: {s.error}")
    if s.input_tokens is not None:
        print(f"# {s.seconds}s, {s.input_tokens} tokens in, {s.output_tokens} out")
    print(f"# saved in {folder}")


def run(args: argparse.Namespace) -> int:
    folder = runs.run_sample(Path(args.sample), settings_from(args))
    print_run(folder, args.view)
    return 1 if (folder / "error.txt").exists() else 0


def list_runs(args: argparse.Namespace) -> int:
    lines = [describe(s) for s in runs.all_runs()]
    if args.word:
        lines = [line for line in lines if args.word.lower() in line.lower()]
    print("\n".join(lines) if lines else "no runs")
    return 0


def show(args: argparse.Namespace) -> int:
    print_run(runs.find(args.run), args.view)
    return 0


def delete(args: argparse.Namespace) -> int:
    if args.all:
        count = len(runs.all_runs())
        if not args.yes and input(f"Delete all {count} runs? [y/N] ").strip().lower() != "y":
            print("nothing deleted")
            return 0
        shutil.rmtree(runs.RUNS, ignore_errors=True)
        print(f"deleted {count} runs")
        return 0
    folders = [runs.find(name) for name in args.runs]  # check them all before deleting any
    for folder in folders:
        runs.delete(folder)
        print(f"deleted {folder.name}")
    return 0


def studio(args: argparse.Namespace) -> int:
    from play.studio.server import serve

    serve(args.port)
    return 0


def prompt(args: argparse.Namespace) -> int:
    s = settings_from(args)
    text = prompts.compose("extract", s.base, s.addons)
    if args.save_as_base:
        print(f"saved {prompts.save_base('extract', args.save_as_base, text)}")
    else:
        print(text, end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="play")
    commands = parser.add_subparsers(dest="command", required=True)

    def add_settings(p: argparse.ArgumentParser) -> None:
        p.add_argument("--model")
        p.add_argument("--reasoning", choices=["none", "low", "medium", "high"])
        p.add_argument("--base", help="a name in prompts/extract/base/")
        p.add_argument("--addon", action="append", help="a name in prompts/extract/addons/")

    def add_view(p: argparse.ArgumentParser) -> None:
        p.add_argument("--view", choices=["compact", "full"], default="compact")

    p = commands.add_parser("run", help="run the steps on a sample and save the run")
    p.add_argument("sample")
    add_settings(p)
    add_view(p)
    p.set_defaults(go=run)

    p = commands.add_parser("runs", help="list runs, newest first")
    p.add_argument("word", nargs="?", help="keep only runs whose line mentions this")
    p.set_defaults(go=list_runs)

    p = commands.add_parser("show", help="show a run again")
    p.add_argument("run", help="a run's folder name, or 'last'")
    add_view(p)
    p.set_defaults(go=show)

    p = commands.add_parser("delete", help="delete runs")
    p.add_argument("runs", nargs="*", help="run folder names, or 'last'")
    p.add_argument("--all", action="store_true", help="delete every run")
    p.add_argument("--yes", action="store_true", help="don't ask before deleting all")
    p.set_defaults(go=delete)

    p = commands.add_parser("studio", help="look at runs in your browser")
    p.add_argument("--port", type=int, default=8765)
    p.set_defaults(go=studio)

    p = commands.add_parser("prompt", help="show the prompt, or save it as a new base")
    p.add_argument("--save-as-base", metavar="NAME")
    add_settings(p)
    p.set_defaults(go=prompt)

    args = parser.parse_args(argv)
    try:
        return args.go(args)
    except (FileNotFoundError, FileExistsError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
