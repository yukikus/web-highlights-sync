# Contributing

## The most useful bug report

A highlight that fails to re-anchor after the host page re-renders. Include:

```jsonc
{
  "host": "chatgpt.com",
  "containerSelector": "p.TextBase-hXhSqg.Text-lIMP0_",
  "occurrenceIndex": 2,
  "anchorText": "…replace private content with ……",
  "symptom": "highlight lands on the wrong paragraph after regenerate"
}
```

Replace private text with ellipses — the shape of the string (length, inline
spans, leading punctuation) is what matters, not its content.

## Store changes

`data.json` is a live fixture. If you change it, keep these invariants:

1. `schemaVersion` stays `3` unless the loader is updated in the same commit.
2. Every `id` is unique inside its collection.
3. `rev` is `[counter, deviceId]`; bumping the counter is the only way to write.
4. Deletion is a tombstone (`"deleted": true`), never a removed array entry.
5. Records are appended, not reordered — diff noise hides real changes.

Validate before pushing:

```bash
python -c "import json;json.load(open('data.json',encoding='utf-8'));print('ok')"
```

## Extension builds

`extension/version.json` points at the current zip:

```json
{"version":"1.3.4","file":"web-highlights-local.zip"}
```

Bump `version` and replace the zip in the same commit, so the documented install
steps never hand out a stale build.

## Pull requests

- One topic per PR; store churn and code changes in separate commits.
- Say what page you tested against and whether it was a fresh page or a
  re-rendered one.
- No minified-only diffs: ship the source that produces the zip.
