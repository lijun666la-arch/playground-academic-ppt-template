"""Generate one editable test slide per candidate font for an actual source phrase."""
import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True, help="short string from the case, including required glyphs")
    parser.add_argument("--font", action="append", required=True)
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--out", type=Path, required=True, help="fresh working directory")
    args = parser.parse_args()
    if not args.text.strip() or len(args.text) > 160 or not all(f.strip() for f in args.font):
        parser.error("supply a nonempty phrase up to 160 characters and valid candidate font names")
    if any((args.out / name).exists() for name in ("font-probe.pptx", "font-probe-plan.json")):
        parser.error("choose a fresh directory")
    deck = Presentation()
    pages = []
    for font in args.font:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        label = slide.shapes.add_textbox(Inches(0.65), Inches(0.7), Inches(8.7), Inches(0.7))
        label.text = font
        shape = slide.shapes.add_textbox(Inches(0.65), Inches(2), Inches(8.7), Inches(3.3))
        run = shape.text_frame.paragraphs[0].add_run()
        run.text = args.text
        run.font.size = Pt(24)
        run.font.name = font
        props = run._r.get_or_add_rPr()
        props.set("lang", args.language)
        face = OxmlElement("a:ea")
        face.set("typeface", font)
        props.append(face)
        pages.append({"font": font, "qa": {"pdf_anchors": [args.text]}})
    args.out.mkdir(parents=True, exist_ok=True)
    deck.save(args.out / "font-probe.pptx")
    (args.out / "font-probe-plan.json").write_text(
        json.dumps({"slide_count": len(pages), "pages": pages}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
