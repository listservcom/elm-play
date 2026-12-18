// the studio's prompt view: the drafts, the prompt panel (run record or editor), and the editor's saving.
// Loaded before the page's main script; it uses the page's state and helpers as globals.

const draftKey = (tool, part, name) => `${tool}|${part}|${name}`;
const promptKeys = (tool, part) => (part === "base" ? [state.settings[tool].base] : state.settings[tool].addon ? [state.settings[tool].addon] : []);
// the add-on choices: none, or one of the variants in the add-on section
const addonOptions = (tool) => [["", "none"], ...variantsOf(tool, "addon").map((v) => [v.name, v.name])];
const savedText = (tool, part, name) => (state.texts[tool][part] || {})[name] ?? "";
const shownText = (tool, part, name) => {
  const k = draftKey(tool, part, name);
  return k in state.drafts ? state.drafts[k] : savedText(tool, part, name);
};
const isDirty = (tool, part, name) => {
  const k = draftKey(tool, part, name);
  return k in state.drafts && state.drafts[k].trim() !== savedText(tool, part, name).trim();
};
const partDirty = (tool, part) => promptKeys(tool, part).some((n) => isDirty(tool, part, n));
function saveDrafts() { remember("drafts", JSON.stringify(state.drafts)); }
async function loadPromptTexts() { state.texts = await (await fetch("/api/prompts")).json(); }

// the whole prompt as a run sends it: the saved base, then the saved add-on, joined the way the server composes it
function composedText(tool) {
  const c = state.settings[tool];
  return [savedText(tool, "base", c.base), ...(c.addon ? [savedText(tool, "addon", c.addon)] : [])].join("\n\n") + "\n";
}

// the variants of a part (base or add-ons) with their ids, notes and times
const variantsOf = (tool, part) => (state.prompts[tool] && state.prompts[tool][part]) || [];
const variantNamed = (tool, part, name) => variantsOf(tool, part).find((v) => v.name === name) || null;

// the variant's text, directly under the chips (saved in place)
function variantText(tool, part, name) {
  return `<div class="ptext" contenteditable="true" spellcheck="false" data-edit="${esc(draftKey(tool, part, name))}">${esc(shownText(tool, part, name))}</div>`;
}

// the notes of a variant are one string, a line for each note; the newest note is first
const noteLines = (v) => (v && v.notes ? v.notes.split("\n").filter((x) => x.trim()) : []);
const oneLine = (s) => s.replace(/\s*\n\s*/g, " ").trim();
// the notes rail: the selected variant's name, which edits in place, a + to add a note at the top,
// then one flush line for each note
function notesRailHTML(tool) {
  const part = state.promptPart === "addon" ? "addon" : "base";
  const v = variantNamed(tool, part, state.settings[tool][part] || "");
  if (!v) return `<div class="rail-head"><span>notes</span></div><div class="empty">No variant selected.</div>`;
  const key = `${esc(tool)}|${esc(part)}|${esc(v.id)}`;
  const adding = state.newNote === `${tool}|${part}|${v.id}`
    ? `<div class="nnote" contenteditable="true" spellcheck="false" data-newnote="${key}"></div>` : "";
  const rows = noteLines(v).map((t, i) => `<div class="nnote" contenteditable="true" spellcheck="false" data-note="${key}|${i}">${esc(t)}</div>`).join("");
  const none = !adding && !rows ? `<div class="empty">No notes yet.</div>` : "";
  return `<div class="rail-head nhead"><span class="nname" contenteditable="true" spellcheck="false" data-nrename="${key}">${esc(v.name)}</span>`
    + `<button class="ico ico-s" data-note-add="${key}" title="add a note">${icon("plus")}</button></div>`
    + `<div class="nlist">${adding}${rows}${none}</div>`;
}

