# web-highlights-sync

A local-first highlight sync layer for AI chat pages. It keeps every text
highlight, bookmark and freehand annotation you make on a long conversation
page in one plain JSON file, so the marks survive page reloads, browser
updates and DOM churn.

Built for the pages where people actually read a lot: `chatgpt.com`,
`gemini.google.com`, `www.doubao.com` and any local page you point it at.

```
extension/            unpacked browser extension build
extension/version.json  current build version
data.json             the synced store (bookmarks / highlights / drawings / settings)
```

## Why it exists

Long AI conversations are read like documents — you scroll back, you mark the
paragraph that mattered, you draw an arrow next to a diagram. The host page
re-renders constantly and regenerates its own class names, so anything anchored
to a CSS path or a DOM node is gone after the next response.

This project anchors a highlight to **three things at once**:

| Field | Role |
|---|---|
| `anchorText` | the selected text itself — survives re-render |
| `containerSelector` | the nearest stable container — narrows the search space |
| `occurrenceIndex` | which occurrence of that text inside the container |

Resolution order is text first, container second, index last. A re-render that
renames every class only invalidates the middle step; the highlight is still
recoverable from the text and its ordinal position.

## Store format

`data.json` is a single document with a versioned schema (`schemaVersion: 3`)
and four collections:

```jsonc
{
  "schemaVersion": 3,
  "bookmarks": [{ "id": "...", "url": "...", "title": "...", "createdAt": 0, "deleted": false, "rev": [1, "device-id"] }],
  "highlights": [{
    "id": "0077e7d2-2a06-499c-81cb-a0db30e2ed75",
    "url": "https://chatgpt.com/c/...",
    "title": "page title at capture time",
    "anchorText": "the selected text",
    "containerSelector": "p.TextBase-hXhSqg.Text-lIMP0_",
    "occurrenceIndex": 0,
    "color": "#4a54d9",
    "note": "",
    "createdAt": 1792934750811,
    "deleted": false,
    "rev": [1, "ed945898-6c9a-4b8d-8339-ae188146dbb1"]
  }],
  "drawings": [{ "id": "...", "rev": [1793361007095, "device-id"], "deleted": false }],
  "settings": { "drawColor": { "value": "#ff5252", "rev": [1, "device-id"] } }
}
```

### Revision and deletion model

Every record carries `rev: [counter, deviceId]` instead of a bare timestamp.
Timestamps collide when two devices write inside the same millisecond and clocks
drift; a `(counter, deviceId)` pair is totally ordered and comparable without a
clock. `deleted` is a tombstone rather than a removal, so a delete made offline
on one device still wins against an older edit arriving later from another.

`schemaVersion` lets the loader upgrade a store written by an older build instead
of dropping it.

## Settings

`settings` holds the drawing defaults and the quick-highlight toggle, each as a
`{ value, rev }` pair so preferences merge across devices the same way records do:

| Key | Meaning |
|---|---|
| `drawColor` / `drawOpacity` / `drawWidth` | stroke defaults for annotations |
| `eraseWholeStroke` | erase an entire stroke instead of shaving pixels |
| `lastColor` | last highlight colour used |
| `quickHighlightOn` | highlight on selection without opening the toolbar |

## Install the extension

```bash
# 1. fetch the current build
git clone https://github.com/yukikus/web-highlights-sync.git
cd web-highlights-sync

# 2. check the version you are about to load
cat extension/version.json

# 3. unzip the build into a stable folder
mkdir -p ~/ext/web-highlights && \
  unzip -o extension/web-highlights-local.zip -d ~/ext/web-highlights
```

Then in Chrome / Edge: `chrome://extensions` → enable **Developer mode** →
**Load unpacked** → select `~/ext/web-highlights`.

Keep the folder: the extension reloads from it, so updating means unzipping a
newer `web-highlights-local.zip` over the same directory and pressing reload on
the extensions page.

## Live demo instance

The store viewer runs as a small read-only web service so a highlight set can be
inspected from any machine without installing anything:

- Viewer: `https://[DOMAIN]/`
- Store JSON: `https://[DOMAIN]/data.json`
- Health: `https://[DOMAIN]/healthz`

The demo serves a **redacted** copy of the store — `anchorText`, `note` and page
titles are blanked, only counts, colours, selectors and timestamps remain. See
[PRIVACY.md](PRIVACY.md).

## Deploy the demo

```bash
docker compose up -d --build
curl -s localhost:8080/healthz
```

`docker-compose.yml` runs the viewer behind Caddy and mounts `data.json`
read-only. Point `[DOMAIN]` at the host and Caddy provisions the certificate.

## Data hygiene

The store is plain JSON and is meant to stay that way — it diffs cleanly, it can
be backed up with `cp`, and it can be read by any script in three lines:

```python
import json
store = json.load(open("data.json", encoding="utf-8"))
live = [h for h in store["highlights"] if not h["deleted"]]
print(len(live), "highlights over", len({h["url"] for h in live}), "pages")
```

Validate before committing:

```bash
python -c "import json;json.load(open('data.json',encoding='utf-8'));print('ok')"
```

## Privacy

`data.json` in this repository is the maintainer's own working store and is
committed on purpose, as a real fixture for the loader and the resolver tests.
What is and is not published is documented in [PRIVACY.md](PRIVACY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports about a highlight that fails
to re-anchor are the most useful kind: include the page host, the
`containerSelector`, and the `anchorText` with any private content replaced.

## License

MIT — see [LICENSE](LICENSE).

## Hosting

Hosting sponsored by [Simafri](https://simafri.com) (managed VPS).
