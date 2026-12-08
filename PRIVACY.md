# Privacy and data notes

## What `data.json` in this repository is

It is the maintainer's own working store, committed on purpose. The loader,
the conflict resolver and the re-anchoring logic are all tested against it, so
the repository ships a real fixture instead of a hand-written toy one.

## What it contains

| Field | Published in this repo | Published in the demo |
|---|---|---|
| `anchorText` (the selected sentence) | yes | blanked |
| `title` (page title at capture time) | yes | blanked |
| `note` (user's own annotation) | empty in this store | blanked |
| `url` (page address, incl. share/UTM parameters) | yes | host only |
| `containerSelector`, `occurrenceIndex` | yes | yes |
| `color`, `createdAt`, `deleted` | yes | yes |
| `rev` (device id) | yes | yes |

The device id in `rev` is a random UUID generated on first run. It identifies a
browser profile, not a person.

## What is deliberately absent

- No account, no email address, no cookie, no token.
- No page HTML, no screenshots, no page body text beyond the selected sentence.
- No keystroke log, no browsing history: only pages where a highlight was
  actually made exist in the store.
- No analytics, no telemetry, no outbound request from the extension.

## Why the fixture is committed anyway

Because a highlight store is the *interesting* part of the project: the shapes
that break a resolver — duplicate text inside one container, a selection that
spans two inline spans, a stroke that was erased and re-created — only show up in
a store that grew organically. Keeping the real one makes every regression
reproducible.

## The demo instance

The public viewer serves a redacted projection of the store, generated at build
time:

- `anchorText` → `""`
- `title` → `""`
- `note` → `""`
- `url` → scheme + host only, path and query dropped

The redaction script is `tools/redact.py`. It never copies the source store into
the served directory, so the unredacted file is not reachable over HTTP.

## Removing data

- Single record: set `"deleted": true` and bump `rev`. Tombstones are honoured by
  every reader.
- Whole store: delete `data.json` and re-sync from a browser that still holds the
  extension's local copy.
- Request removal of a page host from the published fixture: open an issue with
  the host name; it is filtered out of the next commit.

## Extension permissions

The unpacked build requests access to the pages it annotates plus `storage` for
the local mirror. It has no `tabs` history permission and no host permission
beyond the sites listed in its manifest. You can verify that by reading
`manifest.json` inside `extension/web-highlights-local.zip` before loading it.
