# Whole-deck consistency

**Input**: ordered plan, output deck and desired common roles. **Output**: `audit.json` and a page-level issue/repair ledger.

For pages expected to share a grid, set `pages[].qa.group` to the same group name. Group pages by genuinely comparable role and layout. The audit recognizes slide title, footer and number placeholders. With `qa.roles` map a semantic role to an actual PowerPoint shape ID when that role is drawn as a local editable shape. Use `qa.required_roles` for roles expected on the slide itself. For master-only artwork, verify the presence visually and through the inheritance chain. On protected edit pages set `qa.preserve_notes: true` if notes must be unchanged and pass `--starting`.

Run the audit on the saved deck. For a comparable role its geometry is checked against the first page in its group with a 0.08-inch tolerance. Treat a flagged difference as a review item. Compare the flagged objects to the actual target master or approved reference slide before changing. Inspect slide numbers, layout-dependent footers, title alignment, base sizes and reading order across the rendered deck. Record intentional departures with their page role and source or task reason.

Re-run the same audit after corrections. Record actual comparison results with page number, role or shape ID, observed value, and disposition. Native notes are matched against the plan text and source locators, or against the starting deck when explicitly protected.
