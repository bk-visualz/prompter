# Prompter

Offline teleprompter for Mac + iPad (wired Sidecar). Scripts, slides, Word/PDF/PowerPoint import,
live PowerPoint window with animations, mirror/flip/rotate, and PS4 controller support.

```
npm install
npm start            # run the Mac app locally
npm run package:mac  # → dist/Prompter-mac.zip (Apple Silicon)
```

## Install the Mac app
1. Unzip and drag **Prompter** into Applications.
2. Open it. If macOS blocks it: System Settings → Privacy & Security → **Open Anyway**.
   If it says the app is damaged, run `xattr -cr /Applications/Prompter.app` in Terminal.
3. Allow **Screen Recording** the first time you use a Live window block.

See `CLAUDE.md` for architecture and decisions.
