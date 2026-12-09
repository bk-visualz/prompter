#!/usr/bin/env bash
# Builds dist/Prompter-mac.zip — an unsigned (ad-hoc signed) Apple Silicon app.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/build-html.py
npx @electron/packager electron Prompter --platform=darwin --arch=arm64 \
  --icon=electron/icon.icns --app-bundle-id=com.prompter.app --app-version="$(node -p "require('./electron/package.json').version")" \
  --app-category-type=public.app-category.productivity --asar --out=dist --overwrite
APP=dist/Prompter-darwin-arm64/Prompter.app
# Apple Silicon refuses to run modified bundles without a signature, so re-sign ad-hoc.
if [[ "$(uname)" == "Darwin" ]]; then
  codesign --force --deep --sign - "$APP"
else
  command -v rcodesign >/dev/null || { echo "Install rcodesign: cargo install apple-codesign"; exit 1; }
  rcodesign sign "$APP"
fi
rm -f dist/Prompter-mac.zip
if [[ "$(uname)" == "Darwin" ]]; then ditto -c -k --keepParent "$APP" dist/Prompter-mac.zip
else (cd "$(dirname "$APP")" && zip -qry ../Prompter-mac.zip Prompter.app); fi
echo "Done: dist/Prompter-mac.zip"