// the prompt. In a run it is the record of what that run sent, with the variants it used: read-only.
// In a tool's settings it is the editor: the base or the add-on in use, with their text and notes.
function promptPanel(tool, detail = false) {
  if (detail) {
    const used = state.info && state.info.summary && state.info.summary.prompts_used
      ? state.info.summary.prompts_used[tool] : null;
    const base = used && used.base ? `${used.base.name} [${used.base.id}]` : "";
    const adds = used && used.addon ? `${used.addon.name} [${used.addon.id}]` : "";
    const ran = state.info && state.info.steps[tool] ? state.info.steps[tool].prompt : null;
    return `<div class="pwrap detail"><div class="ptabs"><span class="pt">prompt</span><span class="pv vused">${esc([base, adds].filter(Boolean).join(" · "))}</span></div>
      <pre class="ptext full">${esc(ran ?? "")}</pre></div>`;
  }
  const part = state.promptPart;
  const tabs = [["base", "base"], ["addon", "add-on"], ["full", "full"]]
    .map(([v, name]) => `<button class="tab ${part === v ? "on" : ""}" data-part="${v}">${name}</button>`).join("");
  const onVariant = part !== "full";
  const current = onVariant ? variantNamed(tool, part, state.settings[tool][part] || "") : null;
  const key = current ? `${esc(tool)}|${esc(part)}|${esc(current.id)}` : "";
  const dirty = onVariant && partDirty(tool, part);
  const edited = dirty ? ` <span class="vedit">· draft</span>` : "";
  // the controls depend on the tab: a variant's clone and delete, its edits, and its notes (base and add-on only)
  const controls = [
    onVariant && `<button class="pico ${dirty ? "" : "off"}" data-revert title="undo unsaved edits">${icon("rotate-ccw")}</button>`,
    onVariant && `<button class="pico ${dirty ? "" : "off"}" data-save title="save text">${icon("save")}</button>`,
    // clone and delete sit at the far right, after the edit controls
    current && `<button class="pico" data-clone="${key}" title="clone to a new variant">${icon("copy")}</button>`,
    current && `<button class="pico" data-delete="${key}" ${part === "base" && variantsOf(tool, "base").length <= 1 ? "disabled" : ""} title="delete this variant">${icon("trash2")}</button>`,
    onVariant && `<button class="pico ${state.notesRail ? "on" : ""}" data-notes-toggle title="notes">${icon("notebook-pen")}</button>`,
  ].filter(Boolean).join("");
  const bar = `<div class="ptabs"><div class="tabs">${tabs}${edited}</div><div class="controls">${controls}</div></div>`;
  // the notes rail belongs to the base or add-on in view, so it is not offered on full
  // the notes are in the right rail now, so the prompt's own work shell has no rail
  const shell = (main) => workShellHTML({ main, rail: "", open: false });
  if (part === "full") {
    // unsaved edits are not sent, so the full prompt says so rather than showing them
    const c = state.settings[tool];
    const unsaved = isDirty(tool, "base", c.base) || (c.addon && isDirty(tool, "addon", c.addon));
    const note = unsaved ? `<div class="vedit">unsaved edits are not in what runs send</div>` : "";
    return `<div class="pwrap">${bar}${shell(`${note}<pre class="ptext full">${esc(composedText(tool))}</pre>`)}</div>`;
  }
  let body;
  if (part === "base") {
    const options = variantsOf(tool, "base").map((v) => [v.name, v.name]);
    body = pills(`${tool}.base`, "text", options, state.settings[tool].base) + variantText(tool, "base", state.settings[tool].base);
  } else {
    const addon = state.settings[tool].addon || "";
    body = pills(`${tool}.addon`, "text", addonOptions(tool), addon) + (addon ? variantText(tool, "addon", addon) : "");
  }
  return `<div class="pwrap">${bar}${shell(body)}</div>`;
}

