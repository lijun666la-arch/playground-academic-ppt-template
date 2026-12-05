# Render and review

**Input**: final PPTX, expected page count, plan and optionally the starting deck. **Output**: real PDF and PNGs, `render.json`, `audit.json` and the final page review ledger.

Use `scripts/render.py` to make the PDF and a PNG for each page. It isolates LibreOffice's user profile, checks page count and records versions, hashes and available font/text extraction signals. Use a fresh output directory for each reviewed export. Use `scripts/audit.py` to match the PDF and PNG hashes to the export record and match the exported PPTX hash to the deck being checked. A recorded page count verifies structure. Assess visual fidelity by comparing each rendered page to the plan and the supplied template or source deck.

For each page, check key text and text endings, coordinates and layout, figures and captions, axis labels, colors and footer or logo. Use PDF font inspection where available, confirm suspected substitutions and inspect affected wraps and glyphs. Compare native notes by page in PowerPoint; ordinary visual PDFs omit the notes. Keep a review record such as:

```json
{"slide": 2, "check": "chart-axis-labels", "status": "passed", "evidence": "render/slide-2.png", "observation": "Both axes and units are readable"}
```

For defects, record the page and object, what changed and what the new render shows. `pending` from the helper means rendered visual review remains open. Use `passed`, `issue` or `unverified` in the final review only when appropriate. If the renderer fails, preserve the verified PPTX and log the actual failure. Verify that the final outputs refer to the last reviewed render, and use the case's original output contract to represent actual completion.

## Recover missing text in the PDF

The audit compares each PDF page against explicit `qa.pdf_anchors` from the slide plan and automatically checks multi-character Han spans in editable slide text and table cells. Use exact short phrases for critical quantities, units and labels. It uses Poppler when available or the declared `pypdf` dependency. Missing text and unverified required extraction block successful delivery. The text layer is a signal. Confirm glyphs, wrapping and contrast in the actual PNG before marking the review passed.

1. Before editing styling for Chinese, Japanese or Korean, export a probe with representative phrases from the actual case. Use the template font and a localized installed candidate. Compare the PDF text and inspect the preview. Inventory unavailable faces with `fc-match` or the supported font tool on the host. A font name in XML is not enough to prove the renderer can use it.
2. If a probe succeeds with another face, apply a scoped font correction to the affected editable text while preserving the original template structure and untouched content. Reopen, re-export in a fresh directory, rerun audit and inspect the actual wrap and glyphs. Record requested/effective face, pages and before/after observations.
3. If the primary engine still omits characters, use a verified compatible renderer given by the case or available on the host. For another compatible LibreOffice installation pass `--office`. When a native presentation engine exports from the exact final PPTX, pass its PDF through `--candidate-pdf /app/work/native-export.pdf --renderer-label "actual renderer/version"` in a fresh render directory. The script rasterizes it and records provenance. Preview and check the same source deck, counts, anchors, typography and native notes. Preserve the editable PPTX and report a partial export if no compatible renderer is available.

Harbor may not have alternative renderers. Only attempt locally available tools supported by the case. Keep the first evidence and previews, use a bounded recovery attempt, and continue the independent deliverables when font recovery is unavailable.

Use the shipped probe helper in a fresh working directory:

```sh
python scripts/font_probe.py --text '中文标题 · Runoff (mm)' --font 'Template face' --font 'Installed candidate' --out /app/work/font-test
python scripts/render.py /app/work/font-test/font-probe.pptx --slides 2 --out /app/work/font-test/render
python scripts/audit.py /app/work/font-test/font-probe.pptx --plan /app/work/font-test/font-probe-plan.json --render /app/work/font-test/render/render.json --out /app/work/font-test/audit.json
```

Replace the sample phrase, language and faces with those relevant to the case. Each probe page uses one face. Inspect its actual PNG in addition to the reported missing anchors.
