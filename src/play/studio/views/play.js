// The play view: games, answer keys, rounds and verdicts. See docs/game.md.
// Its data comes from /api/play/ (play_api.py). It draws the header and workspace, and its own two rails.

const P = {
  games: [],           // [{name, goal}]
  data: null,          // the game in view: {game, services, players, answers, rounds}
  name: remembered("play:game", ""),
  tab: remembered("play:tab", "board"),   // board | answers | rounds | learned
  sample: remembered("play:sample", ""),
  roundId: "",         // the round in view; the newest when a game opens
  round: null,         // that round: {round, running, planned, turns, judges, scores, judging}
  player: "",          // the player in view
  n: 1,                // which try of the turn in view
  show: "read",        // read | graph | json
  lib: { services: [], players: [], samples: [], played: [] },  // what a game can use
  service: "",         // the service open in the board's editor
  adding: "",          // game | service | player: a new one being named in the rail
  keyFilter: ["met", "half", "missed"],  // the answer key's marks in view: a header dot is filled while its marks show
  judge: remembered("play:judge", "you"),  // whose verdicts and scores are in view: you, or a model judge
  turnInfo: null,      // the run of the turn in view, as the run view reads a run: for the tool cards
  clearArmed: "",      // a round whose × was pressed once: the second press clears it
  learned: null,       // the learned tab: {grid, noticed, kept}, from the judge in view
  ltab: remembered("play:ltab", "flips"),  // learned's kind of issue: flips | nobody | only | all
  promoting: "",       // a kept finding being turned into a prompt line
  loading: false,
};

const post = (url, body) => fetch(url, { method: "POST", body: JSON.stringify(body || {}) }).then((r) => r.json());
const enc = encodeURIComponent;

async function playLoad(name) {
  P.loading = true;
  P.games = await (await fetch("/api/play/games")).json();
  P.lib = await (await fetch("/api/play/library")).json();
  if (!P.games.some((g) => g.name === name)) name = P.games[0] ? P.games[0].name : "";
  P.name = name; remember("play:game", name);
  P.data = name ? await (await fetch(`/api/play/games/${encodeURIComponent(name)}`)).json() : null;
  const g = P.data && P.data.game;
  if (g && !g.samples.includes(P.sample)) P.sample = g.samples[0] || "";
  if (g && !(P.player in P.data.players)) P.player = g.players[0] || "";
  P.roundId = P.data && P.data.rounds.includes(P.roundId) ? P.roundId : (P.data && P.data.rounds[0]) || "";
  await playLoadRound();
  if (P.round && !P.round.judges.includes(P.judge)) P.judge = "you";
  await playLoadLearned();
  P.loading = false;
}

// the learned tab's findings: counted from the judge in view's verdicts, and the ones kept
async function playLoadLearned() {
  P.learned = P.name && P.tab === "learned"
    ? await (await fetch(`/api/play/games/${enc(P.name)}/learned/${enc(P.judge)}`)).json() : null;
}

// the game's own data again (its leaderboard counts every round), without changing what is in view
async function playRefreshGame() {
  if (P.name) P.data = await (await fetch(`/api/play/games/${enc(P.name)}`)).json();
}

async function playLoadRound() {
  const busy = (r) => !!r && (r.running || Object.values(r.judging || {}).some((s) => s.running));
  const before = busy(P.round);
  P.round = P.roundId ? await (await fetch(`/api/play/rounds/${encodeURIComponent(P.roundId)}`)).json() : null;
  if (before && !busy(P.round)) await playRefreshGame();  // a round or a judge just finished: the leaderboard moved
  await playLoadTurn();
  // while a round is still playing, look again in a moment: the server says when its batches are done
  clearTimeout(P.timer);
  const judging = P.round && Object.values(P.round.judging || {}).some((s) => s.running);
  if (P.round && (P.round.running || judging)) {
    P.timer = setTimeout(async () => { if (state.workview === "play") { await playLoadRound(); renderPlay(); } }, 2000);
  }
}

// the turn in view's run, for the tool cards in the right rail: loaded when the turn changes, and while it plays
async function playLoadTurn() {
  const turn = P.round && playTurn();
  if (!turn) { P.turnInfo = null; return; }
  if (P.turnInfo && P.turnInfo.summary.run === turn.run && !P.turnInfo.summary.running) return;
  const res = await fetch(`/api/runs/${encodeURIComponent(turn.run)}`);
  P.turnInfo = res.ok ? await res.json() : null;
}

function renderPlay() {
  if (!P.data && !P.loading) { playLoad(P.name).then(renderPlay); }
  setHTML($("head"), playHead());
  setHTML($("cards"), "");
  // the drawing is made once its box is on the page, and again only when the turn in view changes
  if (setHTML($("pane"), playPane()) && P.tab === "rounds" && P.show === "graph" && $("graph")) {
    const turn = playTurn();
    if (turn && turn.full) drawGraph(turn.full);
  }
  applySplits();
  // the rails open and close like the other views' rails, and remember it
  $("prail").classList.toggle("collapsed", remembered("play:lrail", "open") !== "open");
  $("psheet").classList.toggle("collapsed", remembered("play:rrail", "open") !== "open");
  setHTML($("prail"), playRail());
  setHTML($("psheet"), playSheet());
}

const pname = (s) => esc(s);
const shortRound = (id) => id.slice(0, 15).replace(/^(\d{4})-(\d\d)-(\d\d)-(\d\d)(\d\d).*/, "$2-$3 $4:$5");

function playHead() {
  if (!P.data) return `<header><div class="head"><span></span></div></header>`;
  const g = P.data.game;
  const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
  const sum = [count(g.services.length, "service"), count(g.samples.length, "sample"), count(g.players.length, "player"), `${g.repeats} ${g.repeats === 1 ? "try" : "tries"}`].join(" · ");
  const busy = P.round && P.round.running;
  const done = P.round ? P.round.turns.filter((t) => !t.running).length : 0;
  const busyText = busy ? `playing · ${done} of ${P.round.planned} turns done` : "play a round";
  return `<header><div class="head"><span class="htitle">${pname(g.name)} <span class="when">${sum}</span></span>`
    + `<div class="hbtns">${busy ? `<button class="pbtn" data-p="stop" title="queued turns don't start; running ones stop before their next step">stop</button>` : ""}`
    + `<button class="pbtn go" data-p="play" ${busy ? "disabled" : ""}>${busyText}</button></div></div></header>`;
}

function playPane() {
  if (!P.data) return `<div class="pnote">${P.loading ? "" : "No games yet: add one in games/."}</div>`;
  const tabs = ["board", "answers", "rounds", "learned"].map((t) => `<button class="tab ${P.tab === t ? "on" : ""}" data-ptab="${t}">${t}</button>`).join("");
  const extra = P.tab === "rounds" ? playTurnPicker() : "";
  const body = P.tab === "answers" ? playAnswers() : P.tab === "rounds" ? playRound() : P.tab === "learned" ? playLearned() : playBoard();
  return `<div class="ph"><div class="tabs">${tabs}</div>${extra}</div><div class="pbody-p ${P.tab === "rounds" ? "fill" : ""}">${body}</div>`;
}

