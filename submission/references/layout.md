# Layout and overflow

**Input**: page roles, target layout, box inventory, planned content and constraints. **Output**: `pages[].text`, `visuals`, `move` where permitted, and page/object repair records.

Use the template's content region and reserved logo/footer areas as the grid. Start from inherited title and body settings. Record the initial title, body, caption and source-note styles and the minimum size the task can tolerate. Repeat the same grid for pages of the same role. For side-by-side figures use a shared baseline, consistent gutters and captions associated with their own figures. Give labels and legends enough space before placing supporting prose.

Open every changed page after export. For overflow, first remove repetition with scientific qualifiers intact. Then adjust line breaks and any permitted box size or spacing, try a compatible target layout, and only then step down the size within the approved hierarchy. Record before/after geometry or type size and the chosen repair. If content still cannot fit the exact page count, report the unresolved element and preserve required scientific information in the closest permitted format. For a protected existing object change geometry only when the case allows it.

The builder warns about the geometry and overlap of edited shapes. The whole-deck audit finds out-of-canvas shapes and drift between comparable roles. A rendered review is required for true line fit, visual hierarchy, rotated/grouped object behavior and intentional overlap.

When overriding inherited placeholder geometry, set all four coordinates together. A partial coordinate override may materialize missing coordinates as zeros. Reopen and render to check the title baseline and both lines of a long title.
