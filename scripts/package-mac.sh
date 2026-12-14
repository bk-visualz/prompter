#!/usr/bin/env bash
# Builds the Apple Silicon Mac app (ad-hoc signed, not notarized):
#   dist/Prompter-mac.dmg  (on macOS)  and  dist/Prompter-mac.zip
# VERSION env var overrides the version in electron/package.json (CI sets it from the git tag).
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${VERSION:-$(node -p "require('./electron/package.json').version")}"
python3 scripts/build-html.py
npx @electron/packager electron Prompter --platform=darwin --arch=arm64 \
  --icon=electron/icon.icns --app-bundle-id=com.prompter.app --app-version="$VERSION" \
  --app-category-type=public.app-category.productivity --asar --out=dist --overwrite
APP=dist/Prompter-darwin-arm64/Prompter.app
# Apple Silicon refuses to run modified bundles without a valid signature, so re-sign ad-hoc.
if [[ "$(uname)" == "Darwin" ]]; then
  codesign --force --deep --sign - "$APP"
  codesign --verify --deep --strict "$APP"
else
  command -v rcodesign >/dev/null || { echo "Install rcodesign: cargo install apple-codesign"; exit 1; }
  rcodesign sign "$APP"
fi
rm -f dist/Prompter-mac.zip dist/Prompter-mac.dmg
if [[ "$(uname)" == "Darwin" ]]; then
  ditto -c -k --keepParent "$APP" dist/Prompter-mac.zip
  STAGE="$(mktemp -d)"
  cp -R "$APP" "$STAGE/"
  ln -s /Applications "$STAGE/Applications"   # drag-to-install window
  hdiutil create -volname "Prompter $VERSION" -srcfolder "$STAGE" -ov -format UDZO dist/Prompter-mac.dmg
  rm -rf "$STAGE"
else
  (cd "$(dirname "$APP")" && zip -qry ../Prompter-mac.zip Prompter.app)
  echo "(DMG is only built on macOS — zip only)"
fi
echo "Done: Prompter $VERSION → dist/"
