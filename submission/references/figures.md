# Figures, tables and editable charts

**Input**: source ledger, original visual or verified data, slide role and available box. **Output**: `pages[].visuals` plus a record of figure ID, source, treatment and review.

Use the source ledger to match paper figure, table and panel IDs to the requested slide. Verify numbers, units, series and the intended scale before deciding whether to use a native chart or original image. The helper supports editable line, bar and column charts with verified numeric values, and editable rectangular tables. Keep a source visual when the helper cannot faithfully reproduce it, such as complex plots with uncertainty or multiple axes. Use a compatible native path when the case explicitly requires editable elements.

For an image, fit the complete source proportionally inside the assigned box. Use crop only with explicit review or prepare a separate derivative that trims margins while preserving labels, panels, axes, units, legends and scale bars. Record original and displayed bounds. For vector sources prefer a supported preserving route when fidelity and tool compatibility allow it. Where a raster derivative is needed, select appropriate resolution, retain source identity and record the conversion. Use identical panel widths or a shared baseline where that helps comparison.

Check rendered labels and captions at reading size. Verify each number and visual citation against the source and every cited figure against the actual placed object. The audit reports picture size, crop parameters and suspected aspect-ratio distortions. Dynamic information such as text inside an image and scientific correspondence still requires a rendered/source comparison.