// board: the goal, and how each player did in the round in view
function playBoard() {
  const g = P.data.game;
  let html = `<textarea class="pgoal pedit" data-p-goal placeholder="the goal of this game, in a sentence or two">${esc(g.goal)}</textarea>`;
  html += playSetup();
  if (P.service) html += playServiceEditor();
  if (!P.round) return html + `<div class="pnote">No rounds yet.</div>`;
  html += playProgress();
  // the round's scores, by the judge in view
  const scores = P.round.scores[P.judge] || {};
  const rows = Object.entries(scores).sort((a, b) => (b[1].score ?? -1) - (a[1].score ?? -1));
  const num = (x) => (x == null ? "–" : x);
  html += `<div class="ph"><span class="pt">scores</span><span class="ppills">${playJudgePills()}</span></div>`;
  html += `<table class="ptally"><tr><th>player</th><th class="num">score</th><th>levels</th>${PSTATS.map((k) => `<th class="num">${k}</th>`).join("")}<th class="num">leash</th><th class="num">judged</th><th class="num">tokens in · out</th><th class="num">time</th></tr>`
    + rows.map(([p, t]) => `<tr class="${p === P.player ? "on" : ""}" data-p="player" data-v="${esc(p)}"><td>${pname(p)}</td><td class="num strong">${num(t.score)}</td><td>${playLevels(t.levels)}</td>`
      + PSTATS.map((k) => `<td class="num">${num(t[k])}</td>`).join("")
      + `<td class="num">${t.leash == null ? "–" : t.leash + " words"}</td><td class="num">${t.judged} of ${t.turns}</td><td class="num">${t.input_tokens} · ${t.output_tokens}</td><td class="num">${t.seconds.toFixed(1)}s</td></tr>`).join("")
    + `</table>`;
  // across rounds: each player's latest and best score, by the same judge
  const board = (P.data.leaderboard || {})[P.judge] || [];
  if (board.length) {
    html += `<div class="ph"><span class="pt">leaderboard</span><span class="pv">every round of this game · judge ${esc(P.judge)}</span></div>`;
    html += `<table class="ptally"><tr><th>player</th><th class="num">rounds</th><th class="num">latest</th><th class="num">best</th></tr>`
      + board.map((r) => `<tr class="${r.player === P.player ? "on" : ""}" data-p="player" data-v="${esc(r.player)}"><td>${pname(r.player)}</td><td class="num">${r.rounds}</td><td class="num">${r.latest}</td><td class="num strong">${r.best}</td></tr>`).join("")
      + `</table>`;
  }
  html += playWeights();
  const mine = scores[P.player];
  if (mine) {
    html += `<div class="ph"><span class="pt">by service</span><span class="pv">${pname(P.player)}</span></div>`;
    html += g.services.map((s) => `<div class="pneed"><span class="q">${esc(s)}</span><span class="a">${mine.services[s] || 0} points</span></div>`).join("");
  }
  return html;
}

// the level tree: record opens kind, kind opens type; a level unlocks at half its points
function playLevels(tree) {
  if (!tree) return "";
  return `<span class="plevels">${["record", "kind", "type"].map((lv) => {
    const x = tree[lv] || {};
    const st = x.unlocked ? "on" : x.counts ? "" : "shut";
    const says = x.share == null ? "nothing to test" : `${x.share}% of its points`;
    return `<span class="plv ${st}" title="${lv}: ${says}${x.counts ? "" : " · shut until the level before unlocks"}">${lv}</span>`;
  }).join("")}</span>`;
}

// learned: every need on every sample, each player's tries as coloured squares. Tabs show the kinds of issue.
const LKINDS = { flips: "flips", nobody: "nobody", only: "only one", all: "all" };
const PFIND = { nobody: "nobody", only: "only one", flips: "flips" };
function playLearned() {
  const L = P.learned;
  if (!L) return "";
  const rows = L.grid;
  const count = { flips: rows.filter((r) => r.flips.length).length, nobody: rows.filter((r) => r.nobody).length, only: rows.filter((r) => r.only).length, all: rows.length };
  const shown = rows.filter((r) => P.ltab === "all" || (P.ltab === "flips" ? r.flips.length : P.ltab === "nobody" ? r.nobody : !!r.only));
  const tabs = Object.entries(LKINDS).map(([k, label]) => `<button class="tab ${P.ltab === k ? "on" : ""}" data-ltab="${k}">${label} <span class="cnt">${count[k]}</span></button>`).join("");
  let html = `<div class="ph"><div class="tabs">${tabs}</div><span class="ppills">${playJudgePills()}</span></div>`;
  if (!rows.length) return html + `<div class="pnote">Nothing yet: judge a round first.</div>`;
  const players = P.data.game.players;
  const cell = (r, p) => {
    const marks = r.players[p];
    if (!marks) return `<span class="pv">–</span>`;
    const flip = r.flips.includes(p) ? " flip" : "";
    return `<span class="mstrip${flip}" title="${esc(p)}: ${marks.join(", ")}">${marks.map((m) => `<span class="mk ${m}"></span>`).join("")}</span>`;
  };
  html += `<table class="ltable"><tr><th>need</th><th>sample</th>${players.map((p) => `<th>${pname(p)}</th>`).join("")}</tr>`
    + (shown.length ? shown.map((r) => `<tr><td><span class="q">${esc(r.ask || r.need)}</span><span class="lv">${esc(r.level)}</span></td>`
      + `<td class="pv">${esc(r.sample)}</td>${players.map((p) => `<td>${cell(r, p)}</td>`).join("")}</tr>`).join("")
      : `<tr><td colspan="${players.length + 2}" class="pv">nothing of this kind</td></tr>`)
    + `</table>`;
  html += `<div class="lkey"><span><span class="mk met"></span>met</span><span><span class="mk half"></span>half</span><span><span class="mk missed"></span>missed</span><span>one square a try</span></div>`;
  // the findings of this kind, to keep
  const kind = P.ltab === "all" ? null : P.ltab;
  const found = L.noticed.filter((f) => !kind || f.kind === kind);
  html += `<div class="ph"><span class="pt">findings</span><span class="pv">${found.length ? "keep the ones that hold" : ""}</span></div>`;
  html += found.length ? found.map((f) => {
    const isKept = L.kept.includes(f.text);
    return `<div class="pfind"><span class="pkind ${f.kind}">${PFIND[f.kind]}</span><span class="t">${esc(f.text)}</span>`
      + `<span class="m">${f.tries} tries · ${f.rounds.length} round${f.rounds.length === 1 ? "" : "s"}</span>`
      + `<span class="prow-ctl">${isKept ? `<span class="m">kept</span>` : `<button class="ppill" data-p="keep" data-v="${esc(f.text)}">keep</button>`}</span></div>`;
  }).join("") : `<div class="pnote">No findings of this kind.</div>`;
  html += `<div class="ph"><span class="pt">kept</span><span class="pv">games/learned.md</span></div>`;
  html += L.kept.length ? L.kept.map((k) => `<div class="pfind"><span class="t">${esc(k)}</span>`
    + `<span class="prow-ctl"><button class="ppill ${P.promoting === k ? "on" : ""}" data-p="promote" data-v="${esc(k)}" title="write a prompt line for it: an add-on and the next version of a player">promote</button>`
    + `<button class="pmark" data-p="dropfind" data-v="${esc(k)}" title="take it out">×</button></span></div>`
    + (P.promoting === k ? playPromote() : "")).join("") : `<div class="pnote">Keep a finding above, or write one in games/learned.md.</div>`;
  return html;
}

