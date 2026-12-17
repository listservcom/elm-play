// the studio's prompt view: the drafts, the prompt panel (run record or editor), and the editor's saving.
// Loaded before the page's main script; it uses the page's state and helpers as globals.

const draftKey = (step, part, name) => `${step}|${part}|${name}`;
const promptKeys = (step, part) => (part === "base" ? [state.settings[step].base] : state.settings[step].addons);
const savedText = (step, part, name) => (state.texts[step][part] || {})[name] ?? "";
const shownText = (step, part, name) => {
  const k = draftKey(step, part, name);
  return k in state.drafts ? state.drafts[k] : savedText(step, part, name);
};
const isDirty = (step, part, name) => {
  const k = draftKey(step, part, name);
  return k in state.drafts && state.drafts[k].trim() !== savedText(step, part, name).trim();
};
const partDirty = (step, part) => promptKeys(step, part).some((n) => isDirty(step, part, n));
function saveDrafts() { remember("drafts", JSON.stringify(state.drafts)); }
async function loadPromptTexts() { state.texts = await (await fetch("/api/prompts")).json(); }

// the whole prompt as the model will get it, drafts included
function composedText(step) {
  const c = state.settings[step];
  return [shownText(step, "base", c.base), ...c.addons.map((a) => shownText(step, "addons", a))]
    .map((s) => s.trim()).join("\n\n") + "\n";
}

// the variants of a part (base or add-ons) with their ids, notes and times
const variantsOf = (step, part) => (state.prompts[step] && state.prompts[step][part]) || [];
const variantNamed = (step, part, name) => variantsOf(step, part).find((v) => v.name === name) || null;

// the bar for a new variant: a name, then a plus. A new add-on is switched on, so its text shows straight away.
function newVariantBar(part) {
  return `<div class="vrow"><input class="vname" data-newname maxlength="60" value="${esc(state.newName)}" aria-label="new variant name">`
    + `<button class="pico" data-newvariant="${part}" title="add a variant">${icon("plus")}</button></div>`;
}

// one variant in use: its text (saved in place) and its notes (saved when you leave the notes box)
function variantBlock(step, part, name) {
  const v = variantNamed(step, part, name);
  const notes = v ? v.notes : "";
  return `<div class="plabel">${esc(name)}</div>
    <div class="ptext" contenteditable="true" spellcheck="false" data-edit="${esc(draftKey(step, part, name))}">${esc(shownText(step, part, name))}</div>
    <input class="vnotes" data-vnotes="${esc(step)}|${esc(part)}|${esc(v ? v.id : "")}" value="${esc(notes)}" aria-label="notes about ${esc(name)}">`;
}

// the prompt. In a run it is the record of what that run sent, with the variants it used: read-only.
// In a step's settings it is the editor: the base or the add-ons in use, with their text and notes.
function promptPanel(step, detail = false) {
  if (detail) {
    const used = state.info && state.info.summary && state.info.summary.prompts_used
      ? state.info.summary.prompts_used[step] : null;
    const base = used && used.base ? `${used.base.name} [${used.base.id}]` : "";
    const adds = used && used.addons ? used.addons.map((a) => `${a.name} [${a.id}]`).join(" + ") : "";
    const ran = state.info && state.info.steps[step] ? state.info.steps[step].prompt : null;
    return `<div class="pwrap detail"><div class="ptabs"><div class="tabs"><span class="plab">prompt</span><span class="vused">${esc([base, adds].filter(Boolean).join(" · "))}</span></div></div>
      <pre class="ptext full">${esc(ran ?? "")}</pre></div>`;
  }
  const part = state.promptPart;
  const tabs = [["base", "base"], ["addons", "add-ons"], ["full", "full"]]
    .map(([v, name]) => `<button class="tab ${part === v ? "on" : ""}" data-part="${v}">${name}</button>`).join("");
  const dirty = part !== "full" && partDirty(step, part);
  const edited = dirty ? ` <span class="vedit">· edited</span>` : "";
  const bar = `<div class="ptabs"><div class="tabs">${tabs}${edited}</div><div class="controls">
      <button class="pico ${dirty ? "" : "off"}" data-revert title="undo unsaved edits">${icon("rotate-ccw")}</button>
      <button class="pico ${dirty ? "" : "off"}" data-save title="save text">${icon("save")}</button></div></div>`;
  if (part === "full") return `<div class="pwrap">${bar}<pre class="ptext full">${esc(composedText(step))}</pre></div>`;
  let body;
  if (part === "base") {
    const options = variantsOf(step, "base").map((v) => [v.name, v.name]);
    body = `${pills(`${step}.base`, "text", options, state.settings[step].base)}`
      + variantBlock(step, "base", state.settings[step].base);
  } else {
    const names = variantsOf(step, "addons").map((v) => v.name);
    body = `${addonPills(`${step}.addons`, names, state.settings[step].addons)}`
      + state.settings[step].addons.map((n) => variantBlock(step, "addons", n)).join("");
  }
  return `<div class="pwrap">${bar}${body}${newVariantBar(part)}</div>`;
}