// the one setting row every config view uses: the run's rail, the design's config and the sets' rail.
// Its name, and its value as a chip. The chip opens a drawer under the header with the options; picking
// one keeps the drawer open. The open state is kept per setting.
function settingRow(id, label, shown, drawer, note = "") {
  const open = remembered("cfg:" + id, "") === "open";
  return `<div class="cfg${open ? " open" : ""}">
    <div class="cfg-head"><span class="cfg-lbl">${esc(label)}</span>`
    + `<span class="cfg-val"><button class="cfg-chip" data-cfg="${esc(id)}" aria-expanded="${open}">${esc(shown)}</button>${note}</span></div>`
    + (open ? `<div class="cfg-drawer">${drawer}</div>` : "") + `</div>`;
}
// the options of a setting as pills; pick is the attribute that sets the value (data-set, data-bset ...)
function optionPills(pick, options, current) {
  return `<span class="pills">${options.map(([v, label]) =>
    `<button class="pill ${String(current) === String(v) ? "on" : ""}" ${pick} data-value="${esc(v)}">${esc(label)}</button>`).join("")}</span>`;
}
const optionLabel = (options, current) => {
  const found = options.find(([v]) => String(v) === String(current));
  return found ? found[1] : String(current);
};
// the settings of a tool: its model, reasoning and so on (compress has its own)
function configBody(tool) {
  return `<div class="cfgs">${configRows(tool)}</div>`;
}
function configRows(tool) {
  const c = state.settings[tool];
  const setTo = (path, kind) => `data-set="${path}" data-kind="${kind}"`;
  if (tool === "compress") {
    const sizes = [[1200, "1200 px"], [1600, "1600 px"], [2400, "2400 px"], [0, "original"]];
    return settingRow("compress.longest_side", "longest side", optionLabel(sizes, c.longest_side),
        optionPills(setTo("compress.longest_side", "num"), sizes, c.longest_side))
      + settingRow("compress.compression", "compression", `${c.compression}%`,
        `<span class="slider"><input type="range" class="range" min="0" max="90" value="${c.compression}" data-range><span class="pct">${c.compression}%</span></span>`);
  }
  const models = MODELS.includes(c.model) ? MODELS : [...MODELS, c.model];
  const modelOpts = models.map((m) => [m, m]);
  const levels = LEVELS.map((l) => [l, l]);
  const tempOpts = [["off", "off"], [0, "0"], [0.3, "0.3"], [0.7, "0.7"], [1, "1"]];
  const temp = c.temperature === null ? "off" : (c.temperature ?? 0);
  const addons = addonOptions(tool);
  let body = settingRow(`${tool}.model`, "model", c.model, optionPills(setTo(`${tool}.model`, "text"), modelOpts, c.model),
      keysMissing(c.model) ? ` <span class="warn">key not set</span>` : "")
    + settingRow(`${tool}.reasoning`, "reasoning", c.reasoning, optionPills(setTo(`${tool}.reasoning`, "text"), levels, c.reasoning))
    + settingRow(`${tool}.temperature`, "temperature", optionLabel(tempOpts, temp), optionPills(setTo(`${tool}.temperature`, "temp"), tempOpts, temp),
      c.temperature !== null && (c.model.startsWith("claude") || c.reasoning !== "none") ? ` <span class="note">not sent</span>` : "")
    + settingRow(`${tool}.base`, "base prompt", c.base, optionPills(setTo(`${tool}.base`, "text"), variantsOf(tool, "base").map((b) => [b.name, b.name]), c.base))
    + settingRow(`${tool}.addon`, "add-on", optionLabel(addons, c.addon || ""), optionPills(setTo(`${tool}.addon`, "text"), addons, c.addon || ""));
  if (tool === "transcribe") {
    const retry = [[0, "off"], [1, "1+ unclear"], [3, "3+"], [5, "5+"]];
    body += settingRow("transcribe.retry_unclear", "re-read", optionLabel(retry, c.retry_unclear ?? 0),
      optionPills(setTo("transcribe.retry_unclear", "num"), retry, c.retry_unclear ?? 0));
  }
  if (tool === "extract") {
    const pages = [["always", "always"], ["unclear", "when unclear"], ["never", "text only"]];
    body += settingRow("extract.images", "pages", optionLabel(pages, c.images ?? "always"), optionPills(setTo("extract.images", "text"), pages, c.images ?? "always"));
  }
  return body;
}

