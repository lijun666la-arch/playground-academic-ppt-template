---
name: academic-ppt-template
description: Build or adapt editable academic PowerPoint decks from research materials and a supplied template, with verified native inheritance, page-level evidence and rendered review.
---

# Academic PowerPoint · v1.3

## Read and plan

1. Read the actual `/input/case.json`, task instructions, work order and source materials. Inventory the target template, starting deck if supplied, available fonts and render tools. Record audience, language, duration, exact page count and order, protected content, required visuals and output keys/types. Use `/app/work` for planning. Initialize a truthful `/app/output/result.json` with `case_id` and the contract's fields.
2. Use [evidence and speaking order](references/evidence.md) to write the page-level claim, locators, uncertainty and notes into one `plan.json`. Inspect both decks with `python scripts/deck.py inspect FILE.pptx` when applicable. Use the following references to complete or revise the same plan. Use [source-to-slide checks](references/delivery.md) for pages carrying consequential quantities, units, figure references or scientific qualifiers. Keep source files read-only.

| Reference | Trigger | Hand-off |
|---|---|---|
| [Template](references/template.md) | All cases | Choose create, local edit or rebind. Set target layout, placeholders, protected shapes and approved fallbacks. |
| [Layout](references/layout.md) | New/changed content or layout | Set text and visual boxes, font sizes and reading order. Treat overflow and density before exporting. |
| [Fonts and colors](references/fonts-colors.md) | Inspect the theme on every run. Check font availability closely for font changes and mixed scripts. | Record actual choices, suspected substitutions and the visual checks they require. |
| [Figures](references/figures.md) | Cases containing figures, tables or charts | Add sourced visuals and record scale, intentional crops and ID/caption correspondence. |
| [Consistency](references/consistency.md) | Whole deck after build and after changes | Set page QA groups, expected roles and note checks. Record departures by page and object. |
| [Render](references/render.md) | After build, after repairs and before hand-off | Export real PDF/PNGs and keep the auditable result with review status, discrepancies and file hashes. |

## Build, find issues and repair

- Run `python scripts/deck.py build --template TEMPLATE.pptx --plan PLAN.json --output OUTPUT.pptx --report BUILD.json`. Add `--starting START.pptx` for a preserving edit or compatible rebind. Keep the first usable independent artifacts. Follow the work order and document any required rebuild or limits.
- Run `python scripts/render.py OUTPUT.pptx --slides N --out RENDER_DIR`, then `python scripts/audit.py OUTPUT.pptx --plan PLAN.json --render RENDER_DIR/render.json --out AUDIT.json`. For preservation checks include `--starting START.pptx`. Different canvas sizes require an [explicit placement plan](references/template.md#preserve-objects-when-the-canvas-changes). If export fails, run the structural audit without `--render`. Read the build warnings and audit findings, then inspect every rendered page. For missing PDF text, use the probe and repair paths in [render recovery](references/render.md) before final review.
- On a reported or observed defect, record the page, element, observed result and issue. Return to the reference that owns the issue, update the plan, regenerate and recheck. Prioritize protected content, incorrect evidence, broken inheritance and missing visuals over styling polish. If an issue persists after a materially different repair, try another allowed layout or leave an explicit exception. Preserve exact case constraints and report only checks actually performed.

## Validate and deliver

Write a candidate that follows the original result contract and types. Keep this candidate in `/app/work`, then use `scripts/deliver.py` as described in [delivery validation](references/delivery.md). The gate reruns audit on the saved PPTX, checks required paths, verifies export integrity and requires the review records for the actual previews. Do not publish a successful candidate when the gate blocks it. Preserve independently verified artifacts, and keep or update the truthful partial result if the defect cannot be resolved. When the task explicitly permits a different delivery mode, record the applicable contract and its alternate verification.

See the [fictional example](examples/README.md) for generation and regression commands. Evaluation cases are loaded at runtime.
