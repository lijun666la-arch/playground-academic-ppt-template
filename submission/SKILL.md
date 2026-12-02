---
name: academic-ppt-template
description: Build or adapt an editable academic PowerPoint from research materials and a supplied template, with slide-level evidence, rehearsable notes, genuine master/layout inheritance, and rendered PDF verification.
---

# Academic PowerPoint from research evidence

Use when a case requests an academic slide deck from actual papers or research materials, or when an existing deck must be edited or adapted to a target template.

## 1. Read the original case and contract

- Open `/input/case.json`, the case's `task.md`, and all referenced research materials and work orders (often `material.json` and `artifacts/slide-workorder.json` if supplied). List the actual artifact files. Read `environment/resources.yaml` where supplied. Record audience, delivery time, exact slide count/order, language, expected figures, protected content, starting deck, target template, and output field types.
- Work under `/app/work`. Save a truthful initial `/app/output/result.json` with `case_id` and all required keys while developing. Preserve the provided schema and types through completion. Use the actual source files, even if a case label suggests a different topic.
- Use [research-to-slide planning](references/evidence.md) to read the source and design the page-level claims, timing, visuals and notes. Save the work plan early. Keep input files read-only.

## 2. Select a template path and produce the editable file

- Read [native template workflow](references/template.md). Inspect the actual template and (for edit/adapt) starting deck before picking layout indices, shape IDs and placeholder indices. If possible export preview slides of both inputs. For starting decks, inventory content, notes, charts, groups and protected elements before altering them.
- For a new deck, populate slides on the actual target layout. For a local edit with a matching template, retain the starting slides and patch only the specified content. For template adaptation with a compatible canvas, import the actual target master graph and retarget the existing slide layout relationships. Explicitly review role mapping, intentional local geometry, direct style and background overrides. Follow the work order when more complex reconstruction is necessary.
- Run `scripts/deck.py` with the chosen template, reviewed plan and, for in-place preservation, `--starting`. Save `presentation.pptx` (or the case's filename) and a page-level audit. Review any warnings and open the resulting native deck. Preserve any output verified before a tool failure.

## 3. Export, review, and finish the contract

- Use `scripts/render.py` with the exact requested slide count to generate a real PDF and a PNG per slide. Inspect every page. Compare it against the template and, for edit/adapt, against the starting deck. Perform the structural, factual and rendering checks in [native template workflow](references/template.md). Fix issues in the plan and regenerate. Recheck any affected slides and dependent exports.
- Complete `/app/output/result.json` using the original `output_contract` keys and value types. Embed or link a full slide-by-slide mapping, audit and render report as the contract allows. All referenced output files must exist. Explicitly record source locators, limitations, software/version, changes, visual review and remaining exceptions. Use the contract's success value only when verified. If work is partial, complete independently verifiable deliverables and state the exact blocker.
- Keep the research plan and scratch exports in `/app/work`. Deliver the requested editable PPTX, actual PDF or other required previews, evidence/change records and final JSON in `/app/output`. Include preview images if the case asks for them or if they are needed to reproduce the review.

See [minimal example](examples/README.md) for commands and expected sample outputs. The three evaluation cases are read at runtime.
