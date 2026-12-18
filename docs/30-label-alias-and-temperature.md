# 30 · Short labels and temperature

**Labels are `l`.** Node and edge `label` is now aliased to `l` like `s` and `t`, so compact graphs and the
model's answers are shorter. Reading `label` still works, and empty labels are left out. The extract prompt
shows `"l"` in its example shape.

**Temperature.** A setting per step, default 0, chips `off · 0 · 0.3 · 0.7 · 1` in the settings config tab and
the sets gear popup. What the APIs allow:

- OpenAI reasoning models refuse it, so it is only sent when reasoning is `none` (with `effort: none` stated,
  since some models think by default when it is left out).
- Newer Claude models reject any value but their default, so it is never sent to them.

When it is not sent the config tab says "not sent", and digests show `temp N` only if it was really sent.
Not tried against a real model: whether `gpt-6-luna` takes effort `none` is unknown. If it errors, pick `off`.