// the prompt line for a kept finding: it becomes an extract add-on, and a next player uses it
function playPromote() {
  const players = P.data.game.players.map((p) => `<option ${p === P.player ? "selected" : ""}>${esc(p)}</option>`).join("");
  return `<div class="ppromote">`
    + `<textarea class="pverdict-note" data-p-line placeholder="a prompt line that would help any kind of document: name no sample"></textarea>`
    + `<div class="psetup"><span class="k">add-on</span><span class="pills"><input class="pnew" data-p-addon placeholder="a name like dated-events"></span></div>`
    + `<div class="psetup"><span class="k">from player</span><span class="pills prow-ctl"><select data-p-from>${players}</select>`
    + `<button class="pbtn go" data-p="makepromote">make the add-on and player</button></span></div></div>`;
}

const PSTATS = ["insight", "focus", "steadiness", "range", "thrift"];
const PSTAT_SAYS = {
  insight: "points, as a share of what the judged turns could earn; a level counts once the one before it unlocks",
  focus: "the share of the graph a model judge used: less noise is better",
  steadiness: "needs marked the same on every try",
  range: "samples where insight is at least half",
  thrift: "tokens and time, against the cheapest player",
};

// whose verdicts are in view: you, and the game's model judge
function playJudgePills() {
  const judges = (P.round && P.round.judges) || ["you"];
  return judges.map((j) => `<button class="ppill ${j === P.judge ? "on" : ""}" data-p="judge" data-v="${esc(j)}" title="${j === "you" ? "your marks" : "the model judge's marks"}">${esc(j)}</button>`).join("");
}

// how much each stat counts towards the score: the game's weights, editable
function playWeights() {
  const w = P.data.game.weights || {};
  return `<div class="ph"><span class="pt">scoring</span><span class="pv">the score is the stats' weighted average; a stat with nothing to go on is left out</span></div>`
    + `<div class="psetup"><span class="k">weights</span><span class="pills">${PSTATS.map((k) => `<label class="pweight" title="${esc(PSTAT_SAYS[k])}">${k} <input class="pnum" type="number" min="0" max="10" step="1" data-p-weight="${k}" value="${w[k] ?? 0}"></label>`).join("")}</span></div>`;
}

// the game's setup: what it plays with, picked from what there is
function playSetup() {
  const g = P.data.game;
  // every name the game holds gets a chip, even one the library no longer lists: it can always be taken out
  const pick = (kind, all, mine) => [...new Set([...all, ...mine])].map((x) => `<button class="ppill ${mine.includes(x) ? "on" : ""}" data-p="pick" data-k="${kind}" data-v="${esc(x)}">${esc(x)}</button>`).join("");
  const row = (label, pills) => `<div class="psetup"><span class="k">${label}</span><span class="pills">${pills}</span></div>`;
  return `<div class="ph"><span class="pt">setup</span><span class="pv">click to add or take out</span></div>`
    + row("services", pick("services", P.lib.services, g.services))
    + row("samples", pick("samples", P.lib.samples, g.samples))
    + row("players", pick("players", P.lib.players, g.players))
    + row("tries", `<input class="pnum" type="number" min="1" max="20" data-p-tries value="${g.repeats}">`)
    + row("judge", [`<button class="ppill ${!g.judge ? "on" : ""}" data-p="setjudge" data-v="">only you</button>`]
      .concat((P.data.judges || []).map((j) => `<button class="ppill ${g.judge === j ? "on" : ""}" data-p="setjudge" data-v="${esc(j)}">${esc(j)}</button>`)).join(""));
}

// a service's editor: what it is for, and its needs
function playServiceEditor() {
  const s = P.data.services[P.service];
  if (!s) return "";
  const levels = (on) => ["record", "kind", "type"].map((l) => `<option ${l === on ? "selected" : ""}>${l}</option>`).join("");
  const needs = s.needs.map((n, i) => `<div class="pneed"><input class="a q-in" data-p-need="${i}" data-f="ask" value="${esc(n.ask)}" placeholder="a plain question">`
    + `<span class="prow-ctl"><select data-p-need="${i}" data-f="level">${levels(n.level)}</select><button class="pmark" data-p="dropneed" data-v="${i}" title="take this need out">×</button></span></div>`).join("");
  return `<div class="ph"><span class="pt">service · ${esc(P.service)}</span><span class="pv"><button class="ppill" data-p="closeservice">close</button></span></div>`
    + `<div class="pneed"><input class="a q-in" data-p-about value="${esc(s.about)}" placeholder="what this service does for the person"></div>`
    + needs + `<div class="prow-p padd" data-p="addneed"><span class="n">+ add a need</span></div>`;
}

async function playSaveGame(change) {
  const g = { ...P.data.game };
  change(g);
  const r = await post(`/api/play/games/${enc(P.name)}`, { game: g });
  if (r.error) return alert(r.error);
  await playLoad(P.name);
  renderPlay();
}

async function playSaveService(change) {
  const s = structuredClone(P.data.services[P.service]);
  change(s);
  const r = await post(`/api/play/services/${enc(P.service)}`, { service: s });
  if (r.error) return alert(r.error);
  await playOpenService(P.service);
  renderPlay();
}

async function playOpenService(name) {
  P.service = name;
  await playLoad(P.name);
}

// a turn's steps so far: done, the one going (pulsing), or the one that failed
const STEPS = ["read", "compress", "transcribe", "extract"];
function playSteps(t) {
  const failed = t.error ? (t.error.split(":")[0] || "").trim() : "";
  return `<span class="psteps">${(t.steps || []).filter((s) => STEPS.includes(s)).map((s, i, all) => {
    const now = t.running && i === all.length - 1, bad = !t.running && s === failed;
    return `<span class="pstep ${now ? "now" : ""} ${bad ? "bad" : ""}">${s}</span>`;
  }).join('<span class="parrow">›</span>')}</span>`;
}

