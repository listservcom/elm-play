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

// the whole prompt as the model will get it, drafts included
function composedText(tool) {
  const c = state.settings[tool];
  return [shownText(tool, "base", c.base), ...(c.addon ? [shownText(tool, "addon", c.addon)] : [])]
    .map((s) => s.trim()).join("\n\n") + "\n";
}

// the variants of a part (base or add-ons) with their ids, notes and times
const variantsOf = (tool, part) => (state.prompts[tool] && state.prompts[tool][part]) || [];
const variantNamed = (tool, part, name) => variantsOf(tool, part).find((v) => v.name === name) || null;

// the variant's text, directly under the chips (saved in place)
function variantText(tool, part, name) {
  return `<div class="ptext" contenteditable="true" spellcheck="false" data-edit="${esc(draftKey(tool, part, name))}">${esc(shownText(tool, part, name))}</div>`;
}

// the notes rail: the variants of the part in view (base or add-on), each with its name and notes
// one row per variant of a part: its name, and its notes
function variantRowsHTML(tool, part) {
  return variantsOf(tool, part).map((v) => {
    const key = `${esc(tool)}|${esc(part)}|${esc(v.id)}`;
    return `<div class="nrow">
      <input class="vname" data-rename="${key}" value="${esc(v.name)}" maxlength="60" aria-label="variant name">
      <input class="vnotes" data-vnotes="${key}" value="${esc(v.notes)}" placeholder="notes" aria-label="notes about ${esc(v.name)}">
    </div>`;
  }).join("");
}
function notesRailHTML(tool) {
  const part = state.promptPart === "addon" ? "addon" : "base";
  return railHeadHTML("notes", "data-notes-toggle")
    + `<div class="rail-body">${variantRowsHTML(tool, part) || `<div class="empty">No variants yet.</div>`}</div>`;
}

// the runs that used a variant, from what each run recorded
function usedRuns(tool, part, vid) {
  return state.runs.filter((s) => {
    const used = s.prompts_used && s.prompts_used[tool] && s.prompts_used[tool][part];
    return used && used.id === vid;
  });
}

// the design view's right rail: the notes of the part in view, then the runs that used the selected variant
function designRailHTML(tool) {
  if (tool !== "transcribe" && tool !== "extract") return "";
  const part = state.promptPart === "addon" ? "addon" : "base";
  const current = variantNamed(tool, part, state.settings[tool][part] || "");
  const runs = current ? usedRuns(tool, part, current.id) : [];
  const used = runs.slice(0, 50).map((s) => `<div class="usedrow">${esc(sampleName(s))} · ${esc(s.run)}</div>`).join("");
  return `<div class="dsec"><h3>notes</h3>${variantRowsHTML(tool, part)}</div>`
    + (used ? `<div class="dsec"><h3>used in</h3>${used}</div>` : "");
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
    return `<div class="pwrap detail"><div class="ptabs"><div class="tabs"><span class="plab">prompt</span><span class="vused">${esc([base, adds].filter(Boolean).join(" · "))}</span></div></div>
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
    onVariant && state.workview !== "design" && `<button class="pico ${state.notesRail ? "on" : ""}" data-notes-toggle title="notes">${icon("notebook-pen")}</button>`,
    // clone and delete sit at the far right, after the edit controls
    current && `<button class="pico" data-clone="${key}" title="clone to a new variant">${icon("copy")}</button>`,
    current && `<button class="pico" data-delete="${key}" ${part === "base" && variantsOf(tool, "base").length <= 1 ? "disabled" : ""} title="delete this variant">${icon("trash2")}</button>`,
  ].filter(Boolean).join("");
  const bar = `<div class="ptabs"><div class="tabs">${tabs}${edited}</div><div class="controls">${controls}</div></div>`;
  // the notes rail belongs to the base or add-on in view, so it is not offered on full
  // in the design view the notes sit in the right rail instead
  const shell = (main) => state.workview === "design" ? main : workShellHTML({ main, rail: notesRailHTML(tool), open: state.notesRail && onVariant });
  if (part === "full") return `<div class="pwrap">${bar}${shell(`<pre class="ptext full">${esc(composedText(tool))}</pre>`)}</div>`;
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

// the settings of a tool: its model, reasoning and so on (compress has its own)
function configBody(tool) {
  const c = state.settings[tool];
  if (tool === "compress") {
    return row("longest side", pills("compress.longest_side", "num",
        [[1200, "1200 px"], [1600, "1600 px"], [2400, "2400 px"], [0, "original"]], c.longest_side))
      + row("compression", `<span class="slider"><input type="range" class="range" min="0" max="90" tool="5" value="${c.compression}" data-range><span class="pct">${c.compression}%</span></span>`);
  }
  const models = MODELS.includes(c.model) ? MODELS : [...MODELS, c.model];
  let body = row("model", pills(`${tool}.model`, "text", models.map((m) => [m, m]), c.model)
      + (keysMissing(c.model) ? ` <span class="warn">key not set</span>` : ""))
    + row("reasoning", pills(`${tool}.reasoning`, "text", LEVELS.map((l) => [l, l]), c.reasoning))
    + row("temperature", pills(`${tool}.temperature`, "temp", [["off", "off"], [0, "0"], [0.3, "0.3"], [0.7, "0.7"], [1, "1"]], c.temperature === null ? "off" : (c.temperature ?? 0))
      + (c.temperature !== null && (c.model.startsWith("claude") || c.reasoning !== "none") ? ` <span class="note">not sent</span>` : ""))
    + row("base prompt", pills(`${tool}.base`, "text", variantsOf(tool, "base").map((b) => [b.name, b.name]), c.base))
    + row("add-on", pills(`${tool}.addon`, "text", addonOptions(tool), c.addon || ""));
  if (tool === "transcribe") {
    body += row("re-read", pills("transcribe.retry_unclear", "num", [[0, "off"], [1, "1+ unclear"], [3, "3+"], [5, "5+"]], c.retry_unclear ?? 0));
  }
  if (tool === "extract") {
    body += row("pages", pills("extract.images", "text", [["always", "always"], ["unclear", "when unclear"], ["never", "text only"]], c.images ?? "always"));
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

// the name changes in the file too; the settings and any unsaved text follow it
async function renameVariant(el) {
  const { tool, part, v } = byKey(el.dataset.rename);
  const name = el.value.trim();
  if (!v || !name || name === v.name) { el.value = v ? v.name : ""; return; }
  const res = await fetch(`/api/prompts/${tool}/${part}/${v.id}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }),
  });
  if (!res.ok) { el.value = v.name; return alert((await res.json()).error); }
  for (const t of ["transcribe", "extract"]) if (state.settings[t][part] === v.name) state.settings[t][part] = name;
  const draft = draftKey(tool, part, v.name);
  if (draft in state.drafts) { state.drafts[draftKey(tool, part, name)] = state.drafts[draft]; delete state.drafts[draft]; }
  saveSettings(); saveDrafts();
  await Promise.all([loadStatus(), loadPromptTexts()]);
  $("pane")._html = null;
  renderAll();
}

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

// the notes of one variant: saved when the box loses focus
async function saveNotes(el) {
  const [tool, part, vid] = el.dataset.vnotes.split("|");
  const res = await fetch(`/api/prompts/${tool}/${part}/${encodeURIComponent(vid)}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ notes: el.value }),
  });
  if (!res.ok) return alert((await res.json()).error);
  await loadStatus();
  $("pane")._html = null;
  renderAll();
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

