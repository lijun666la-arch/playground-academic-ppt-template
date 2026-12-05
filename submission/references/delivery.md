# Check evidence against the saved deck and validate delivery

## Source-to-slide checks

During planning, use the actual cited paper/table to record expected values **before** reading the final PPTX back. Mark each page carrying consequential factual claims with `qa.require_evidence: true` and add entries to `qa.evidence`. After the first build, use inspection or the build report to associate checks with real shape IDs on the corresponding saved page. For editable output the script reads the saved objects directly, including child shapes in groups.

| Check kind | Additional fields | Compares |
|---|---|---|
| `text` | `expected`, optional `match: contains` | Case-sensitive text after whitespace and Unicode composition normalization. Default is exact. Use a meaningful fragment for a value plus unit, figure reference or qualifier. |
| `table_cell` | zero-based `row`, `column`, `expected`, optional `match: contains` | Contents of the specified native table cell. |
| `chart_series` | `series`, ordered numeric list `expected` | Ordered stored values of the uniquely named native series. Preserve null entries where expected. |
| `chart_value_axis` | `expected`, optional `match: contains` | Text of the native value-axis title. |

Every entry has `shape` (an integer ID), `kind` and a nonempty `source` locator. Use exact checks for series or label values. For charts additionally verify category labels/order, axis scale, and any uncertainty marks visually against the original. For a raster figure, externally linked visual, formula glyph or qualitative interpretation the reviewer must compare the actual rendered page with the cited material. Record those observations with precise locators. A passing check shows that the saved object matches a source-checked expectation. It does not verify that the expectation was extracted correctly or that every fact was covered.

## Verify the artifacts and write the result

1. Preserve the early partial result and build a candidate JSON from the original case schema. Use the case's actual keys, types and success value. List every required artifact via a repeated `--required` relative to the output directory, and every required result key via a repeated `--result-key`. Review any nested types and evidence schema manually against the original contract. For instance, when a key names the exported PDF, verify that its value refers to exactly the exported file.
2. Render the final deck and make `review.json` while looking at the previews. Use the hashes in the current `render.json`. Record each slide in order, including the evidence checked or the visual aspects observed. Mark a slide passed only once any outstanding required repair or exception is resolved.
3. Call the gate with `--deck`, `--plan`, `--render`, `--review`, `--candidate`, `--output` and `--report`. Pass `--starting` if notes preservation is requested. For example:

```sh
python scripts/deliver.py --deck /app/output/presentation.pptx \
  --plan /app/work/plan.json --render /app/output/render/render.json \
  --review /app/work/review.json --candidate /app/work/result-candidate.json \
  --output /app/output --report /app/output/delivery-checks.json \
  --required content-map.json --result-key status --result-key content_map
```

A review record looks like this (insert the actual SHA-256 values):

```json
{
  "deck_sha256": "<PPTX hash from render.json>",
  "pages": [
    {"slide": 1, "status": "passed", "preview_sha256": "<PNG hash>", "observation": "Title and source caption match the slide plan and fit the grid."}
  ]
}
```

When required checks fail, the gate exits 2 and does not publish the candidate. Rebuild or re-export as warranted, preserve the verified artifacts, and report exact deficiencies if the attempt remains partial. Missing optional font-inventory tooling, geometry drift and suspected aspect-ratio issues remain review findings. The gate requires observations tied to the current export, and the Agent is responsible for producing honest review observations.

For a single native chart plot with a flat category axis, use `chart_categories` and an ordered `expected` list of labels to verify category order independently of `chart_series`. For multi-plot, hierarchical or noncategorical charts compare the correct native data and rendered series/legend binding explicitly. Include a short `text` check for any qualifier whose absence would change the scientific meaning. Check critical rendered values, units and labels with `qa.pdf_anchors`. The [render checks](render.md#recover-missing-text-in-the-pdf) are in addition to checks on the editable deck.
