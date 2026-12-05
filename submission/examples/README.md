# Synthetic example

Use `fictional-source.md` and the accompanying plans to exercise the reproducible path. The generated templates, decks and render files are samples created at runtime.

From the Skill root, with the requirements installed:

```sh
python examples/make_templates.py /tmp/academic-ppt-example
demo=/tmp/academic-ppt-example
python scripts/deck.py inspect "$demo/target-template.pptx"
python scripts/deck.py build --template "$demo/baseline-template.pptx" --plan examples/plan.json --output "$demo/starting.pptx" --report "$demo/starting-audit.json"
python scripts/deck.py build --template "$demo/target-template.pptx" --plan examples/plan.json --output "$demo/presentation.pptx" --report "$demo/build.json"
python scripts/deck.py build --template "$demo/target-template.pptx" --starting "$demo/starting.pptx" --plan examples/adapt-plan.json --output "$demo/adapted.pptx" --report "$demo/adapt.json"
python scripts/render.py "$demo/presentation.pptx" --slides 3 --out "$demo/render/new"
python scripts/render.py "$demo/adapted.pptx" --slides 3 --out "$demo/render/adapted"
```

Expected sample output is three editable slides with a teal stripe inherited from the target master, a native chart showing 18, 11 and 7 mm, notes with source locators, and a 60-second plan. The adapt path keeps the native chart/workbook and notes and changes the third slide title to “Field performance remains unknown”. Each renderer run produces one three-page PDF, three PNGs, and a render report. The example is fictional and supplies no evaluation result.

For a sample failure, change the third replacement's `old` text to a string absent from the starting deck and use fresh output paths. It should exit 2 with a zero-match diagnostic and leave the starting and target files intact.

For the v1.1 audit, run from the Skill root:

```sh
python scripts/audit.py "$demo/presentation.pptx" --plan examples/plan.json --render "$demo/render/new/render.json" --out "$demo/audit.json"
python scripts/audit.py "$demo/adapted.pptx" --plan examples/adapt-plan.json --starting "$demo/starting.pptx" --render "$demo/render/adapted/render.json" --out "$demo/adapt-audit.json"
```

The audit verifies the deck and preview hashes and page count, checks planned or protected notes, compares grouped page geometry, and reports whether an export font inventory is available. Its visual review status starts at `pending`. Open the PNGs and record observed page-level results. To exercise the integrity check, pass the new-deck render report alongside the adapted deck. Expect an `export_deck_hash_mismatch` finding.

## v1.2 evidence and delivery checks

The second page specifies checks for the source caption, figure reference, native chart values and value-axis units. Auditing a changed slide reports the shape, locator, expected and observed values. See [delivery validation](../references/delivery.md) for the candidate and visual-review contract.

After generating and rendering the example above, run `python examples/regression.py "$demo"` to exercise the gate on the fictional deck. It runs the passing interface and injects a wrong unit, a wrong figure reference, mismatched notes, an unrelated render, a missing required file and stale review evidence. The regression harness uses simulated review attestations solely to test the interface. Inspect real presentations manually.

The v1.3 regression also checks for transposed native chart category labels. The delivery gate verifies the planned value-axis phrase in the PDF from either supported export path. See [render recovery](../references/render.md#recover-missing-text-in-the-pdf) for scoped font and renderer retries, and [template adaptation](../references/template.md#preserve-objects-when-the-canvas-changes) for explicit 4:3 to 16:9 placement plans.
