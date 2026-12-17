// the studio's runs view: the file and run lists, choosing and running a file, the list's drawing, and archiving.
// Loaded before the page's main script; it uses the page's state and helpers as globals.
// The click handler, the filter and the swipe gestures stay in the page, where they wire the whole main area.

// batch runs stay out of the list, unless one of them is the run picked for the file
function runsOf(file) {
  return state.runs.filter((s) => sampleName(s) === file && (!s.batch || state.selectedRuns[file] === s.run));
}

// the run shown for a file: the one picked for it, or else its newest run
function runForFile(file) {
  const picked = state.selectedRuns[file];
  if (picked && (state.runs.some((s) => s.run === picked) || picked === state.run)) return picked;
  const mine = runsOf(file);
  return mine.length ? mine[0].run : null;
}

// load the run that the selected file should show
async function syncMain() {
  if (state.main === "archive") return;
  const target = state.file ? runForFile(state.file) : null;
  if (!target) { state.run = null; state.info = null; return; }
  if (target !== state.run || !state.info) await loadRun(target);
}

function remember_selected() { remember("selectedRuns", JSON.stringify(state.selectedRuns)); }

async function chooseRun(file, name) {
  await loadRuns();
  keep("main", "run"); keep("file", file);
  state.selectedRuns[file] = name; remember_selected();
  state.run = null; state.info = null;
  await syncMain(); renderAll();
}

async function selectFile(file) {
  keep("file", file); keep("main", "run");
  await syncMain(); renderAll();
}

// run a file from the start, with the settings you have now
async function runFile(name) {
  const res = await fetch("/api/runs", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sample: name, settings: state.settings }) });
  const got = await res.json();
  if (!res.ok) return alert(got.error);
  await loadStatus();
  await chooseRun(name, got.run);
}

// the archive toggle shows only when something is archived; the restore and delete icons show while in it
let deleteArmed = null;
function drawArchiveHeader(filesMode) {
  if (!state.archivedFiles.length) state.railArchive = false;  // an empty archive is the active list
  const toggle = $("archtoggle"), inArchive = filesMode && state.railArchive;
  toggle.hidden = !filesMode || !state.archivedFiles.length;
  toggle.classList.toggle("on", inArchive);
  setHTML(toggle, icon("archive")); toggle.title = "Archived";
  $("restoreall").hidden = !inArchive; $("deleteall").hidden = !inArchive;
  setHTML($("restoreall"), icon("archive-restore")); $("restoreall").title = "Restore all";
  setHTML($("deleteall"), icon("trash2"));
  $("deleteall").title = deleteArmed ? "Press again to delete all archived" : "Delete all archived";
  $("deleteall").classList.toggle("armed", !!deleteArmed);
}

// an archived file, drawn with the same size and layout as an active one; its controls are hidden but keep their space
function archivedFileRow(name) {
  const n = state.archived.filter((s) => sampleName(s) === name).length;
  const hidden = `style="visibility:hidden" aria-hidden="true"`;
  return `<div class="swipe" data-swipe="${esc(name)}" data-kind="sample">
    <div class="behind">${icon("trash2")}</div>
    <div class="behind right">${icon("archive-restore")}</div>
    <div class="face file archived">
      <div class="ftext">
        <div class="name">${esc(name)}</div>
        <div class="when">${n} run${n === 1 ? "" : "s"} · archived</div>
      </div>
      <div class="frail" ${hidden}>
        ${iconButton("eye", "s", "tabindex=\"-1\"", "file-eye")}
        ${iconButton("play", "s", "tabindex=\"-1\"", "file-play")}
      </div></div>
  </div>`;
}

async function restoreAll() {
  for (const name of [...state.archivedFiles]) {  // a file brings its archived runs back with it
    await fetch(`/api/archived-samples/${encodeURIComponent(name)}/restore`, { method: "POST" });
  }
  for (const s of [...state.archived]) {
    await fetch(`/api/archive/${encodeURIComponent(s.run)}/restore`, { method: "POST" });
  }
  await Promise.all([loadRuns(), loadArchive(), loadStatus()]);
  renderAll();
}

async function deleteAllArchived() {
  await fetch("/api/archive", { method: "DELETE" });
  await Promise.all([loadArchive(), loadRuns()]);
  renderAll();
}

function runRow(s) {
  return `
    <div class="swipe" ${s.running ? "" : `data-swipe="${esc(s.run)}" data-kind="run"`}>
      <div class="behind">${icon("archive")}</div>
      <div class="face run ${s.run === state.run ? "on" : ""}" data-run="${esc(s.run)}">
        <div class="name">${esc(sampleName(s))}<span class="when">${esc(when(s))}</span></div>
        <div class="how">${esc(how(s.settings))}</div>
        <div class="found">${found(s)}</div>
        <button class="x" data-archive="${esc(s.run)}" ${s.running ? "disabled" : ""}>${icon("x")}</button>
      </div>
    </div>`;
}