function editorHTML(step) {
  const c = state.settings[step];
  const title = STEPS.find((p) => p.key === step).t;
  const canRun = !!state.info && !state.info.summary.running;
  let stabs = "", body;
  if (step === "compress") {
    body = row("longest side", pills("compress.longest_side", "num",
        [[1200, "1200 px"], [1600, "1600 px"], [2400, "2400 px"], [0, "original"]], c.longest_side))
      + row("compression", `<span class="slider"><input type="range" class="range" min="0" max="90" step="5" value="${c.compression}" data-range><span class="pct">${c.compression}%</span></span>`);
  } else {
    stabs = ["prompt", "config"].map((t) => `<button class="tab ${state.settingsTab === t ? "on" : ""}" data-stab="${t}">${t}</button>`).join("");
    if (state.settingsTab === "prompt") {
      body = promptPanel(step);
    } else {
      const models = MODELS.includes(c.model) ? MODELS : [...MODELS, c.model];
      body = row("model", pills(`${step}.model`, "text", models.map((m) => [m, m]), c.model)
          + (keysMissing(c.model) ? ` <span class="warn">key not set</span>` : ""))
        + row("reasoning", pills(`${step}.reasoning`, "text", LEVELS.map((l) => [l, l]), c.reasoning))
        + row("temperature", pills(`${step}.temperature`, "temp", [["off", "off"], [0, "0"], [0.3, "0.3"], [0.7, "0.7"], [1, "1"]], c.temperature === null ? "off" : (c.temperature ?? 0))
          + (c.temperature !== null && (c.model.startsWith("claude") || c.reasoning !== "none") ? ` <span class="note">not sent</span>` : ""))
        + row("base prompt", pills(`${step}.base`, "text", variantsOf(step, "base").map((b) => [b.name, b.name]), c.base))
        + row("add-ons", addonPills(`${step}.addons`, variantsOf(step, "addons").map((a) => a.name), c.addons));
      if (step === "transcribe") {
        body += row("re-read", pills("transcribe.retry_unclear", "num", [[0, "off"], [1, "1+ unclear"], [3, "3+"], [5, "5+"]], c.retry_unclear ?? 0));
      }
      if (step === "extract") {
        body += row("pages", pills("extract.images", "text", [["always", "always"], ["unclear", "when unclear"], ["never", "text only"]], c.images ?? "always"));
      }
    }
  }
  return `<div class="editor">
      <div class="etitle"><span>${esc(title)}</span>${stabs}
        <button class="play" data-run-here="${step}" ${canRun ? "" : "disabled"}>${icon("play")}</button></div>
      ${body}
    </div>`;
}

// save the text that was edited, variant by variant: each one that changed is written in place
async function savePart() {
  const step = state.editing || state.step, part = state.promptPart;
  for (const name of promptKeys(step, part)) {
    if (!isDirty(step, part, name)) continue;
    const res = await fetch(`/api/prompts/${step}/${part}/${encodeURIComponent(name)}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: state.drafts[draftKey(step, part, name)] }),
    });
    if (!res.ok) return alert((await res.json()).error);
  }
  for (const name of promptKeys(step, part)) delete state.drafts[draftKey(step, part, name)];
  saveDrafts();
  await Promise.all([loadPromptTexts(), loadStatus()]);
  $("pane")._html = null;
  renderAll();
}

// the notes of one variant: saved when the box loses focus
async function saveNotes(el) {
  const [step, part, vid] = el.dataset.vnotes.split("|");
  const res = await fetch(`/api/prompts/${step}/${part}/${encodeURIComponent(vid)}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ notes: el.value }),
  });
  if (!res.ok) return alert((await res.json()).error);
  await loadStatus();
  $("pane")._html = null;
  renderAll();
}

function revertPart() {
  const step = state.editing || state.step, part = state.promptPart;
  for (const name of promptKeys(step, part)) delete state.drafts[draftKey(step, part, name)];
  saveDrafts();
  $("pane")._html = null; // typed text is not in the cache, so redraw the pane
  renderAll();
}

// a new variant, with the typed name and empty text. It is then the base in use, or a switched-on add-on
async function newVariant(part) {
  const step = state.editing || state.step;
  const name = state.newName.trim();
  if (!name) return;
  const res = await fetch(`/api/prompts/${step}/${part}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, text: "" }),
  });
  if (!res.ok) return alert((await res.json()).error);
  state.newName = "";
  if (part === "base") state.settings[step].base = name;
  else if (!state.settings[step].addons.includes(name)) state.settings[step].addons = [...state.settings[step].addons, name];
  saveSettings();
  await Promise.all([loadStatus(), loadPromptTexts()]);
  $("pane")._html = null;
  renderAll();
}

function saveSettings() { remember("settings", JSON.stringify(state.settings)); }
function setSetting(path, value) {
  const [step, field] = path.split(".");
  state.settings[step][field] = value;
  saveSettings(); renderAll();
}
function toggleAddon(path, name) {
  const [step] = path.split(".");
  const list = state.settings[step].addons;
  state.settings[step].addons = list.includes(name) ? list.filter((a) => a !== name) : [...list, name];
  saveSettings(); renderAll();
}

