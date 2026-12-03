# Render and review

**Input**: final PPTX, expected page count, plan and optionally the starting deck. **Output**: real PDF and PNGs, `render.json`, `audit.json` and the final page review ledger.

Use `scripts/render.py` to make the PDF and a PNG for each page. It isolates LibreOffice's user profile, checks page count and records versions, hashes and available font/text extraction signals. Use a fresh output directory for each reviewed export. Use `scripts/audit.py` to match the PDF and PNG hashes to the export record and match the exported PPTX hash to the deck being checked. A recorded page count verifies structure. Assess visual fidelity by comparing each rendered page to the plan and the supplied template or source deck.

For each page, check key text and text endings, coordinates and layout, figures and captions, axis labels, colors and footer or logo. Use PDF font inspection where available, confirm suspected substitutions and inspect affected wraps and glyphs. Compare native notes by page in PowerPoint; ordinary visual PDFs omit the notes. Keep a review record such as:

```json
{"slide": 2, "check": "chart-axis-labels", "status": "passed", "evidence": "render/slide-2.png", "observation": "Both axes and units are readable"}
```

For defects, record the page and object, what changed and what the new render shows. `pending` from the helper means rendered visual review remains open. Use `passed`, `issue` or `unverified` in the final review only when appropriate. If the renderer fails, preserve the verified PPTX and log the actual failure. Verify that the final outputs refer to the last reviewed render, and use the case's original output contract to represent actual completion.