// the round's progress: every turn, the steps it has reached, its time; a click opens it
function playProgress() {
  const turns = P.round.turns, left = Math.max(0, P.round.planned - turns.length);
  const rowsHTML = turns.map((t) => {
    const state_ = t.running ? "playing" : t.error ? "failed" : "done";
    const time = t.running ? "" : `${(t.seconds || 0).toFixed(1)}s`;
    return `<div class="pturn" data-p="open" data-s="${esc(t.sample)}" data-who="${esc(t.player)}" data-v="${t.n}">`
      + `<span class="n">${esc(t.sample)} · try ${t.n}</span><span class="who">${pname(t.player)}</span>${playSteps(t)}`
      + `<span class="st ${state_}">${state_}</span><span class="v">${time}</span></div>`;
  }).join("");
  const waiting = left ? `<div class="pturn wait"><span class="n">${left} more turn${left === 1 ? "" : "s"} waiting to start</span></div>` : "";
  const head = `<div class="pturn pthead"><span>sample · try</span><span>player</span><span>steps reached</span><span>state</span><span class="v">time</span></div>`;
  return `<div class="ph"><span class="pt">this round</span><span class="pv">${turns.filter((t) => !t.running).length} of ${P.round.planned} turns finished</span></div>${head}${rowsHTML}${waiting}`;
}

// answers: a sample's answer key, need by need, editable in place
function playAnswers() {
  const key = P.data.answers[P.sample] || {};
  return P.data.game.services.map((s) => {
    const svc = P.data.services[s];
    const rows = svc.needs.map((n) => `<div class="pneed"><span class="q">${esc(n.ask)}<span class="lv">${esc(n.level)}</span></span>`
      + `<input class="a" data-p-answer="${esc(s)}/${esc(n.id)}" value="${esc((key[s] || {})[n.id] || "")}" placeholder="not in this sample"></div>`).join("");
    return `<div class="ph"><span class="pt">${esc(s)}</span><span class="pv">${esc(svc.about)}</span></div>${rows}`;
  }).join("");
}

function playTurn() {
  return playTurns().find((t) => t.n === P.n) || playTurns()[0];
}

function playTurns() {
  return P.round ? P.round.turns.filter((t) => t.sample === P.sample && t.player === P.player) : [];
}

// the round's picker on the sub-bar: which player, which try, read or json
function playTurnPicker() {
  if (!P.round) return "";
  const players = Object.keys(P.round.round.players);
  const who = players.length > 1 ? players.map((p) => `<button class="ppill ${p === P.player ? "on" : ""}" data-p="player" data-v="${esc(p)}">${pname(p)}</button>`).join("") : "";
  const judges = `<span class="psep"></span>${playJudgePills()}`;
  const tries = playTurns().map((t) => `<button class="ppill ${t.n === P.n ? "on" : ""}" data-p="try" data-v="${t.n}">try ${t.n}</button>`).join("");
  // the same icons the rest of the studio uses for these: the file for read, the drawn graph, and braces for json
  const showIcons = { read: "text-align-justify", graph: "graph-star", json: "braces" };
  const show = Object.entries(showIcons).map(([s, ic]) => `<button class="slot ${P.show === s ? "on" : ""}" data-p="show" data-v="${s}" title="${s}" aria-label="${s}">${icon(ic)}</button>`).join("");
  return `<div class="ppills">${who}${tries}${show}${judges}</div>`;
}

// rounds: one turn's graph as sentences, beside the answer key, with the marks a judge gives
function playRound() {
  if (!P.round) return `<div class="pnote">No rounds yet: play one.</div>`;
  const turn = playTurn();
  if (!turn) return `<div class="pnote">No turns for this sample yet.</div>`;
  let left;
  if (turn.running) left = `<div class="pnote">${playSteps(turn)}</div>`;
  else if (turn.error && !turn.graph) left = `<div class="pnote">Failed: ${esc(turn.error)}</div>`;
  else if (P.show === "graph") left = `<div id="graph" class="pgraph" data-for="play:${esc(turn.run)}"></div>`;
  else if (P.show === "json") left = `<pre class="pjson">${esc(turn.graph ? rows(turn.graph) : "")}</pre>`;
  else left = turn.sentences.map((g) => `<div class="psubj">${esc(g.subject)}</div>`
    + g.lines.map(([p, o]) => `<div class="psent">${esc(g.subject)} <span class="p">${esc(p)}</span> ${esc(o)}</div>`).join("")).join("");
  const key = P.data.answers[P.sample] || {};
  const mine = P.judge === "you";
  const v = (turn.verdicts || {})[P.judge] || { needs: {}, note: "" };
  const needs = P.data.game.services.flatMap((s) => P.data.services[s].needs
    .filter((n) => (key[s] || {})[n.id]).map((n) => ({ key: `${s}/${n.id}`, ask: n.ask, answer: key[s][n.id] })));
  // one full-width row per need: the question, the right answer, the judge's word on what is missing;
  // the marks are a rail of dots at the right, met, half, missed from the top
  const shown = needs.filter((n) => P.keyFilter.length === 3 || P.keyFilter.includes(v.needs[n.key]));
  const right = shown.map((n) => {
    const mark = v.needs[n.key];
    const missing = mark && mark !== "met" && (v.missing || {})[n.key];
    const dots = ["met", "half", "missed"].map((m) => mine
      ? `<button class="pdot ${m} ${mark === m ? "on" : ""}" data-p="mark" data-k="${esc(n.key)}" data-v="${m}" title="${m}" aria-label="${m}"></button>`
      : `<span class="pdot ro ${m} ${mark === m ? "on" : ""}" title="${m}"></span>`).join("");
    return `<div class="pq"><div class="pqtext"><div class="q">${esc(n.ask)}</div><div class="a">${esc(n.answer)}</div>`
      + (missing ? `<div class="pjudge">${esc(missing)}</div>` : "") + `</div><div class="pdots">${dots}</div></div>`;
  }).join("")
    + (mine ? `<textarea class="pverdict-note" data-p-note placeholder="a note on this turn">${esc(v.note || "")}</textarea>`
      : `<div class="pjudge pjudge-note">${esc(v.note || "")}</div>`);
  const counts = turn.graph ? `${turn.graph.nodes.length} nodes · ${turn.graph.edges.length} edges` : "";
  // the two columns are the studio's split: the same sash, and the width is remembered
  const filter = ["met", "half", "missed"].map((m) => `<button class="pdot ${m} ${P.keyFilter.includes(m) ? "on" : ""}" data-p="keyfilter" data-v="${m}" title="show ${m}" aria-label="show ${m}"></button>`).join("");
  return split("play:rounds",
    `<div class="pcol"><div class="ph"><span class="pt">what came back</span><span class="pv">${counts}</span></div><div class="pscroll">${left}</div></div>`,
    `<div class="pcol"><div class="ph"><span class="pt">answer key</span><span class="pfilter">${filter}</span><span class="pv">${playJudgeState(v)}</span></div><div class="pscroll">${right}</div></div>`);
}

