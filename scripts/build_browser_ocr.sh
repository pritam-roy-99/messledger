#!/usr/bin/env bash
# Build public assets only; never process user files here.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
npm install --prefix "$tmp" --ignore-scripts --no-audit --no-fund tesseract.js@6.0.1
dest=site/ocr-assets
mkdir -p "$dest/core" "$dest/lang"
cp "$tmp/node_modules/tesseract.js/dist/"{tesseract.esm.min.js,worker.min.js} "$dest/"
cp "$tmp/node_modules/tesseract.js-core/"*.wasm* "$dest/core/"
ls -lh "$dest"
cp "$tmp/node_modules/tesseract.js/LICENSE.md" "$dest/TESSERACT-JS-LICENSE.md" 2>/dev/null || cp "$tmp/node_modules/tesseract.js/LICENSE" "$dest/TESSERACT-JS-LICENSE"
cp "$tmp/node_modules/tesseract.js-core/LICENSE" "$dest/TESSERACT-CORE-LICENSE" 2>/dev/null || cp "$tmp/node_modules/tesseract.js-core/LICENSE.md" "$dest/TESSERACT-CORE-LICENSE.md"
for lang in eng ben; do
  curl --fail --location --retry 3 "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/${lang}.traineddata" -o "$dest/lang/${lang}.traineddata"
done
curl --fail --location --retry 3 https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/LICENSE -o "$dest/lang/LICENSE"
