"""The command line.

    play run SAMPLE                  read the sample and graph it
    play prompt                      show the prompt that would be sent
    play prompt --save-as-base NAME  keep the base + add-ons you chose as a new base

Settings (for both): --model, --reasoning, --base, --addon (repeat for several).
"""

import argparse
import sys
from pathlib import Path

from play import prompts
from play.settings import Settings
from play.steps.extract import extract
from play.steps.read import read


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


def run(args: argparse.Namespace) -> int:
    settings = settings_from(args)
    done = extract(read(Path(args.sample)), settings)
    call = done.call
    print(
        f"# {settings.model}, reasoning {settings.reasoning}, base {settings.base}"
        + (f" + {', '.join(settings.addons)}" if settings.addons else "")
    )
    if done.error:
        print(f"\nerror: {done.error}")
        if call.answer:
            print(f"\nthe answer was:\n{call.answer}")
        return 1
    assert done.graph is not None
    print(done.graph.show(args.view))
    for p in done.graph.problems():
        print(f"problem: {p}")
    if extras := done.graph.extras():
        print(f"extras (the model added these): {', '.join(extras)}")
    print(f"# {call.seconds}s, {call.input_tokens} tokens in, {call.output_tokens} out")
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

    p = commands.add_parser("run", help="read a sample and graph it")
    p.add_argument("sample")
    p.add_argument("--view", choices=["compact", "full"], default="compact")
    add_settings(p)
    p.set_defaults(go=run)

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
