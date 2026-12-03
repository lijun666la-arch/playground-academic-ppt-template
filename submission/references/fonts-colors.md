# Fonts, color and export

**Input**: theme, local font inventory, target language, export fonts and task constraints. **Output**: per-page/font substitution log and visual review evidence.

Inspect theme fonts for Latin, East Asian and complex scripts plus explicit local font settings. When available, use `fc-match` or an equivalent inventory to check candidate families and glyph coverage for the actual text. Theme aliases such as `+mn-lt` refer to the applicable theme, so resolve them before comparing with the PDF. Preserve theme inheritance and existing directly styled runs where the case requires it. Prefer a metrically close installed family with the required glyphs when the intended family cannot be used. Record requested face, effective face if observed, evidence and affected pages. Where no tool establishes the effective font, record that as unverified.

Use the theme's text/background pair and a purposeful accent. Compare foreground to the actual rendered background. Check chart series and uncertainty marks in grayscale if printability matters. Keep color and a second cue such as direct labels or markers for important distinctions. Examine mixed-script punctuation, Greek letters, symbols, subscripts and units, since different glyph coverage can change line breaks and even scientific meaning.

Check the PDF font inventory if available and inspect wrapping on the pages using a replacement. The audit lists explicit slide text faces. It does not infer effective theme fonts or claim that the presence of a family proves every glyph rendered correctly.
