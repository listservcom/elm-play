"""The play view's routes, under /api/play/. The server hands these paths here.

    GET  /api/play/games                    the games: name and goal
    GET  /api/play/games/<game>             a game with its services, players, answer keys and rounds
    POST /api/play/games/<game>/round       play a round: {"round": id}
    GET  /api/play/rounds/<id>              a round: its turns (with sentences), verdicts and tally
    POST /api/play/rounds/<id>/verdict      save a verdict: {player, run, needs, note}
    GET  /api/play/rounds/<id>/report       the round's report.md, written fresh
    POST /api/play/answers/<sample>         save a sample's answer key
"""

from urllib.parse import unquote

from play import runs
from play.game import parts, report, round


def _split(path: str) -> list[str]:
    return [unquote(p) for p in path.removeprefix("/api/play/").strip("/").split("/")]


def get(path: str) -> object:
    p = _split(path)
    if p == ["games"]:
        return [{"name": n, "goal": parts.game(n).goal} for n in parts.game_names()]
    if len(p) == 2 and p[0] == "games":
        return game(p[1])
    if len(p) == 2 and p[0] == "rounds":
        return round_view(p[1])
    if len(p) == 3 and p[0] == "rounds" and p[2] == "report":
        return {"text": report.write(p[1])}
    raise FileNotFoundError(f"no such page: {path}")


def post(path: str, body: dict) -> object:
    from play.studio import server  # here, not at the top: the server imports this file

    p = _split(path)
    if len(p) == 3 and p[0] == "games" and p[2] == "round":
        return {"round": round.start(p[1], server.find_sample, server.ASK)}
    if len(p) == 3 and p[0] == "rounds" and p[2] == "verdict":
        round.save_verdict(p[1], body["player"], body["run"], body.get("needs", {}), body.get("note", ""))
        return {"saved": True}
    if len(p) == 2 and p[0] == "answers":
        parts.save_answers(p[1], body.get("answers", {}))
        return {"saved": True}
    raise FileNotFoundError(f"no such page: {path}")


def game(name: str) -> dict:
    g = parts.game(name)
    services = {s: parts.service(s).model_dump() for s in g.services}
    players = {p: parts.player(p).model_dump(mode="json") for p in g.players}
    mine = [r for r in round.round_ids() if round.read(r).get("game") == name]
    return {
        "game": g.model_dump(),
        "services": services,
        "players": players,
        "answers": {s: parts.answers(s) for s in g.samples},
        "rounds": mine,
    }


def round_view(round_id: str) -> dict:
    data = round.read(round_id)
    marks = round.verdicts(round_id)
    turns = []
    for t in round.turns(round_id):
        graph = None
        if not t.get("running"):
            try:
                graph = runs.graph_of(runs.find(t["run"]))
            except FileNotFoundError:
                pass
        turns.append(t | {
            "sentences": report.sentences(graph) if graph else [],
            "graph": graph.model_dump(mode="json", by_alias=True) if graph else None,
            "verdict": marks.get((t["player"], t["run"])),
        })
    return {"round": data, "running": round.running(round_id), "planned": round.planned(round_id),
            "turns": turns, "tally": report.tally(round_id)}