function editorHTML(tool) {
  const c = state.settings[tool];
  const title = TOOLS.find((p) => p.key === tool).t;
  const canRun = !!state.info && !state.info.summary.running;
  let stabs = "", body;
  if (tool === "compress") {
    body = configBody(tool);
  } else {
    stabs = ["prompt", "config"].map((t) => `<button class="tab ${state.settingsTab === t ? "on" : ""}" data-stab="${t}">${t}</button>`).join("");
    body = state.settingsTab === "prompt" ? promptPanel(tool) : configBody(tool);
  }
  return `<div class="editor">
      <div class="etitle"><span>${esc(title)}</span>${stabs}
        <button class="play" data-run-here="${tool}" ${canRun ? "" : "disabled"}>${icon("play")}</button></div>
      ${body}
    </div>`;
}

// a name that is not taken in this part: "name copy", then "name copy 2", and so on
function variantCopyName(tool, part, base) {
  const taken = new Set(variantsOf(tool, part).map((x) => x.name.toLowerCase()));
  let name = `${base.slice(0, 50)}`, n = 2;
  while (taken.has(name.toLowerCase())) name = `${base.slice(0, 50)} ${n++}`;
  return name;
}

// the variant's text as it shows, with its id and part, from a "tool|part|id" key
const byKey = (key) => {
  const [tool, part, vid] = key.split("|");
  return { tool, part, vid, v: variantsOf(tool, part).find((x) => x.id === vid) || null };
};

async function cloneVariant(key) {
  const { tool, part, v } = byKey(key);
  if (!v) return;
  const name = variantCopyName(tool, part, `${v.name} copy`);
  const res = await fetch(`/api/prompts/${tool}/${part}`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, text: shownText(tool, part, v.name), notes: v.notes }),
  });
  if (!res.ok) return alert((await res.json()).error);
  if (part === "base") state.settings[tool].base = name;   // the clone is the one in use
  else state.settings[tool].addon = name;
  saveSettings();
  await Promise.all([loadStatus(), loadPromptTexts()]);
  $("pane")._html = null;
  renderAll();
}

// the name changes in the file too; the settings and any unsaved text follow it. From the notes header or the rail.
async function renameKey(key, value) {
  const { tool, part, v } = byKey(key);
  const name = oneLine(value);
  if (!v || !name || name === v.name) { $("pane")._html = null; return renderAll(); }
  const res = await fetch(`/api/prompts/${tool}/${part}/${v.id}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }),
  });
  if (!res.ok) { $("pane")._html = null; renderAll(); return alert((await res.json()).error); }
  for (const t of ["transcribe", "extract"]) if (state.settings[t][part] === v.name) state.settings[t][part] = name;
  const draft = draftKey(tool, part, v.name);
  if (draft in state.drafts) { state.drafts[draftKey(tool, part, name)] = state.drafts[draft]; delete state.drafts[draft]; }
  saveSettings(); saveDrafts();
  await Promise.all([loadStatus(), loadPromptTexts()]);
  $("pane")._html = null;
  renderAll();
}
function renameVariant(el) { return renameKey(el.dataset.rename, el.value); }
function nameDone(el) { return renameKey(el.dataset.nrename, el.textContent); }

// the variant leaves the list; its file waits in _archive/. A base in use hands over to another base;
// an add-on in use switches off. The last base cannot be deleted.
async function deleteVariant(key) {
  const { tool, part, v } = byKey(key);
  const others = variantsOf(tool, part).filter((x) => v && x.id !== v.id);
  if (!v || (part === "base" && !others.length)) return;
  const res = await fetch(`/api/prompts/${tool}/${part}/${v.id}`, { method: "DELETE" });
  if (!res.ok) return alert((await res.json()).error);
  for (const t of ["transcribe", "extract"]) {
    if (state.settings[t][part] === v.name) state.settings[t][part] = part === "base" ? others[0].name : null;
  }
  delete state.drafts[draftKey(tool, part, v.name)];
  saveSettings(); saveDrafts();
  await Promise.all([loadStatus(), loadPromptTexts()]);
  $("pane")._html = null;
  renderAll();
}

// save the text that was edited, variant by variant: each one that changed is written in place
async function savePart(tool = promptTool(), part = state.promptPart) {
  for (const name of promptKeys(tool, part)) {
    if (!isDirty(tool, part, name)) continue;
    const res = await fetch(`/api/prompts/${tool}/${part}/${encodeURIComponent(name)}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: state.drafts[draftKey(tool, part, name)] }),
    });
    if (!res.ok) return alert((await res.json()).error);
  }
  for (const name of promptKeys(tool, part)) delete state.drafts[draftKey(tool, part, name)];
  saveDrafts();
  await Promise.all([loadPromptTexts(), loadStatus()]);
  $("pane")._html = null;
  renderAll();
}

