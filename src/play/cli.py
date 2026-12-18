"""The command line.

    play run SAMPLE                  run the steps on a sample; saves the run in work/runs/
    play runs [WORD]                 list runs, newest first; WORD keeps only runs that mention it
    play show RUN                    show a run's graph again (RUN is a folder name, or 'last')
    play delete RUN ...              delete runs
    play delete --all                delete every run and start fresh
    play studio                      look at runs in your browser
    play prompt                      show the prompt that would be sent
    play prompt --save-as-base NAME  keep the base + add-ons you chose as a new base

Settings for extract (run and prompt): --model, --reasoning, --base, --addon (one),
    --no-images (don't send pages along with the text).
Settings for the other steps: --longest-side, --compression (compress); --transcribe-model,
    --transcribe-reasoning, --transcribe-base, --transcribe-addon (transcribe).
    play prompt --tool transcribe shows or saves the transcribe prompt.
Views (for run and show): --view compact (short keys, the default) or --view full.
"""

import argparse
import shutil
import sys
from pathlib import Path

from play import prompts, runs
from play.settings import Settings


def settings_from(args: argparse.Namespace) -> Settings:
    """The default settings, with whatever was given on the command line instead."""
    s = Settings()
    if args.longest_side is not None:
        s.compress.longest_side = args.longest_side
    if args.compression is not None:
        s.compress.compression = args.compression
    for tool, prefix in ((s.transcribe, "transcribe_"), (s.extract, "")):
        for name in ("model", "reasoning", "base"):
            if value := getattr(args, prefix + name):
                setattr(tool, name, value)
        if addon := getattr(args, prefix + "addon"):
            tool.addon = addon
    if args.no_images:
        s.extract.images = "never"
    return s


def describe(s: runs.Summary) -> str:
    """One line for a run: what it used and what it found."""
    st = s.settings.extract
    prompt = st.base + (f" + {st.addon}" if st.addon else "")
    pages = f"{s.pages} page{'s' if s.pages != 1 else ''}, " if s.pages else ""
    if s.running:
        found = "running"
    elif s.error:
        found = "ERROR"
    else:
        found = f"{pages}{s.nodes} nodes, {s.edges} edges"
        if s.problems:
            found += f", {len(s.problems)} problems"
        if s.extras:
            found += f", extras: {' '.join(s.extras)}"
    return f"{s.run}  {st.model} {st.reasoning}  {prompt}  →  {found}"


def print_run(folder: Path, view: str) -> None:
    s = runs.Summary.model_validate_json((folder / "summary.json").read_text())
    print(f"# {describe(s)}")
    if s.reused_from:
        print(f"# steps {', '.join(s.reused)} reused from {s.reused_from}")
    graph = runs.graph_of(folder)
    if graph:
        print(graph.show(view))
    for p in s.problems:
        print(f"problem: {p}")
    if s.error:
        print(f"error: {s.error}")
    if s.input_tokens:
        print(f"# {s.seconds}s, {s.input_tokens} tokens in, {s.output_tokens} out")
    print(f"# saved in {folder}")


def run(args: argparse.Namespace) -> int:
    if args.from_run:
        origin = runs.find(args.from_run)
        sample = Path(
            runs.Summary.model_validate_json((origin / "summary.json").read_text()).sample
        )
        start = args.from_step or "extract"
    elif args.sample:
        origin, sample, start = None, Path(args.sample), "read"
    else:
        raise ValueError("give a sample, or --from-run to start from an earlier run")
    folder = runs.run_sample(sample, settings_from(args), origin=origin, start=start)
    print_run(folder, args.view)
    return 1 if (folder / "error.txt").exists() else 0


def list_runs(args: argparse.Namespace) -> int:
    lines = [describe(s) for s in runs.all_runs()]
    if args.word:
        lines = [line for line in lines if args.word.lower() in line.lower()]
    print("\n".join(lines) if lines else "no runs")
    if old := runs.old_runs():
        print(f"({len(old)} older runs can't be shown; play delete --all clears them)")
    return 0


def show(args: argparse.Namespace) -> int:
    print_run(runs.find(args.run), args.view)
    return 0


