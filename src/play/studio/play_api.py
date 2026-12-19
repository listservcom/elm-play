"""The play view's routes, under /api/play/. The server hands these paths here.

    GET  /api/play/games                    the games: name and goal
    GET  /api/play/library                  what a game can use: services, players, samples; who has played
    POST /api/play/games/<game>             save a game (a new one if the name is free): {game}
    POST /api/play/services/<service>       save a service: {service}
    POST /api/play/players/<player>         save a player that has not played yet: {player}
    POST /api/play/players/<player>/version copy a player to its next version: {"player": new name}
    GET  /api/play/games/<game>             a game with its services, players, answer keys and rounds
    POST /api/play/games/<game>/round       play a round: {"round": id}
    GET  /api/play/rounds/<id>              a round: its turns (with sentences), verdicts and tally
    POST /api/play/rounds/<id>/verdict      save your verdict: {player, run, needs, note}
    POST /api/play/rounds/<id>/judge        have a model judge the round: {judge}
    POST /api/play/rounds/<id>/stop         stop a round: queued turns don't start, running ones stop
    POST /api/play/rounds/<id>/clear        clear a round: its runs, batches, verdicts and report
    GET  /api/play/rounds/<id>/report       the round's report.md, written fresh
    POST /api/play/answers/<sample>         save a sample's answer key
    POST /api/play/judges/<judge>           save a judge's settings, if it has not judged yet: {judge}
    POST /api/play/judges/<judge>/version   copy a judge to its next version: {"judge": new name}
    POST /api/play/judges/<judge>/delete    delete a judge, if it has not judged
    GET  /api/play/games/<game>/learned/<judge>  the need-by-player grid, the findings noticed in that judge's verdicts, and those kept
    POST /api/play/learned/keep             keep a finding in games/learned.md: {text}
    POST /api/play/learned/drop             take a kept finding out: {text}
    POST /api/play/learned/promote          a prompt line for a finding: an add-on and a next player
                                            {finding, line, name, player} -> {addon, player}
"""

from urllib.parse import unquote

from play import runs
from play.game import judge, learned, parts, report, round, score


def _split(path: str) -> list[str]:
    return [unquote(p) for p in path.removeprefix("/api/play/").strip("/").split("/")]


def get(path: str) -> object:
    p = _split(path)
    if p == ["games"]:
        return [{"name": n, "goal": parts.game(n).goal} for n in parts.game_names()]
    if p == ["library"]:
        from play.studio import server  # here, not at the top: the server imports this file

        return {"services": parts.service_names(), "players": parts.player_names(),
                "samples": server.sample_names(), "played": sorted(round.played())}
    if len(p) == 2 and p[0] == "games":
        return game(p[1])
    if len(p) == 2 and p[0] == "rounds":
        return round_view(p[1])
    if len(p) == 4 and p[0] == "games" and p[2] == "learned":
        return {"grid": learned.grid(p[1], p[3]), "noticed": learned.noticed(p[1], p[3]), "kept": learned.kept()}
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
    if len(p) == 3 and p[0] == "rounds" and p[2] == "judge":
        return judge.start(p[1], body.get("judge", ""), server.ASK)
    if len(p) == 2 and p[0] == "games":
        parts.save_game(parts.Game(**(body.get("game") or {}) | {"name": p[1]}))
        return {"saved": p[1]}
    if len(p) == 2 and p[0] == "services":
        parts.save_service(parts.Service(**(body.get("service") or {}) | {"name": p[1]}))
        return {"saved": p[1]}
    if len(p) == 2 and p[0] == "players":
        parts.save_player(parts.Player(**(body.get("player") or {}) | {"name": p[1]}), p[1] in round.played(),
                          create=bool(body.get("create")))
        return {"saved": p[1]}
    if len(p) == 3 and p[0] == "players" and p[2] == "version":
        old = parts.player(p[1])
        name = parts.next_version(p[1])
        parts.copy_player(old.model_copy(update={"name": name}))
        return {"player": name}
    if len(p) == 3 and p[0] == "rounds" and p[2] == "clear":
        return {"cleared": round.clear(p[1])}
    if len(p) == 3 and p[0] == "rounds" and p[2] == "stop":
        return {"stopped": round.stop(p[1])}
    if p == ["learned", "keep"]:
        return {"kept": learned.keep(body.get("text", ""))}
    if p == ["learned", "drop"]:
        return {"kept": learned.drop(body.get("text", ""))}
    if p == ["learned", "promote"]:
        return learned.promote(body.get("finding", ""), body.get("line", ""), body.get("name", ""),
                               body.get("player", ""), server.sample_names())
    if len(p) == 2 and p[0] == "judges":
        old = parts.judge(p[1])
        parts.save_judge(old.model_copy(update=body.get("judge") or {}).model_copy(update={"name": p[1]}),
                         p[1] in round.judged())
        return {"saved": p[1]}
    if len(p) == 3 and p[0] == "judges" and p[2] == "version":
        return {"judge": parts.next_judge(p[1])}
    if len(p) == 3 and p[0] == "judges" and p[2] == "delete":
        parts.delete_judge(p[1], p[1] in round.judged())
        return {"deleted": p[1]}
    if len(p) == 2 and p[0] == "answers":
        parts.save_answers(p[1], body.get("answers", {}))
        return {"saved": True}
    raise FileNotFoundError(f"no such page: {path}")


def game(name: str) -> dict:
    g = parts.game(name)
    # every service and player there is, not only the game's, so the page can show and edit any of them
    services = {s: parts.service(s).model_dump() for s in parts.service_names()}
    players = {p: parts.player(p).model_dump(mode="json") for p in parts.player_names()}
    mine = [r for r in round.round_ids() if round.read(r).get("game") == name]
    judges = ["you"] + ([g.judge] if g.judge else [])
    return {
        "judges": parts.judge_names(),
        "judge_settings": {j: parts.judge(j).model_dump(mode="json", exclude={"prompt"}) for j in parts.judge_names()},
        "judged": sorted(round.judged()),
        "leaderboard": {j: score.leaderboard(name, j) for j in judges},
        "game": g.model_dump(),
        "services": services,
        "players": players,
        "answers": {s: parts.answers(s) for s in g.samples},
        "rounds": mine,
        "played": sorted(round.played()),
    }


def round_view(round_id: str) -> dict:
    data = round.read(round_id)
    try:
        g = parts.game(data["game"])
    except FileNotFoundError:
        g = parts.Game()
    judges = round.judges(round_id)
    for j in ["you"] + ([g.judge] if g.judge else []):  # you, and the game's judge, even before they judge
        if j not in judges:
            judges.append(j)
    marks = {j: round.verdicts(round_id, j) for j in judges}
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
            "graph": graph.model_dump(mode="json", by_alias=True) if graph else None,  # short keys, for json
            "full": graph.model_dump(mode="json") if graph else None,  # clear keys, for the drawing
            "verdicts": {j: v for j in judges if (v := marks[j].get((t["player"], t["run"])))},
        })
    return {"round": data, "running": round.running(round_id), "planned": round.planned(round_id),
            "turns": turns, "judges": judges,
            "scores": {j: score.stats(round_id, j) for j in judges},
            "judging": {j: s for j in judges if (s := judge.status(round_id, j))}}
