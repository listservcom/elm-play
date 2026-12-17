# 55: prompt layout (decided) and manifest idea (proposal)

## Decided: prompt sections and variants
Each step has named sections. Each section is a folder with an index and one `.md` per variant:

    prompts/<step>/<section>/index.json
    prompts/<step>/<section>/<name>.md

- A **variant** is one section's prompt text (the `.md`). It is an attribute-rich entry in the index, not a section.
- `index.json` maps a stable id to the variant's fields:
  `{"v_4f1a": {"name": "...", "file": "...md", "notes": "...", "created_at": "...Z", "updated_at": "...Z"}}`
  Ids are generated and never change. Names are unique within the section and can change (renaming updates the index and the file together). `notes` is free text about the variant. `updated_at` changes when text or notes change, not when opened.
- A **section reference** points at a variant by id: `{"section": "base", "variant": "v_4f1a"}`.
- The order of sections comes from the step (or system), not from any file.
- A section left out of a prompt is skipped. An empty variant file is not the same as leaving it out.
- The loader reports a `.md` with no index entry, or an index entry with no file.
- Local read and write only, for now.

Not decided (kept open on purpose): how a prompt is assembled, how prompts are versioned, how a step picks its prompt, and whether a prompt can name a section its step doesn't define.

## Proposal (not a decision): named manifests of variants
Later, a named manifest could group variants for a use case (e.g. a receipt set) by referencing each variant by id. A manifest would refer to variants only, never copy their text, so the same variant can sit in several manifests. Nothing is built for this yet.