def delete(args: argparse.Namespace) -> int:
    if args.all:
        count = len(list(runs.RUNS.glob("*/summary.json")))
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
    tool = getattr(settings_from(args), args.tool)
    text = prompts.compose(args.tool, tool.base, tool.addon)
    if args.save_as_base:
        vid = prompts.create(args.tool, "base", args.save_as_base, text)
        print(f"saved base {args.save_as_base} as {vid}")
    else:
        print(text, end="")
    return 0


def play_round(args: argparse.Namespace) -> int:
    """Play a round of a game and wait for it: the turns run in the background, in this process."""
    import time

    from play import batch
    from play.game import report, round
    from play.studio.server import find_sample

    rid = round.start(args.game, find_sample)
    print(f"round {rid} started")
    for batch_id in round.read(rid)["batches"].values():
        while batch.read_batch(batch_id).get("running"):
            time.sleep(2)
    report.write(rid)
    print(f"done: work/rounds/{rid}/report.md")
    return 0


def round_judge(args: argparse.Namespace) -> int:
    """Have a model judge a round (the latest by default), wait for it, and write the report."""
    import time

    from play.game import judge, parts, report, round

    ids = round.round_ids()
    rid = args.round or (ids[0] if ids else None)
    if not rid:
        raise FileNotFoundError("no rounds yet")
    name = args.judge or parts.game(round.read(rid)["game"]).judge
    if not name:
        raise ValueError("the game names no judge: give one with --judge")
    judge.start(rid, name)
    while (s := judge.status(rid, name)).get("running"):
        time.sleep(1)
    for e in s.get("errors", []):
        print(f"error: {e}", file=sys.stderr)
    report.write(rid)
    print(f"judged {s['done']} turns with {name}: work/rounds/{rid}/report.md")
    return 0


def round_report(args: argparse.Namespace) -> int:
    from play.game import report, round

    ids = round.round_ids()
    rid = args.round or (ids[0] if ids else None)
    if not rid:
        raise FileNotFoundError("no rounds yet")
    print(report.write(rid))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="play")
    commands = parser.add_subparsers(dest="command", required=True)

    def add_settings(p: argparse.ArgumentParser) -> None:
        levels = ["none", "low", "medium", "high"]
        p.add_argument("--model")
        p.add_argument("--reasoning", choices=levels)
        p.add_argument("--base", help="a name in prompts/extract/base/")
        p.add_argument("--addon", help="a name in prompts/extract/addon/ (none if left out)")
        p.add_argument("--no-images", action="store_true", help="extract gets text only")
        p.add_argument(
            "--longest-side", type=int, help="compress pages to this many pixels (0: original)"
        )
        p.add_argument(
            "--compression", type=int, help="compress pages by this percent, 0-90 in steps of 5"
        )
        p.add_argument("--transcribe-model")
        p.add_argument("--transcribe-reasoning", choices=levels)
        p.add_argument("--transcribe-base", help="a name in prompts/transcribe/base/")
        p.add_argument("--transcribe-addon", help="a name in prompts/transcribe/addon/")

    def add_view(p: argparse.ArgumentParser) -> None:
        p.add_argument("--view", choices=["compact", "full"], default="compact")

    p = commands.add_parser("run", help="run the steps on a sample and save the run")
    p.add_argument("sample", nargs="?")
    p.add_argument("--from-run", help="start from an earlier run's outputs (a folder name)")
    p.add_argument("--from-step", choices=["compress", "transcribe", "extract"])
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
    p.add_argument("--tool", choices=["extract", "transcribe"], default="extract")
    p.add_argument("--save-as-base", metavar="NAME")
    add_settings(p)
    p.set_defaults(go=prompt)

    p = commands.add_parser("round", help="play a round of a game, and write its report")
    p.add_argument("game", help="a game in games/, like first-look")
    p.set_defaults(go=play_round)

    p = commands.add_parser("judge", help="have a model judge a round (the latest by default)")
    p.add_argument("round", nargs="?")
    p.add_argument("--judge", help="a judge in games/judges/; the game's own by default")
    p.set_defaults(go=round_judge)

    p = commands.add_parser("report", help="write and show a round's report (the latest by default)")
    p.add_argument("round", nargs="?")
    p.set_defaults(go=round_report)

    args = parser.parse_args(argv)
    try:
        return args.go(args)
    except (FileNotFoundError, FileExistsError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
