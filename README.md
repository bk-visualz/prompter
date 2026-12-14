# Prompter

[Download Prompter v1.2.0](https://github.com/bk-visualz/prompter/releases/download/v1.2.0/Prompter-mac.dmg) 
Offline teleprompter for Mac + iPad (wired Sidecar). Scripts, slides, Word/PDF/PowerPoint import,
a live PowerPoint window with animations, mirror/flip/rotate, and PS4/PS5 controller support with
L2/R2 pedals and DualSense adaptive triggers.

## Download
Grab **Prompter-mac.dmg** from the [latest release](https://github.com/bk-visualz/prompter/releases/latest) (Apple Silicon Macs).
1. Open the DMG and drag **Prompter** into Applications.
2. First launch: System Settings → Privacy & Security → **Open Anyway** (the app isn't notarized by Apple).
   If macOS says it's damaged, run `xattr -cr /Applications/Prompter.app` in Terminal.
3. Allow **Screen Recording** the first time you use a Live window block.

## Controller (operator)
| Control | Action |
|---|---|
| R2 / L2 | Analog pedal: scroll forward / back (press harder = faster) |
| Left stick | Analog scroll |
| D-pad ↓ / ↑ | Next / previous paragraph (moves on to the next block after the last one) |
| D-pad → / ← | Autoscroll faster / slower |
| L1 / R1 | Jump to start / end |
| ✕ / ○ | Play-pause / stop |

On a DualSense the triggers push back like a pedal. Set **Trigger feel** (Off / Light / Firm) in the right panel.

## Development
```
npm install
npm start            # run the app
npm test             # smoke tests (needs: pip install playwright && playwright install chromium)
npm run package:mac  # → dist/Prompter-mac.dmg + .zip
```
Release: bump the version in `package.json` and `electron/package.json`, then push to `main`.
GitHub Actions builds the app and publishes it as a new release. See `CLAUDE.md` for architecture and decisions.