// beside the answer key: who judged this turn, and for a model judge, a button to judge the round
function playJudgeState(v) {
  if (P.judge === "you") return v.judge ? "your marks" : "not judged yet";
  const s = (P.round.judging || {})[P.judge];
  if (s && s.running) return `judging · ${s.done} of ${s.total}`;
  const errors = s && s.errors.length ? `<span class="perr" title="${esc(s.errors.join("\n"))}">${s.errors.length} failed</span> ` : "";
  // turns this judge has still to see: finished, on a sample with answers, and not judged by it yet
  const key = P.data.answers;
  const hasNeeds = (smp) => P.data.game.services.some((sv) => Object.values((key[smp] || {})[sv] || {}).some(Boolean));
  const todo = P.round.turns.filter((t) => !t.running && hasNeeds(t.sample) && !(t.verdicts || {})[P.judge]).length;
  if (!todo && !P.round.running) return `${errors}all judged`;
  const label = v.judge ? "judge the rest" : "judge this round";
  return `${errors}<button class="ppill" data-p="runjudge" ${P.round.running ? "disabled" : ""}>${label}</button>`;
}

// the left rail: games, then what the tab works on
function playRail() {
  const rows = (items, on, act) => items.map(([v, n, val]) => `<div class="prow-p ${v === on ? "on" : ""}" data-p="${act}" data-v="${esc(v)}"><span class="n">${esc(n)}</span><span class="v">${esc(val || "")}</span></div>`).join("");
  // the toggle sits at the left of the header, like the run view's list
  // a quiet "+ new" row, or, while naming one, an input in its place
  const adding = (kind) => P.adding === kind
    ? `<div class="prow-p"><input class="pnew" data-p-new="${kind}" placeholder="${kind === "player" ? "a name like events-0.0" : "a name"}" autofocus></div>` : "";
  // a section's label, with a quiet + at the right to add one
  const label = (text, kind) => `<div class="plabel"><span>${text}</span><button class="pplus" data-p="add" data-v="${kind}" title="new ${kind}" aria-label="new ${kind}">+</button></div>`;
  let html = `<div class="bar"><span class="ends"><button class="ibtn" data-p="lrail" title="hide or show the list">${icon("panel")}</button></span></div>`
    + label("games", "game") + adding("game") + rows(P.games.map((g) => [g.name, g.name, ""]), P.name, "game");
  if (!P.data) return html;
  const g = P.data.game;
  if (P.tab === "rounds") {
    html += `<div class="plabel">rounds</div>` + P.data.rounds.map((r) => `<div class="prow-p ${r === P.roundId ? "on" : ""}" data-p="round" data-v="${esc(r)}">`
      + `<span class="n">${esc(shortRound(r))}</span><button class="px ${P.clearArmed === r ? "armed" : ""}" data-p="clear" data-v="${esc(r)}" title="${P.clearArmed === r ? "press again to clear its tries" : "clear this round and its tries"}">${P.clearArmed === r ? "clear?" : "×"}</button></div>`).join("");
  } else if (P.tab === "board") {
    html += label("services", "service") + adding("service") + rows(P.lib.services.map((s) => [s, s, g.services.includes(s) ? "in game" : ""]), P.service, "service");
    html += label("players", "player") + adding("player") + rows(P.lib.players.map((p) => [p, p, P.lib.played.includes(p) ? "played" : ""]), P.player, "player");
  }
  if (P.tab === "answers" || P.tab === "rounds") {
    // each sample has a × to take it out of the game; its answers stay, and the board's pills add it back
    html += `<div class="plabel">samples</div>` + g.samples.map((s) => {
      const key = P.data.answers[s] || {};
      // only the answers this game uses: a sample's key can hold answers for other games' services
      const answered = g.services.reduce((n, sv) => n + Object.values(key[sv] || {}).filter(Boolean).length, 0);
      return `<div class="prow-p ${s === P.sample ? "on" : ""}" data-p="sample" data-v="${esc(s)}">`
        + `<span class="n">${esc(s)}</span><span class="v">${answered} answers</span>`
        + `<button class="px" data-p="dropsample" data-v="${esc(s)}" title="take this sample out of the game (its answers stay)" aria-label="take ${esc(s)} out of the game">×</button></div>`;
    }).join("");
  }
  return html;
}

// the right rail: the player in view, as it played in this round (or as it is now)
function playSheet() {
  const tools = remembered("play:tools", "open") === "open", stats = remembered("play:stats", "open") === "open";
  const judging = remembered("play:judgesheet", "open") === "open";
  // the header: the tools and the player each toggle their own section; the rail's toggle sits at the right
  const head = `<div class="bar"><span class="ends"><button class="ibtn ${tools ? "on" : ""}" data-p="tools" title="tools">${icon("workflow")}</button>`
    + `<button class="ibtn ${stats ? "on" : ""}" data-p="stats" title="player">${icon("user")}</button>`
    + `<button class="ibtn ${judging ? "on" : ""}" data-p="judgesheet" title="judge">${icon("gavel")}</button></span>`
    + `<span class="ends"><button class="ibtn" data-p="rrail" title="hide or show the rail">${icon("panel-right")}</button></span></div>`;
  // closed, the rail shows the tools as icons; the one working pulses
  const s = P.turnInfo && P.turnInfo.summary;
  const working = s && s.running ? s.steps.at(-1) : null;
  const iconsHTML = `<div class="tool-icons">${TOOLS.map((t) => iconButton(TOOL_ICONS[t.key], "m", `title="${esc(t.t)}"`, working === t.key ? "running" : "")).join("")}</div>`;
  let html = head + iconsHTML;
  if (tools) html += `<section class="col rsec psec"><div class="ph"><span class="pt">tools</span><span class="pv">${s ? esc(playTurnLabel()) : ""}</span></div><div class="pbody">${playCards()}</div></section>`;
  if (stats) html += `<section class="col rsec psec"><div class="ph"><span class="pt">player</span></div><div class="pbody">${playPlayer()}</div></section>`;
  if (judging) html += `<section class="col rsec psec"><div class="ph"><span class="pt">judge</span><span class="pv">${esc(playJudgeName() || "")}</span></div><div class="pbody">${playJudgeSheet()}</div></section>`;
  return html;
}

// the run view's tool cards, for the turn in view: read-only, showing the settings it ran with
function playCards() {
  if (!P.turnInfo) return "";
  const s = P.turnInfo.summary, failedAt = s.error ? s.error.split(":")[0] : null;
  const ctx = { info: P.turnInfo, settings: s.settings, tool: null, editing: null, run: null, buttons: false };
  return `<div class="rsteps">${TOOLS.map((p) => `<div class="full-row">${card(p, s, failedAt, ctx)}</div>`).join("")}</div>`;
}
const playTurnLabel = () => { const t = playTurn(); return t ? `${t.sample} · try ${t.n}` : ""; };

