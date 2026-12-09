"""Build build/prompter.html: the app source with its libraries inlined as base64,
so the single file (and the Mac app) works with no internet."""
import base64, pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]
NM = ROOT / 'node_modules'
LIBS = {
    'pdf': NM / 'pdfjs-dist/build/pdf.min.js',
    'pdfworker': NM / 'pdfjs-dist/build/pdf.worker.min.js',
    'mammoth': NM / 'mammoth/mammoth.browser.min.js',
    'pptx': NM / 'pptx-preview/dist/pptx-preview.umd.js',
}
for k, p in LIBS.items():
    if not p.exists():
        raise SystemExit(f'Missing {p} — run `npm install` first')
tags = ''.join(f'<script type="text/plain" id="lib-{k}">{base64.b64encode(p.read_bytes()).decode()}</script>\n' for k, p in LIBS.items())
src = (ROOT / 'src/prompter.src.html').read_text()
assert '<!--LIBS-->' in src
out = ROOT / 'build/prompter.html'
out.parent.mkdir(exist_ok=True)
out.write_text(src.replace('<!--LIBS-->', tags))
shutil.copy(out, ROOT / 'electron/prompter.html')  # the Mac app loads this copy
print(f'Built {out} ({out.stat().st_size // 1024} KB)')