// leaving the editor saves its unsaved text: a press outside it, or the page closing
// the tool whose prompt is open: the editor's, or the design view's (none in the run view)
function openPromptTool() {
  return state.editing || (state.workview === "design" ? state.designTool : null);
}
function promptTool() { return openPromptTool() || state.tool; }

function editorLeaving(target) {
  const tool = openPromptTool();
  if (!tool || (target && target.closest && target.closest(".editor"))) return;
  for (const part of ["base", "addon"]) {
    if (partDirty(tool, part)) savePart(tool, part);
  }
}
window.addEventListener("pagehide", () => {
  const tool = openPromptTool();
  if (!tool) return;
  for (const part of ["base", "addon"]) for (const name of promptKeys(tool, part)) {
    if (!isDirty(tool, part, name)) continue;
    fetch(`/api/prompts/${tool}/${part}/${encodeURIComponent(name)}`, {
      method: "POST", keepalive: true, headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: state.drafts[draftKey(tool, part, name)] }),
    });
  }
});

// a note line edited in place: saved when it loses focus; an empty line is removed
async function saveNoteLines(key, lines) {
  const { tool, part, v } = byKey(key);
  const res = await fetch(`/api/prompts/${tool}/${part}/${encodeURIComponent(v.id)}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ notes: lines.join("\n") }),
  });
  if (!res.ok) return alert((await res.json()).error);
  await loadStatus();
  $("pane")._html = null;
  renderAll();
}
function editNoteDone(el) {
  const at = el.dataset.note.lastIndexOf("|");
  const key = el.dataset.note.slice(0, at), idx = Number(el.dataset.note.slice(at + 1));
  const lines = noteLines(byKey(key).v);
  const text = oneLine(el.textContent);
  if (text === (lines[idx] || "")) return;
  if (text) lines[idx] = text; else lines.splice(idx, 1);
  saveNoteLines(key, lines);
}
function addNoteDone(el) {
  const text = oneLine(el.textContent);
  state.newNote = null;
  if (!text) return renderAll();
  const key = el.dataset.newnote;
  saveNoteLines(key, [text, ...noteLines(byKey(key).v)]);
}

function revertPart() {
  const tool = promptTool(), part = state.promptPart;
  for (const name of promptKeys(tool, part)) delete state.drafts[draftKey(tool, part, name)];
  saveDrafts();
  $("pane")._html = null; // typed text is not in the cache, so redraw the pane
  renderAll();
}

function saveSettings() { remember("settings", JSON.stringify(state.settings)); }
function setSetting(path, value) {
  const [tool, field] = path.split(".");
  state.settings[tool][field] = value;
  saveSettings(); renderAll();
}