// the player in view, as it played in this round (or as it is now)
function playPlayer() {
  const p = (P.round && P.round.round.players[P.player]) || (P.data && P.data.players[P.player]);
  let html = "";
  if (!p) return html;
  const s = p.settings, t = P.round && (P.round.scores[P.judge] || {})[P.player];
  const locked = P.lib.played.includes(P.player);
  const step = (x) => `${x.model} · ${x.reasoning} · ${x.base}${x.addon ? " + " + x.addon : ""}`;
  if (locked) {
    html += `<div class="psheet-head"><div class="nm">${pname(P.player)}</div><div class="note">${esc(p.note || "")}</div></div>`;
    html += `<div class="pkv"><span class="k">told</span><span class="v">${esc(p.told)}</span><span class="k">transcribe</span><span class="v">${esc(step(s.transcribe))}</span><span class="k">extract</span><span class="v">${esc(step(s.extract))}</span></div>`;
    html += `<div class="pnote">This version has played, so it stays as it is. <button class="ppill" data-p="version">new version</button></div>`;
  } else {
    html += `<div class="psheet-head"><div class="nm">${pname(P.player)}</div><input class="pedit note" data-p-pl="note" value="${esc(p.note || "")}" placeholder="what this version tries"></div>`;
    html += `<div class="pkv">${playPlayerFields(p)}</div>`;
  }
  if (t) {
    // the stats as meters, by the judge in view; a stat with nothing to go on shows a dash
    const meter = (k) => `<div class="pstat" title="${esc(PSTAT_SAYS[k])}"><span class="k">${k}</span><span class="pmeter"><i style="width:${t[k] ?? 0}%"></i></span><span class="v">${t[k] == null ? "–" : Math.round(t[k])}</span></div>`;
    html += `<div class="plabel">this round · judge ${esc(P.judge)}</div>`
      + `<div class="pscore"><span class="big">${t.score == null ? "–" : Math.round(t.score)}</span><span class="k">score</span></div>`
      + PSTATS.map(meter).join("")
      + `<div class="pkv"><span class="k">leash</span><span class="v">${t.leash == null ? "–" : t.leash + " words in the extract prompt"}</span><span class="k">marks</span><span class="v">${t.met} met · ${t.half} half · ${t.missed} missed</span>`
      + `<span class="k">judged</span><span class="v">${t.judged} of ${t.turns} turns</span><span class="k">tokens</span><span class="v">${t.input_tokens} in · ${t.output_tokens} out</span><span class="k">time</span><span class="v">${t.seconds.toFixed(1)}s</span></div>`;
  }
  return html;
}

// the model judge in view: the one picked above the scores, else the game's own
function playJudgeName() {
  return P.judge !== "you" ? P.judge : (P.data && P.data.game.judge) || "";
}

// why a judge's temperature would not go with its call (the same rule as play.ask.applied_temperature)
function tempNotSent(j) {
  if (j.temperature === null || j.temperature === undefined) return "";
  if (j.model.startsWith("claude")) return "not sent: Claude models keep their default";
  if (j.reasoning !== "none") return "not sent: OpenAI takes it only with reasoning none";
  return "";
}

// the right rail's judge: its settings (the standard settings rows), then its calls for this turn and round
function playJudgeSheet() {
  const name = playJudgeName();
  if (!name) return `<div class="pnote">This game has no model judge: pick one in the board's setup.</div>`;
  const j = (P.data.judge_settings || {})[name];
  if (!j) return `<div class="pnote">No judge called ${esc(name)} in games/judges/.</div>`;
  const locked = (P.data.judged || []).includes(name);
  const temp = j.temperature === null ? "off" : j.temperature;
  const tempOpts = [["off", "off"], [0, "0"], [0.3, "0.3"], [0.7, "0.7"], [1, "1"]];
  const why = tempNotSent(j);
  let html = "";
  if (locked) {
    html += `<div class="pkv"><span class="k">model</span><span class="v">${esc(j.model)}</span>`
      + `<span class="k">reasoning</span><span class="v">${esc(j.reasoning)}</span>`
      + `<span class="k">temperature</span><span class="v">${esc(String(temp))}${why ? ` <span class="pv">· ${esc(why)}</span>` : ""}</span></div>`
      + `<div class="pnote">This judge has judged, so it stays as it is. <button class="ppill" data-p="jversion">new version</button></div>`;
  } else {
    const models = (MODELS.includes(j.model) ? MODELS : [...MODELS, j.model]).map((m) => [m, m]);
    const pick = (k, kind) => `data-jset="${k}" data-kind="${kind}"`;
    html += `<div class="cfgs">`
      + settingRow("judge.model", "model", j.model, optionPills(pick("model", "text"), models, j.model), keysMissing(j.model) ? ` <span class="warn">key not set</span>` : "")
      + settingRow("judge.reasoning", "reasoning", j.reasoning, optionPills(pick("reasoning", "text"), LEVELS.map((l) => [l, l]), j.reasoning))
      + settingRow("judge.temperature", "temperature", optionLabel(tempOpts, temp), optionPills(pick("temperature", "temp"), tempOpts, temp), why ? ` <span class="note">not sent</span>` : "")
      + `</div>` + (why ? `<div class="pnote">${esc(why)}.</div>` : "");
    // a judge that has not judged can be deleted: the first press arms it, the second, within 4 seconds, deletes
    const armed = P.clearArmed === "judge:" + name;
    html += `<div class="pdeljudge"><button class="ppill ${armed ? "armed" : ""}" data-p="deljudge" data-v="${esc(name)}">${armed ? "delete judge?" : "delete judge"}</button></div>`;
  }
  // what its calls cost: this turn's, then the whole round's
  const turn = P.tab === "rounds" ? playTurn() : null;
  const c = turn && ((turn.verdicts || {})[name] || {}).call;
  const sent = (x) => (x.temperature === null || x.temperature === undefined ? "not sent" : String(x.temperature));
  if (c) {
    html += `<div class="plabel">this turn's call</div><div class="pkv">`
      + `<span class="k">model</span><span class="v">${esc(c.model)} · ${esc(c.reasoning)}</span>`
      + `<span class="k">temperature</span><span class="v">${esc(sent(c))}</span>`
      + `<span class="k">tokens</span><span class="v">${c.input_tokens ?? "–"} in · ${c.output_tokens ?? "–"} out</span>`
      + `<span class="k">time</span><span class="v">${(c.seconds || 0).toFixed(1)}s</span></div>`;
  }
  const calls = P.round ? P.round.turns.map((t) => ((t.verdicts || {})[name] || {}).call).filter(Boolean) : [];
  if (calls.length) {
    const sum = (k) => calls.reduce((n, x) => n + (x[k] || 0), 0);
    html += `<div class="plabel">this round</div><div class="pkv">`
      + `<span class="k">calls</span><span class="v">${calls.length}</span>`
      + `<span class="k">tokens</span><span class="v">${sum("input_tokens")} in · ${sum("output_tokens")} out</span>`
      + `<span class="k">time</span><span class="v">${sum("seconds").toFixed(1)}s</span></div>`;
  }
  return html;
}

