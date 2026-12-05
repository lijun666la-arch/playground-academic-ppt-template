"""Check a reopened deck against its plan and export record."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from check_evidence import check_slide
from pdf_text import check_pdf_text
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.oxml.ns import qn
from pptx.util import Inches

ROLES = {
    PP_PLACEHOLDER.TITLE: "title",
    PP_PLACEHOLDER.CENTER_TITLE: "title",
    PP_PLACEHOLDER.FOOTER: "footer",
    PP_PLACEHOLDER.SLIDE_NUMBER: "slide_number",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(shape):
    return shape.text if shape.has_text_frame else None


def notes(slide):
    if not slide.has_notes_slide:
        return None
    frame = slide.notes_slide.notes_text_frame
    return frame.text if frame is not None else None


def dimensions(shape):
    bounds = (shape.left, shape.top, shape.width, shape.height)
    return bounds if all(value is not None for value in bounds) else None


def register_roles(slide, page):
    roles = {}
    shapes = {shape.shape_id: shape for shape in slide.shapes}
    for shape in slide.placeholders:
        role = ROLES.get(shape.placeholder_format.type)
        if role and role not in roles:
            roles[role] = shape
    for role, identifier in page.get("qa", {}).get("roles", {}).items():
        roles[role] = shapes.get(identifier)
    return roles


def export_checks(deck, report_path, slide_count, issue):
    report = read_json(report_path)
    if report["input"]["sha256"] != digest(deck):
        issue("export_deck_hash_mismatch")
    if report["page_count"] != slide_count or len(report["previews"]) != slide_count:
        issue("export_page_count_mismatch")
    for member in [report["pdf"], *report["previews"]]:
        path = report_path.parent / member["file"]
        if not path.is_file() or digest(path) != member["sha256"]:
            issue("export_artifact_mismatch", file=member["file"])
    return report.get("exported_fonts")


def audit(deck_path, plan_path, render_path, starting_path):
    plan = read_json(plan_path)
    deck = Presentation(deck_path)
    starting = Presentation(starting_path) if starting_path else None
    issues = []

    def issue(code, **details):
        issues.append({"code": code, **details})

    pages = []
    groups = defaultdict(list)
    slide_count = len(deck.slides)
    if slide_count != plan["slide_count"] or slide_count != len(plan["pages"]):
        issue("slide_count_mismatch", expected=plan["slide_count"], actual=slide_count)
    for number, (slide, page) in enumerate(zip(deck.slides, plan["pages"]), 1):
        qa = page.get("qa", {})
        roles = register_roles(slide, page)
        for role in qa.get("required_roles", []):
            if roles.get(role) is None:
                issue("missing_role", page=number, role=role)
        for role, shape in roles.items():
            if shape is None:
                issue("unknown_role_shape", page=number, role=role)
            else:
                group = qa.get("group")
                if group and dimensions(shape):
                    groups[(group, role)].append((number, shape, dimensions(shape)))
        actual_notes = notes(slide)
        if "notes" in page:
            source_lines = "\n".join(f"- {source}" for source in page["sources"])
            expected = f"{page['notes']}\n\nSources\n{source_lines}"
            if actual_notes != expected:
                issue("notes_content_mismatch", page=number)
        if qa.get("preserve_notes"):
            if starting is None or number > len(starting.slides):
                issue("missing_starting_notes_reference", page=number)
            elif actual_notes != notes(starting.slides[number - 1]):
                issue("notes_preservation_mismatch", page=number)

        pictures = []
        faces = set()
        text_bytes = 0
        for shape in slide.shapes:
            bounds = dimensions(shape)
            if bounds:
                x, y, width, height = bounds
                if min(x, y) < 0 or x + width > deck.slide_width or y + height > deck.slide_height:
                    issue("review_shape_outside_canvas", page=number, shape=shape.shape_id)
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                width_px, height_px = shape.image.size
                crops = [shape.crop_left, shape.crop_top, shape.crop_right, shape.crop_bottom]
                cropped_width = width_px * (1 - crops[0] - crops[2])
                cropped_height = height_px * (1 - crops[1] - crops[3])
                if cropped_width > 0 and cropped_height > 0 and shape.height:
                    source_ratio = cropped_width / cropped_height
                    if abs(shape.width / shape.height / source_ratio - 1) > 0.025:
                        issue("review_picture_distortion", page=number, shape=shape.shape_id)
                pictures.append({"shape": shape.shape_id, "pixels": [width_px, height_px], "crop": crops})
            if shape.has_text_frame:
                text_bytes += len(text(shape).encode("utf-8"))
                for node in shape._element.iter(qn("a:latin"), qn("a:ea"), qn("a:cs")):
                    if node.get("typeface"):
                        faces.add(node.get("typeface"))

        pages.append({
            "slide": number, "layout": slide.slide_layout.name,
            "role_shapes": {role: shape.shape_id for role, shape in roles.items() if shape is not None},
            "pictures": pictures, "explicit_fonts": sorted(faces), "editable_text_bytes": text_bytes,
            "notes_present": bool(actual_notes), "visual_review": "pending",
            "evidence": check_slide(slide, qa, number, issue),
        })

    for (group, role), entries in groups.items():
        reference_page, _, reference = entries[0]
        for number, shape, bounds in entries[1:]:
            if max(abs(old - new) for old, new in zip(reference, bounds)) > Inches(0.08):
                issue("review_role_geometry_drift", page=number, shape=shape.shape_id,
                      reference_page=reference_page, group=group, role=role)
    exported_fonts = export_checks(deck_path, render_path, slide_count, issue) if render_path else None
    pdf_text = None
    if render_path:
        pdf = render_path.parent / read_json(render_path)["pdf"]["file"]
        if pdf.is_file():
            pdf_text = check_pdf_text(deck, plan, pdf, issue)
    if render_path and exported_fonts is None:
        issue("export_font_inventory_unavailable")
    return {
        "deck_sha256": digest(deck_path), "slide_count": slide_count,
        "pages": pages, "issues": issues, "exported_fonts": exported_fonts, "pdf_text": pdf_text,
        "visual_review": "pending",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--render", type=Path)
    parser.add_argument("--starting", type=Path)
    args = parser.parse_args()
    report = audit(args.deck, args.plan, args.render, args.starting)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Audited {report['slide_count']} slides, {len(report['issues'])} findings. Visual review pending.")


if __name__ == "__main__":
    main()