function drawRuns() {
  const sets = state.appMode === "sets";
  $("rail").classList.toggle("sets", sets);
  $("rail").classList.toggle("building", sets && state.setEditing);
  $("runs").className = sets ? (state.setEditing ? "sets" : "sets list") : "";
  setHTML($("appmode"), icon("layers"));
  $("appmode").classList.toggle("on", sets);
  const filesMode = state.railMode === "files";
  // the second toggle: files or runs in samples, sets or batches in sets
  $("mode").title = sets ? "Sets / Batches" : "Files / Runs";
  setHTML($("mode"), icon(sets ? (state.setRail === "batches" ? "list" : "file") : filesMode ? "file" : "list"));
  if (sets) return state.setEditing ? drawSetBuilder() : state.setRail === "batches" ? drawBatchList() : drawSetList();
  const word = $("filter").value.toLowerCase();
  let html;
  if (filesMode && state.railArchive && state.archivedFiles.length) {  // archive: only the files that can be restored or deleted
    const names = state.archivedFiles.filter((n) => !word || n.toLowerCase().includes(word));
    html = names.map(archivedFileRow).join("") || `<div class="empty">No archived files match.</div>`;
  } else if (filesMode) {
    const names = state.samples.filter((n) => !word || n.toLowerCase().includes(word));
    html = names.length ? names.map((name) => {
      const mine = runsOf(name);
      const last = mine.length ? `last ${when(mine[0])}` : "no runs yet";
      return `<div class="swipe" data-swipe="${esc(name)}" data-kind="file">
        <div class="behind">${icon("archive")}</div>
        <div class="face file ${state.file === name ? "on" : ""}" data-file="${esc(name)}">
          <div class="ftext">
            <div class="name">${esc(name)}</div>
            <div class="when">${mine.length} run${mine.length === 1 ? "" : "s"} · ${last}</div>
          </div>
          <div class="frail">
            ${iconButton("eye", "s", `data-eye="${esc(name)}"`, "file-eye")}
            ${iconButton("play", "s", `data-fplay="${esc(name)}"`, "file-play")}
          </div></div>
      </div>`;
    }).join("") : `<div class="empty">${state.samples.length ? "No files match." : "No files yet. Drop one here, or press +."}</div>`;
  } else if (!state.file) {
    html = `<div class="empty">Pick a file to see its runs.</div>`;
  } else {
    const all = runsOf(state.file);
    const shown = all.filter((s) => !word || JSON.stringify(s).toLowerCase().includes(word));
    html = `<div class="sub">${esc(state.file)}</div>` + (shown.length ? shown.map(runRow).join("")
      : `<div class="empty">${all.length ? "No runs match." : "No runs for this file yet."}</div>`);
  }
  setHTML($("runs"), html);
  drawArchiveHeader(filesMode);
}

// swipe left on a file: its runs are archived, and the file leaves the list (kept under work/archived-samples/).
// A file with a run still going stays put, so that run can finish.
async function archiveFile(name) {
  await loadRuns();
  const busy = runsOf(name).some((s) => s.running);
  for (const s of runsOf(name)) {
    if (s.running) continue;
    await fetch(`/api/runs/${encodeURIComponent(s.run)}/archive`, { method: "POST" });
  }
  if (!busy) await fetch(`/api/samples/${encodeURIComponent(name)}/archive`, { method: "POST" });
  delete state.selectedRuns[name]; remember_selected();
  if (!busy && state.file === name) keep("file", null);
  await Promise.all([loadRuns(), loadArchive(), loadStatus()]);
  await syncMain();
  renderAll();
}

async function archiveRun(name) {
  const mine = state.runs.find((s) => s.run === name);
  if (mine && state.selectedRuns[sampleName(mine)] === name) {
    delete state.selectedRuns[sampleName(mine)]; remember_selected();
  }
  await fetch(`/api/runs/${encodeURIComponent(name)}/archive`, { method: "POST" });
  await Promise.all([loadRuns(), loadArchive()]);
  await syncMain();
  renderAll();
}

async function deleteArchivedSample(name) {
  await fetch(`/api/archived-samples/${encodeURIComponent(name)}`, { method: "DELETE" });
  await loadArchive();
  renderAll();
}

async function restoreArchived(name) {
  await fetch(`/api/archive/${encodeURIComponent(name)}/restore`, { method: "POST" });
  await Promise.all([loadRuns(), loadArchive(), loadStatus()]);
  await syncMain();
  renderAll();
}

async function restoreSample(name) {
  await fetch(`/api/archived-samples/${encodeURIComponent(name)}/restore`, { method: "POST" });
  await Promise.all([loadStatus(), loadArchive()]);
  renderAll();
}

async function deleteArchived(name) {
  await fetch(`/api/archive/${encodeURIComponent(name)}`, { method: "DELETE" });
  await loadArchive();
  renderAll();
}