async function playSaveJudge(change) {
  const name = playJudgeName();
  const j = { ...P.data.judge_settings[name] };
  change(j);
  const r = await post(`/api/play/judges/${enc(name)}`, { judge: j });
  if (r.error) return alert(r.error);
  await playRefreshGame();
  renderPlay();
}

// a player's settings as quiet selects: told, then model, reasoning, base and add-on for each tool
function playPlayerFields(p) {
  const opt = (list, on, none) => (none ? [`<option value="" ${!on ? "selected" : ""}>${none}</option>`] : []).concat(list.map((x) => `<option ${x === on ? "selected" : ""}>${esc(x)}</option>`)).join("");
  const names = (tool, section) => ((state.prompts && state.prompts[tool] && state.prompts[tool][section]) || []).map((v) => v.name);
  let out = `<span class="k">told</span><select data-p-pl="told">${opt(["nothing", "record", "kind", "type"], p.told)}</select>`;
  for (const tool of ["transcribe", "extract"]) {
    const x = p.settings[tool];
    out += `<span class="k sect">${tool}</span><span></span>`
      + `<span class="k">model</span><select data-p-pl="${tool}.model">${opt(MODELS, x.model)}</select>`
      + `<span class="k">reasoning</span><select data-p-pl="${tool}.reasoning">${opt(LEVELS, x.reasoning)}</select>`
      + `<span class="k">base</span><select data-p-pl="${tool}.base">${opt(names(tool, "base"), x.base)}</select>`
      + `<span class="k">add-on</span><select data-p-pl="${tool}.addon">${opt(names(tool, "addon"), x.addon, "none")}</select>`;
  }
  return out;
}

async function playSavePlayer(change) {
  const p = structuredClone(P.data.players[P.player]);
  change(p);
  const r = await post(`/api/play/players/${enc(P.player)}`, { player: p });
  if (r.error) return alert(r.error);
  await playLoad(P.name);
  renderPlay();
}

// a verdict is saved whole: every mark of the turn in view, and its note
async function playSaveVerdict(change) {
  const turn = playTurn();
  if (!turn) return;
  if (P.judge !== "you") return;  // only your own marks are changed here
  const v = (turn.verdicts || {}).you || { needs: {}, note: "" };
  const next = { needs: { ...v.needs }, note: v.note || "" };
  change(next);
  turn.verdicts = { ...(turn.verdicts || {}), you: { ...next, judge: "you" } };
  await fetch(`/api/play/rounds/${encodeURIComponent(P.roundId)}/verdict`, {
    method: "POST", body: JSON.stringify({ player: P.player, run: turn.run, needs: next.needs, note: next.note }) });
  await playLoadRound();
  await playRefreshGame();
  renderPlay();
}

