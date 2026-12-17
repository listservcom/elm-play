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

// the popups under a version button: a list to choose from, or a box to name a new version
function versionPop(part, v) {
  if (state.vpop.mode === "save") return `<div class="vpop">
      <div class="vrow"><input class="vname" data-vname maxlength="40" placeholder="version name" value="${esc(state.vname)}"><button class="pico" data-vsubmit>${icon("check")}</button></div>
      ${state.verror ? `<div class="warn">${esc(state.verror)}</div>` : ""}</div>`;
  return `<div class="vpop">${v.names.map((n) => `<button class="vitem ${n === v.current ? "on" : ""}" data-vuse="${esc(n)}">${esc(n)}</button>`).join("")}</div>`;
}

// the prompt. In a run it is the record of what that run sent: read-only, with the versions it used.
// In a step's settings it is the editor: saving changes the selected version, which every later run uses.
function promptPanel(step, detail = false) {
  const part = state.promptPart;
  if (detail) {
    const ran = state.info && state.info.steps[step] ? state.info.steps[step].prompt : null;
    const used = state.info && state.info.summary && state.info.summary.prompt_versions
      ? state.info.summary.prompt_versions[step] || {} : {};
    const usedText = Object.entries(used).map(([p, n]) => `${p === "base" ? "base" : "add-ons"} ${n || "none"}`).join(" · ");
    return `<div class="pwrap detail"><div class="ptabs"><div class="tabs"><span class="plab">prompt</span><span class="vused">${esc(usedText)}</span></div></div>
      <pre class="ptext full">${esc(ran ?? "")}</pre></div>`;
  }
  const dirty = part !== "full" && partDirty(step, part);
  const tabs = [["base", "base"], ["addons", "add"], ["full", "full"]]
    .map(([v, name]) => `<button class="tab ${part === v ? "on" : ""}" data-part="${v}">${name}</button>`).join("");
  const vinfo = part !== "full" ? ((state.prompts[step].versions || {})[part] || null) : null;
  const edited = dirty ? ` <span class="vedit">· edited</span>` : "";
  const vbtn = vinfo ? `<button class="vbtn" data-vpop="${part}" title="the version the next run uses" ${vinfo.names.length > 1 ? "" : "disabled"}><span class="vdot"></span>${esc(vinfo.current || "no version")}${edited}</button>` : "";
  const vsaveBtn = part !== "full" ? `<button class="pico" data-vsave="${part}" title="save as a new version">${icon("up-from-line")}</button>` : "";
  const pop = vinfo && state.vpop && state.vpop.part === part ? versionPop(part, vinfo) : "";
  const bar = `<div class="ptabs"><div class="tabs">${vbtn}${tabs}</div><div class="controls">
      <button class="pico ${dirty ? "" : "off"}" data-revert title="undo unsaved edits">${icon("rotate-ccw")}</button>
      <button class="pico ${dirty ? "" : "off"}" data-save title="save to the selected version">${icon("save")}</button>${vsaveBtn}</div>${pop}</div>`;
  const editable = (k) => `<div class="ptext" contenteditable="true" spellcheck="false" data-edit="${esc(k)}">`;
  let text;
  if (part === "full") {
    text = `<pre class="ptext full">${esc(composedText(step))}</pre>`;
  } else if (part === "base") {
    const n = state.settings[step].base;
    text = `${editable(draftKey(step, "base", n))}${esc(shownText(step, "base", n))}</div>`;
  } else {
    text = state.settings[step].addons.map((n) => `<div class="plabel">${esc(n)}</div>
      ${editable(draftKey(step, "addons", n))}${esc(shownText(step, "addons", n))}</div>`).join("");
  }
  return `<div class="pwrap">${bar}${text}</div>`;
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
        + row("base prompt", pills(`${step}.base`, "text", state.prompts[step].base.map((b) => [b, b]), c.base))
        + row("add-ons", addonPills(`${step}.addons`, state.prompts[step].addons, c.addons));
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

// save the edits: they go into the selected version (what the next run uses). A new version passes
// toVersion false, so the version it was made from keeps its text.
async function savePart(toVersion = true) {
  const step = state.editing || state.step, part = state.promptPart;
  for (const name of promptKeys(step, part)) {
    if (!isDirty(step, part, name)) continue;
    const res = await fetch(`/api/prompts/${step}/${part}/${encodeURIComponent(name)}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: state.drafts[draftKey(step, part, name)] }),
    });
    if (!res.ok) return alert((await res.json()).error);
  }
  if (toVersion && part !== "full") {
    const res = await fetch(`/api/prompt-versions/${step}/${part}/current`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    if (!res.ok) return alert((await res.json()).error);
  }
  for (const name of promptKeys(step, part)) delete state.drafts[draftKey(step, part, name)];
  saveDrafts();
  await loadPromptTexts();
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

// a new version: unsaved edits are saved first, so the version holds what is on the page
async function saveVersion() {
  const { part } = state.vpop, step = state.step;
  if (partDirty(step, part)) await savePart(false);
  const res = await fetch(`/api/prompt-versions/${step}/${part}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: state.vname }) });
  const got = await res.json();
  if (!res.ok) {
    state.verror = got.error; renderAll();
    requestAnimationFrame(() => { const box = document.querySelector("[data-vname]"); if (box) box.focus(); });
    return;
  }
  state.vpop = null; state.verror = null; state.vname = "";
  await loadStatus();
  renderAll();
}

// the chosen version becomes the live prompt, so the next run uses it
async function useVersion(name) {
  const { part } = state.vpop, step = state.step;
  const res = await fetch(`/api/prompt-versions/${step}/${part}/use`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
  if (!res.ok) return alert((await res.json()).error);
  for (const k of Object.keys(state.drafts)) if (k.startsWith(`${step}|${part}|`)) delete state.drafts[k];
  saveDrafts();
  state.vpop = null;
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

