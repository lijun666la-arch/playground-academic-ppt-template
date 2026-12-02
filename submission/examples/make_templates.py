"""Make two editable synthetic templates with distinct master artwork."""
import argparse
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches


def make(destination, color):
    deck = Presentation()
    master = deck.slide_masters[0]
    sample = deck.slides.add_slide(deck.slide_layouts[5])
    stripe = sample.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(7.34), deck.slide_width, Inches(0.16)
    )
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = RGBColor.from_string(color)
    stripe.line.fill.background()
    master.shapes._spTree.insert_element_before(stripe._element, "p:extLst")
    stripe._element.xpath(".//p:cNvPr")[0].set("id", "40")
    sample.shapes.title.text = "Example template page"
    deck.save(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    out = parser.parse_args().directory
    out.mkdir(parents=True, exist_ok=True)
    make(out / "baseline-template.pptx", "798B92")
    make(out / "target-template.pptx", "006D68")
