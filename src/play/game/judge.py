"""A model judge: asks a model how well each turn's graph meets the needs, and saves its verdicts beside
yours, under the judge's name. The judge is a file pair in games/judges/ (see parts.py).

The judge gets the needs with their right answers, and the graph as sentences and as JSON. It answers
with one JSON object: {"needs": {"service/need": "met" | "half" | "missed"}, "used": [ids], "note": "..."}.
Judging runs in the background; status() says how far it got. A turn already judged is left alone, so
judging again fills in only what is missing.
"""

import json
import threading
from pathlib import Path

from play import runs
from play.ask import ask
from play.game import parts, report, round

_STATUS: dict[tuple[str, str], dict] = {}
_LOCK = threading.Lock()


def question(needs: list[tuple[parts.Service, parts.Need, str]], graph) -> str:
    """What the judge reads: the needs and their answers, then the graph."""
    lines = ["Needs, each with its key and the right answer:"]
    lines += [f"- {s.name}/{n.id}: {n.ask} Right answer: {a}" for s, n, a in needs]
    lines += ["", "The graph, as sentences:"]
    for group in report.sentences(graph):
        lines += [f"- {group['subject']}"] if not group["lines"] else [f"- {group['subject']} · {p} · {o}" for p, o in group["lines"]]
    lines += ["", "The graph, as JSON:", json.dumps(graph.model_dump(mode="json", by_alias=True), ensure_ascii=False)]
    # for each need short of met: what the graph is missing, so the reader sees what to add
    lines += ["", "For each need you mark half or missed, add a short phrase in \"missing\" saying what the answer "
              "is missing, e.g. {\"missing\": {\"<need key>\": \"the date\"}}. Leave out needs marked met."]
    return "\n".join(lines)


def read_answer(answer: str, keys: list[str]) -> tuple[dict, list[str], str, dict]:
    """The judge's marks for the keys asked about (others dropped, a bad mark counts as missed), used ids,
    note, and what each need short of met is missing (only for those needs, only non-empty text)."""
    data = json.loads(answer)
    marks = data.get("needs") or {}
    needs = {k: (marks.get(k) if marks.get(k) in round.MARKS else "missed") for k in keys}
    used = [str(x) for x in data.get("used") or []]
    given = data.get("missing") or {}
    missing = {k: str(given[k]).strip() for k in keys
               if needs[k] != "met" and isinstance(given, dict) and str(given.get(k) or "").strip()}
    return needs, used, str(data.get("note") or ""), missing


def judge_turn(round_id: str, t: dict, j: parts.Judge, g: parts.Game, ask_fn=ask,
               rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> str:
    """Judge one turn and save the verdict. Returns an error, or "" when it went well."""
    needs = parts.needs_for(g, t["sample"], games)
    keys = [f"{s.name}/{n.id}" for s, n, _ in needs]
    if not keys:
        return ""
    try:
        graph = runs.graph_of(runs.find(t["run"]))
    except FileNotFoundError:
        graph = None
    if graph is None:  # nothing came back: every need is missed, with no call
        round.save_verdict(round_id, t["player"], t["run"], dict.fromkeys(keys, "missed"),
                           "no graph came back", j.name, rounds, used=[])
        return ""
    call = ask_fn(j.model, j.prompt, question(needs, graph), j.reasoning, [], json=True, temperature=j.temperature)
    if call.error:
        return call.error.splitlines()[0]
    try:
        marks, used, note, missing = read_answer(call.answer, keys)
    except (json.JSONDecodeError, AttributeError) as e:
        return f"the judge's answer was not JSON: {e}"
    sent = {"model": call.model, "reasoning": call.reasoning, "temperature": call.request.get("temperature"),
            "asked_temperature": j.temperature, "input_tokens": call.input_tokens,
            "output_tokens": call.output_tokens, "seconds": call.seconds}
    round.save_verdict(round_id, t["player"], t["run"], marks, note, j.name, rounds, used=used, missing=missing, call=sent)
    return ""


def start(round_id: str, judge_name: str, ask_fn=ask, rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> dict:
    """Judge every finished turn of a round not yet judged by this judge, in the background."""
    j = parts.judge(judge_name, games)
    if not j.prompt:
        raise ValueError(f"judge {judge_name} has no prompt: add games/judges/{judge_name}.md")
    if round.running(round_id, rounds):
        raise ValueError("the round is still playing: judge it when it's done")
    data = round.read(round_id, rounds)
    g = parts.game(data["game"], games)
    done = round.verdicts(round_id, judge_name, rounds)
    counted = {s for s in data["samples"] if parts.needs_for(g, s, games)}  # a sample with no needs is not judged
    todo = [t for t in round.turns(round_id, rounds) if t["sample"] in counted and (t["player"], t["run"]) not in done]
    key = (round_id, judge_name)
    with _LOCK:
        if _STATUS.get(key, {}).get("running"):
            raise ValueError("this judge is already judging this round")
        _STATUS[key] = {"running": True, "done": 0, "total": len(todo), "errors": []}

    def work() -> None:
        for t in todo:
            error = judge_turn(round_id, t, j, g, ask_fn, rounds, games)
            with _LOCK:
                _STATUS[key]["done"] += 1
                if error:
                    _STATUS[key]["errors"].append(f"{t['sample']} try {t['n']}: {error}")
        with _LOCK:
            _STATUS[key]["running"] = False

    threading.Thread(target=work, daemon=True).start()
    return status(round_id, judge_name)


def status(round_id: str, judge_name: str) -> dict:
    """How far judging got: running, done of total, and any errors. Empty when it never started here."""
    with _LOCK:
        s = _STATUS.get((round_id, judge_name))
        return dict(s, errors=list(s["errors"])) if s else {}
