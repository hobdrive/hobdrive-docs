# Compressed documentation assets

Run these tools explicitly when updating screenshots or manuals. The `_tools`
directory is excluded from Jekyll output by its leading underscore.

All checked-in images use **WebP Q75, method 6**. Keep the full display size,
alpha and ICC profile. Convert new captures once and inspect small text and
charts. PNG/JPEG source copies must not remain in the repository.

Requirements: Python packages from `requirements.txt`. PDF optimization also
requires `oxipng` on PATH. The 2026-11-29 pass used Pillow 13.0.0 and pypdf 6.21.4.

```sh
python3 _tools/webp_assets.py convert --report /tmp/hobdrive-image-sizes.json
python3 _tools/webp_assets.py check
python3 _tools/optimize_pdf.py user-manual-en.pdf /tmp/user-manual-en.pdf oxipng
python3 _tools/optimize_pdf.py user-manual-ru.pdf /tmp/user-manual-ru.pdf oxipng
```

The converter processes new PNG/JPEG/WebP inputs, updates ordinary relative
references and records their hashes in `webp-assets.json`. Approved unchanged
WebP files are skipped, avoiding another lossy generation. The check command
uses only Python's standard library and rejects non-WebP, missing, modified or
unregistered assets. `rake build` invokes it before rendering. WebP Q75 is lossy;
dimensions, alpha and ICC are checked, while visual quality needs human review.

## Build current PDF manuals

Install Node.js 20+ and the locked renderer dependencies once:

```sh
npm ci --prefix _tools
```

The renderer automatically uses Google Chrome from `/Applications` on macOS.
For another installation, set `CHROME_BIN` to its executable path. Alternatively,
install Playwright's Chromium with `npx --prefix _tools playwright install chromium`.

From the documentation repository, run:

```sh
rake pdf          # Both languages; build_pdf is an alias
rake 'pdf[en]'    # English only
rake 'pdf[ru]'    # Russian only
```

The command checks the WebP Q75 inventory and builds fresh Jekyll HTML without
refreshing changelogs. It prints the same current manuals to `user-manual-en.pdf`
and `user-manual-ru.pdf` and updates their `_site/` copies. No upload is performed.
Existing PDFs are replaced only after all requested languages render successfully.

Rendering uses local HTML, CSS, fonts and images without CDN access. Every image
must decode before printing. A4 print styles keep screenshots with captions and
provide page numbers; contents and PDF bookmarks remain clickable. Links to other
articles point to the public documentation site rather than the build machine.
PDF has no native WebP image stream. To avoid inflated Flate streams, the renderer
uses JPEG Q95 at full resolution for opaque screenshots inside the PDF. The logo
and transparent images retain their pixels and alpha. This is one extra lossy
encoding for PDF only; canonical repository images stay WebP Q75 and are never
rewritten by the PDF build.

Review rendered pages after regeneration, especially screenshots, small text,
Cyrillic, captions and page breaks. Edit the Markdown sources; HTML and PDFs are
generated outputs.

## Optimize an existing PDF without changing pixels

The separate optimization tool re-encodes existing 8-bit RGB/gray Flate image streams with PNG row
predictors. It retains the original color space and requires identical decoded
image bytes, text, page count and page geometry. It does not rasterize pages or
change the content of the manual. Review rendered pages before replacing the
source PDFs with the verified outputs. This preserves an older manual's content;
use `rake pdf` to regenerate the manual from current documentation instead.