async function playClick(e) {
  if (state.workview !== "play") return;
  const tab = e.target.closest("[data-ptab]");
  if (tab) { P.tab = tab.dataset.ptab; remember("play:tab", P.tab); await playLoadLearned(); return renderPlay(); }
  const cfg = e.target.closest("#psheet [data-cfg]");
  if (cfg) { const id = "cfg:" + cfg.dataset.cfg; remember(id, remembered(id, "") === "open" ? "" : "open"); return renderPlay(); }
  const js = e.target.closest("[data-jset]");
  if (js) {
    const raw = js.dataset.value;
    const val = js.dataset.kind === "temp" ? (raw === "off" ? null : Number(raw)) : raw;
    return playSaveJudge((j) => { j[js.dataset.jset] = val; });
  }
  const lt = e.target.closest("[data-ltab]");
  if (lt) { P.ltab = lt.dataset.ltab; remember("play:ltab", P.ltab); return renderPlay(); }
  const el = e.target.closest("[data-p]");
  if (!el) return;
  const v = el.dataset.v;
  switch (el.dataset.p) {
    case "game": await playLoad(v); break;
    case "sample": P.sample = v; remember("play:sample", v); P.n = 1; await playLoadTurn(); break;
    case "player": P.player = v; P.n = 1; await playLoadTurn(); break;
    case "round": P.roundId = v; P.n = 1; await playLoadRound(); break;
    case "try": P.n = Number(v); await playLoadTurn(); break;
    case "open": P.sample = el.dataset.s; P.player = el.dataset.who; P.n = Number(v); P.tab = "rounds"; remember("play:tab", "rounds"); await playLoadTurn(); break;
    case "show": P.show = v; break;
    case "service": await playOpenService(v); P.tab = "board"; break;
    case "closeservice": P.service = ""; break;
    case "add": P.adding = v; renderPlay(); { const i = $("prail").querySelector("[data-p-new]"); if (i) i.focus(); } return;
    case "dropsample": return playSaveGame((g) => { g.samples = g.samples.filter((x) => x !== v); });
    case "pick": return playSaveGame((g) => { const k = el.dataset.k; g[k] = g[k].includes(v) ? g[k].filter((x) => x !== v) : [...g[k], v]; });
    case "addneed": return playSaveService((s) => {
      const taken = new Set(s.needs.map((n) => n.id));
      let i = s.needs.length + 1; while (taken.has(`n${i}`)) i++;
      s.needs.push({ id: `n${i}`, ask: "", level: "record" });
    });
    case "dropneed": return playSaveService((s) => { s.needs.splice(Number(v), 1); });
    case "version": {
      const r = await post(`/api/play/players/${enc(P.player)}/version`);
      if (r.error) return alert(r.error);
      P.player = r.player; await playLoad(P.name);
      break;
    }
    case "judge": P.judge = v; remember("play:judge", v); await playLoadLearned(); break;
    case "keep": await post("/api/play/learned/keep", { text: v }); await playLoadLearned(); break;
    case "dropfind": await post("/api/play/learned/drop", { text: v }); if (P.promoting === v) P.promoting = ""; await playLoadLearned(); break;
    case "promote": P.promoting = P.promoting === v ? "" : v; break;
    case "makepromote": {
      const box = el.closest(".ppromote");
      const r = await post("/api/play/learned/promote", {
        finding: P.promoting, line: box.querySelector("[data-p-line]").value,
        name: box.querySelector("[data-p-addon]").value.trim(), player: box.querySelector("[data-p-from]").value,
      });
      if (r.error) { alert(r.error); return; }
      // the new player joins the game, ready for the next round
      P.promoting = ""; P.player = r.player;
      await playSaveGame((g) => { if (!g.players.includes(r.player)) g.players = [...g.players, r.player]; });
      return;
    }
    case "setjudge": return playSaveGame((g) => { g.judge = v; });
    case "runjudge": {
      const r = await post(`/api/play/rounds/${enc(P.roundId)}/judge`, { judge: P.judge });
      if (r.error) { alert(r.error); break; }
      await playLoadRound();
      await playRefreshGame();  // a quick judge may already be done; a slow one refreshes when it finishes
      break;
    }
    case "tools": remember("play:tools", remembered("play:tools", "open") === "open" ? "closed" : "open"); break;
    case "stats": remember("play:stats", remembered("play:stats", "open") === "open" ? "closed" : "open"); break;
    case "judgesheet": remember("play:judgesheet", remembered("play:judgesheet", "open") === "open" ? "closed" : "open"); break;
    case "jversion": {
      const r = await post(`/api/play/judges/${enc(playJudgeName())}/version`);
      if (r.error) { alert(r.error); break; }
      // the game judges with the new version from now on; the old one keeps its verdicts
      P.judge = r.judge; remember("play:judge", r.judge);
      return playSaveGame((g) => { g.judge = r.judge; });
    }
    case "deljudge": {
      if (P.clearArmed !== "judge:" + v) {
        P.clearArmed = "judge:" + v; clearTimeout(P.clearTimer);
        P.clearTimer = setTimeout(() => { P.clearArmed = ""; renderPlay(); }, 4000);
        break;
      }
      P.clearArmed = "";
      const r = await post(`/api/play/judges/${enc(v)}/delete`);
      if (r.error) { alert(r.error); break; }
      // the game no longer has a model judge: the verdicts that were made stay with the judge they came from
      if (P.judge === v) { P.judge = "you"; remember("play:judge", "you"); }
      await playLoad(P.name);
      break;
    }
    case "clear": {
      if (P.clearArmed !== v) {  // the first press arms it; the second, within 4 seconds, clears
        P.clearArmed = v; clearTimeout(P.clearTimer);
        P.clearTimer = setTimeout(() => { P.clearArmed = ""; renderPlay(); }, 4000);
        break;
      }
      P.clearArmed = "";
      const r = await post(`/api/play/rounds/${enc(v)}/clear`);
      if (r.error) { alert(r.error); break; }
      if (P.roundId === v) P.roundId = "";
      await playLoad(P.name);
      break;
    }
    case "lrail": remember("play:lrail", $("prail").classList.contains("collapsed") ? "open" : "closed"); break;
    case "rrail": remember("play:rrail", $("psheet").classList.contains("collapsed") ? "open" : "closed"); break;
    case "keyfilter": {
      // a header dot is filled while its marks show; the last filled dot stays on, so the key never empties
      const on = P.keyFilter.includes(v);
      if (on && P.keyFilter.length === 1) return;
      P.keyFilter = on ? P.keyFilter.filter((m) => m !== v) : [...P.keyFilter, v];
      break;
    }
    case "mark": return playSaveVerdict((x) => { x.needs[el.dataset.k] = x.needs[el.dataset.k] === v ? undefined : v; if (!x.needs[el.dataset.k]) delete x.needs[el.dataset.k]; });
    case "stop":
      await fetch(`/api/play/rounds/${encodeURIComponent(P.roundId)}/stop`, { method: "POST" });
      await playLoadRound();
      break;
    case "play": {
      const r = await (await fetch(`/api/play/games/${encodeURIComponent(P.name)}/round`, { method: "POST" })).json();
      if (r.error) { alert(r.error); return; }
      await playLoad(P.name); P.roundId = r.round; await playLoadRound(); P.tab = "rounds"; remember("play:tab", "rounds");
      break;
    }
  }
  renderPlay();
}

async function playChange(e) {
  if (state.workview !== "play") return;
  const a = e.target.closest("[data-p-answer]");
  if (a) {
    const [s, n] = a.dataset.pAnswer.split("/");
    const key = P.data.answers[P.sample] = P.data.answers[P.sample] || {};
    key[s] = key[s] || {};
    if (a.value.trim()) key[s][n] = a.value.trim(); else delete key[s][n];
    await fetch(`/api/play/answers/${encodeURIComponent(P.sample)}`, { method: "POST", body: JSON.stringify({ answers: key }) });
    $("prail")._html = null; setHTML($("prail"), playRail());
    return;
  }
  if (e.target.closest("[data-p-note]")) return playSaveVerdict((x) => { x.note = e.target.value; });
  const t = e.target, val = t.value;
  if (t.matches("[data-p-goal]")) return playSaveGame((g) => { g.goal = val.trim(); });
  if (t.matches("[data-p-weight]")) return playSaveGame((g) => { g.weights = { ...(g.weights || {}), [t.dataset.pWeight]: Math.max(0, Number(val) || 0) }; });
  if (t.matches("[data-p-tries]")) return playSaveGame((g) => { g.repeats = Math.max(1, Math.min(20, Number(val) || 1)); });
  if (t.matches("[data-p-about]")) return playSaveService((s) => { s.about = val.trim(); });
  if (t.matches("[data-p-need]")) return playSaveService((s) => { s.needs[Number(t.dataset.pNeed)][t.dataset.f] = t.dataset.f === "ask" ? val.trim() : val; });
  if (t.matches("[data-p-pl]")) return playSavePlayer((p) => {
    const [a, b] = t.dataset.pPl.split(".");
    if (b) p.settings[a][b] = val || null; else p[a] = val;
  });
  if (t.matches("[data-p-new]")) return playCreate(t.dataset.pNew, val.trim());
}

// a new game, service or player: games start empty, services with no needs, players from the run view's settings
async function playCreate(kind, name) {
  P.adding = "";
  if (!name) return renderPlay();
  const taken = kind === "game" ? P.games.map((g) => g.name) : P.lib[kind + "s"];
  if (taken.includes(name)) { alert(`there is already a ${kind} called ${name}`); return renderPlay(); }
  const body = kind === "game" ? { game: { goal: "", services: [], samples: [], players: [], repeats: 3 } }
    : kind === "service" ? { service: { about: "", needs: [] } }
    : { player: { note: "", told: "nothing", settings: structuredClone(state.settings) } };
  if (kind === "player") body.create = true;  // the server refuses a name that is taken
  const r = await post(`/api/play/${kind}s/${enc(name)}`, body);
  if (r.error) { alert(r.error); return renderPlay(); }
  if (kind === "game") await playLoad(name);
  else if (kind === "service") { await playOpenService(name); }
  else { P.player = name; await playLoad(P.name); }
  renderPlay();
}

["main", "prail", "psheet"].forEach((id) => {
  $(id).addEventListener("click", playClick);
  $(id).addEventListener("change", playChange);
});

// the page may already be in the play view when this file loads
if (state.workview === "play") renderAll();
