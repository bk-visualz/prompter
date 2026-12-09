# Prompter — handoff notes for Claude

Offline teleprompter for Brandon's video production work. It replaces a paid teleprompter
subscription and adds what that app couldn't do: slides, PowerPoint and imported documents.
It's shipped to Brandon and a colleague as an unsigned Mac app (both Apple Silicon).

## How it's used on set
- **Mac = operator station.** The iPad is a **second screen over a cable** (Sidecar), *not*
  wifi/Bluetooth. Sets often have no wifi, so **everything must work fully offline**: no CDNs,
  no network calls, no WebRTC.
- The **display window** goes on the iPad behind beam-splitter glass, so it needs mirror, flip and
  rotate options.
- The **operator** drives the prompter with a **Bluetooth PS4 controller** (Gamepad API).
- On presentation-style shoots the **talent holds a PowerPoint clicker** that controls PowerPoint
  itself. That's why PowerPoint runs as a **Live window**: PowerPoint plays its own slideshow
  in a window, and we capture it and relay it to the iPad.

## Layout
```
src/prompter.src.html   The whole app: UI, logic and CSS in one file. Edit this.
scripts/build-html.py   Inlines libraries (base64) → build/prompter.html (+ copy to electron/)
electron/               Mac wrapper: main.js, window picker, icon
scripts/package-mac.sh  → dist/Prompter-mac.zip (arm64, ad-hoc signed)
tests/                  Playwright smoke tests + fixtures (docx/pdf/pptx)
```
Commands: `npm install`, `npm run build`, `npm start` (runs the Mac app locally), `npm test`,
`npm run package:mac`. The tests need Python Playwright (`pip install playwright && playwright install chromium`).

## Architecture (src/prompter.src.html)
- One HTML file runs in two modes. In **control** mode (default) it's the operator UI. With `#talent`
  in the URL it's the **display** window, opened by `window.open(... '#talent')`.
- **State `S`**: `blocks` (rundown), `decks` (base64 pptx files), `current` (live block),
  `edit` (selected block), `pos`, `playing`, `settings`.
- **Block types**: `script` (text), `slide` (image dataURL, also used for PDF pages),
  `pptx` (`{deck, index}`, rendered by pptx-preview), `live` (window capture, `trimTop`).
- **Messaging** between windows uses both BroadcastChannel *and* `postMessage`, de-duplicated by
  message `id` (because `file://` origins are opaque, the control window can't touch the popup's DOM).
  Messages: `full`, `pos`, `settings`, `block`, `hello`, `aspect`, `key`, `nudge`, `tfocus`, `pad`, `livestop`.
- **Resolution independence**: font size and scroll position are in units of stage *width*, so the
  preview and the iPad stay in sync at different sizes.
- **Clock**: `step()` runs from the control window's rAF **and** from a heartbeat (`__hb`) that the
  display window sends every frame. The display is never hidden, so scrolling, gamepad polling and
  capture keep running when PowerPoint covers the control window. Electron also sets `backgroundThrottling: false`.
- **Live capture**: the control window calls `getDisplayMedia` → hidden `<video>` →
  `createImageBitmap` → transfers the bitmap to the popup via `postMessage` (frames `__f`, acks `__fa`,
  roughly 30fps, ≤1920px wide). In Electron, `setDisplayMediaRequestHandler` uses the macOS system picker
  (macOS 15+), with `electron/picker.html` as the fallback.
- **Gamepad** (standard mapping): left stick = analog scroll, ✕ = play/pause, ○ = stop, R1/L1 or
  D-pad ←→ = next/prev block, D-pad ↑↓ = speed, △ = top. Only one window polls at a time: the display
  polls while it has focus, otherwise the control does. The control ignores `pad` messages unless the display is focused.
- **Keys** (also what clickers and pedals send): Space, ↑↓ speed, Shift+↑↓ nudge, ←→/PgUp/PgDn blocks, R/Home top.
- **Imports**: .docx via mammoth (h1–h3 start new blocks); PDF via pdf.js 3.x UMD (asks
  *script* vs *slides*; reflows lines and drops page numbers); .pptx via pptx-preview (approximate
  rendering, no animations); images; .txt/.md. `[square brackets]` render as dimmed cue notes.
- **Storage**: IndexedDB (`prompter` db, key `rundown`) autosaves; Save/Open uses `.prompter.json` files.
- **Delete** is immediate, with an Undo in the status bar. Don't use `confirm()`/`alert()`, which are blocked in some contexts.

## Constraints / gotchas
- pdfjs-dist is pinned to **3.11.174** because it's the last version with a UMD build (v4+ is ESM-only and breaks the inlining).
- Libraries are inlined as base64 in `<script type="text/plain">` tags and loaded through Blob URLs. Keep it that way so the app stays offline.
- Unsigned app: on macOS 15 the first launch needs System Settings → Privacy & Security → **Open Anyway**.
  If it says "damaged": `xattr -cr /Applications/Prompter.app`. Live capture needs the Screen Recording permission.
- Packaging on Linux can't do asar integrity. Re-signing uses `rcodesign` there and `codesign -s -` on macOS.

## Not yet verified on real hardware
- Whether Chrome/Electron reads the PS4 controller while **PowerPoint is the focused app** (key question;
  if not, the fallback is driving PowerPoint natively, e.g. via AppleScript, so focus never leaves Prompter).
- Auto-placement of the display window on the Sidecar iPad, and first-run Gatekeeper flow.

## Ideas discussed, not built
- Pull PowerPoint **speaker notes** in as script blocks between slides.
- Auto-update for the Mac app (e.g. GitHub Releases) instead of re-sending zips.
- Native control of PowerPoint (next/prev build) so one clicker can drive both script and slides.

## Working with Brandon
Casual, direct. He'd rather be asked than have Claude guess on anything ambiguous.
