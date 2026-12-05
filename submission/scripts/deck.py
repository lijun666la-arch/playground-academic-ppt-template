"""Inspect, build, adapt and check editable PowerPoint presentations."""
import argparse
import hashlib
import json
import math
import re
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import pptx
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.parts.image import Image
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.opc.constants import RELATIONSHIP_TARGET_MODE as RTM
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part, _Relationship
from pptx.opc.packuri import PackURI
from pptx.oxml.ns import qn
from pptx.util import Pt

FURNITURE = {PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER}
EMU = 914400


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def box(shape):
    return [shape.left, shape.top, shape.width, shape.height]


def geometry(values):
    if len(values) != 4 or not all(math.isfinite(v) for v in values):
        raise ValueError("box requires four finite inch values")
    if min(values[:2]) < 0 or min(values[2:]) <= 0:
        raise ValueError("box requires nonnegative position and positive size")
    return [round(v * EMU) for v in values]


def shapes_info(shapes):
    return [
        {
            "id": s.shape_id, "name": s.name, "type": str(s.shape_type),
            "placeholder": s.placeholder_format.idx if s.is_placeholder else None,
            "role": str(s.placeholder_format.type) if s.is_placeholder else None,
            "inches": [round(v / EMU, 3) if v is not None else None for v in box(s)],
            "text": s.text if s.has_text_frame else None,
        }
        for s in shapes
    ]


def describe(file):
    deck = Presentation(file)
    return {
        "canvas_inches": [deck.slide_width / EMU, deck.slide_height / EMU],
        "masters": [
            {
                "master": i, "sha256": digest(m.part.blob),
                "layouts": [
                    {"layout": j, "name": layout.name, "shapes": shapes_info(layout.shapes)}
                    for j, layout in enumerate(m.slide_layouts)
                ],
            }
            for i, m in enumerate(deck.slide_masters)
        ],
        "slides": [
            {
                "slide": i, "layout_name": s.slide_layout.name,
                "shapes": shapes_info(s.shapes),
                "notes": s.notes_slide.notes_text_frame.text
                if s.has_notes_slide and s.notes_slide.notes_text_frame else None,
            }
            for i, s in enumerate(deck.slides, 1)
        ],
    }


def inherited_hashes(layout):
    master = layout.slide_master.part
    theme = master.part_related_by(RT.THEME)
    return {
        "layout": digest(layout.part.blob),
        "master": digest(master.blob),
        "theme": digest(theme.blob),
    }


def import_masters(template, deck):
    """Clone the source master graph with its original XML relationship IDs."""
    package = deck.part.package
    occupied = {str(p.partname) for p in package.iter_parts()}
    imported = {}

    def clone(original):
        if original in imported:
            return imported[original]
        stem, dot, extension = str(original.partname).rpartition(".")
        stem = re.sub(r"\d+$", "", stem)
        index = 1
        candidate = f"{stem}{index}{dot}{extension}"
        while candidate in occupied:
            index += 1
            candidate = f"{stem}{index}{dot}{extension}"
        occupied.add(candidate)
        part = Part(PackURI(candidate), original.content_type, package, original.blob)
        imported[original] = part
        for rel in original.rels.values():
            target = rel.target_ref if rel.is_external else clone(rel.target_part)
            mode = RTM.EXTERNAL if rel.is_external else RTM.INTERNAL
            part.rels._rels[rel.rId] = _Relationship(
                part.partname.baseURI, rel.rId, rel.reltype, mode, target
            )
        return part

    master_ids = deck.part._element.sldMasterIdLst
    for master in template.slide_masters:
        part = clone(master.part)
        rid = deck.part.relate_to(part, RT.SLIDE_MASTER)
        next_id = max(int(item.get("id")) for item in master_ids) + 1 if len(master_ids) else 2147483648
        entry = master_ids._add_sldMasterId()
        entry.set("id", str(next_id))
        entry.set("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id", rid)
    return imported


def layout_for(template, page):
    master_index, layout_index = page["layout"]
    if min(master_index, layout_index) < 0:
        raise ValueError("layout indices must be nonnegative")
    return template.slide_masters[master_index].slide_layouts[layout_index]


def resize_canvas(deck, template, pages, mode):
    if mode != "explicit":
        raise ValueError("starting deck and template sizes differ; use an explicit placement plan")
    for number, (slide, page) in enumerate(zip(deck.slides, pages), 1):
        for shape in slide.shapes:
            moves = page.get("move", {})
            keep = page.get("keep_geometry", [])
            idx = shape.placeholder_format.idx if shape.is_placeholder else None
            inherits = idx is not None and idx in page.get("inherit_geometry", [])
            choices = sum((str(shape.shape_id) in moves, shape.shape_id in keep, inherits))
            if choices != 1:
                raise ValueError(
                    f"slide {number} shape {shape.shape_id}: write one canvas decision "
                    "(move, keep_geometry, or inherit_geometry)"
                )
    deck.slide_width, deck.slide_height = template.slide_width, template.slide_height


def rebind(deck, template, pages, selected):
    old_masters = list(deck.part._element.sldMasterIdLst)
    imported = import_masters(template, deck)
    for slide, page, layout in zip(deck.slides, pages, selected):
        ids = {s.placeholder_format.idx: s for s in layout.placeholders}
        mapping = page.get("placeholder_map", {})
        used = set()
        for shape in list(slide.placeholders):
            idx = shape.placeholder_format.idx
            target = mapping.get(str(idx), idx)
            if target in used:
                raise ValueError(f"slide {slide.slide_id}: duplicate mapped placeholder {target}")
            if target not in ids or (
                str(idx) not in mapping and ids[target].placeholder_format.type != shape.placeholder_format.type
            ):
                if idx not in page.get("keep_local_placeholders", []) or any(v is None for v in box(shape)):
                    raise ValueError(f"slide {slide.slide_id}: incompatible placeholder {idx}; choose a compatible layout or a reviewed rebuild")
                shape.left, shape.top, shape.width, shape.height = box(shape)
                ph = shape._element.xpath(".//p:ph")[0]
                ph.getparent().remove(ph)
                continue
            used.add(target)
            if str(idx) in mapping:
                ph = shape._element.xpath(".//p:ph")[0]
                target_ph = ids[target]._element.xpath(".//p:ph")[0]
                for key in ("idx", "type", "sz", "orient"):
                    if key in target_ph.attrib:
                        ph.set(key, target_ph.get(key))
                    else:
                        ph.attrib.pop(key, None)
            if idx in page.get("inherit_geometry", []):
                props = shape._element.find(qn("p:spPr"))
                transform = props.find(qn("a:xfrm")) if props is not None else None
                if transform is not None:
                    props.remove(transform)
        # Keep the existing relationship ID and every other slide-local relationship.
        rel = next(r for r in slide.part.rels.values() if r.reltype == RT.SLIDE_LAYOUT)
        slide.part.rels._rels[rel.rId] = _Relationship(
            slide.part.partname.baseURI, rel.rId, RT.SLIDE_LAYOUT, RTM.INTERNAL, imported[layout.part]
        )
    master_ids = deck.part._element.sldMasterIdLst
    for node in old_masters:
        rid = node.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        master_ids.remove(node)
        deck.part.drop_rel(rid)
    stream = BytesIO()
    deck.save(stream)
    stream.seek(0)
    return Presentation(stream)


def set_text(slide, item, warnings):
    idx = item.get("placeholder")
    try:
        shape = slide.placeholders[idx] if idx is not None else None
    except KeyError:
        shape = None
    if shape is None:
        shape = slide.shapes.add_textbox(*geometry(item["box"]))
        if "pt" not in item:
            raise ValueError("a fallback text box requires an explicit readable pt")
        warnings.append({"code": "textbox_fallback", "placeholder": idx, "shape": shape.shape_id})
    if not shape.has_text_frame:
        raise ValueError(f"placeholder {idx} has no text frame")
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
    for i, content in enumerate(item["lines"]):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.text = content
        if "pt" in item:
            paragraph.font.size = Pt(item["pt"])
    if "box" in item:
        shape.left, shape.top, shape.width, shape.height = geometry(item["box"])
    return shape


def replace(slide, edit):
    shape = next((s for s in slide.shapes if s.shape_id == edit["shape_id"]), None)
    if shape is None or not shape.has_text_frame or not edit["old"]:
        raise ValueError(f"invalid replacement target {edit['shape_id']}")
    old, new = edit["old"], edit["new"]
    if "\n" in old or "\n" in new:
        raise ValueError("local replacements must remain within one paragraph")
    matches = []
    for paragraph in shape.text_frame.paragraphs:
        # Use existing run styles and avoid edits across fields or soft line breaks.
        text = "".join(run.text for run in paragraph.runs)
        if text == paragraph.text and old in text:
            matches.extend((paragraph, match.start()) for match in re.finditer(re.escape(old), text))
    if len(matches) != 1:
        raise ValueError(f"shape {shape.shape_id}: expected one editable match, found {len(matches)}")
    paragraph, begin = matches[0]
    end = begin + len(old)
    pos = 0
    for run in paragraph.runs:
        original = run.text
        limit = pos + len(original)
        if pos < end and limit > begin:
            prefix = original[:max(0, begin - pos)]
            suffix = original[max(0, end - pos):]
            run.text = prefix + (new if pos <= begin else "") + suffix
        pos = limit
    return shape


def add_visual(slide, item, base, warnings):
    x, y, w, h = geometry(item["box"])
    if item["kind"] == "image":
        path = base / item["file"]
        image = Image.from_file(str(path))
        iw, ih = image.size
        factor = min(w / iw, h / ih)
        width, height = round(iw * factor), round(ih * factor)
        if min(iw, ih) < 480:
            warnings.append({"code": "inspect_image_resolution", "file": item["file"]})
        shape = slide.shapes.add_picture(str(path), x + (w - width) // 2, y + (h - height) // 2, width, height)
        shape._element.xpath(".//p:cNvPr")[0].set("descr", item.get("alt", item["file"]))
        return shape
    if item["kind"] == "table":
        rows = item["rows"]
        if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("table must be nonempty and rectangular")
        shape = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, h)
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = shape.table.cell(i, j)
                cell.text = str(value)
                if "pt" in item:
                    cell.text_frame.paragraphs[0].font.size = Pt(item["pt"])
        return shape
    if item["kind"] == "chart":
        chart_type = {
            "line": XL_CHART_TYPE.LINE_MARKERS,
            "bar": XL_CHART_TYPE.BAR_CLUSTERED,
            "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        }[item["type"]]
        data = CategoryChartData()
        data.categories = item["categories"]
        for series in item["series"]:
            if len(series["values"]) != len(item["categories"]) or any(
                not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v)
                for v in series["values"]
            ):
                raise ValueError("invalid chart series")
            data.add_series(series["name"], series["values"])
        shape = slide.shapes.add_chart(chart_type, x, y, w, h, data)
        chart = shape.chart
        chart.has_legend = len(item["series"]) > 1
        chart.value_axis.has_title = True
        chart.value_axis.axis_title.text_frame.text = item["axis"]
        if "minimum" in item:
            chart.value_axis.minimum_scale = item["minimum"]
        return shape
    raise ValueError(f"unsupported visual kind {item['kind']}")


def audit_geometry(shapes, slide_width, slide_height, edited):
    warnings = []
    active = [s for s in shapes if s.shape_id in edited]
    for i, shape in enumerate(active):
        x, y, w, h = box(shape)
        if any(v is None for v in (x, y, w, h)) or w <= 0 or h <= 0:
            warnings.append({"code": "unresolved_geometry", "shape": shape.shape_id})
            continue
        if min(x, y) < 0 or x + w > slide_width or y + h > slide_height:
            warnings.append({"code": "outside_canvas", "shape": shape.shape_id})
        for peer in active[:i]:
            a, b, c, d = box(peer)
            if any(v is None for v in (a, b, c, d)):
                continue
            overlap = max(0, min(x+w, a+c) - max(x, a)) * max(0, min(y+h, b+d) - max(y, b))
            if overlap > 0.04 * min(w*h, c*d):
                warnings.append({"code": "inspect_overlap", "shapes": [peer.shape_id, shape.shape_id]})
    return warnings


def build(template_path, plan_path, output, starting):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    pages = plan["pages"]
    if not pages or plan["slide_count"] != len(pages):
        raise ValueError("plan does not match the required slide count")
    if starting and starting.resolve() == output.resolve():
        raise ValueError("output must be distinct from starting deck")
    if template_path.resolve() == output.resolve():
        raise ValueError("output must be distinct from template")
    template = Presentation(template_path)
    selected = [layout_for(template, page) for page in pages]
    expected = [inherited_hashes(layout) for layout in selected]
    retargeted = False
    resized = False
    if starting:
        deck = Presentation(starting)
        if len(deck.slides) != len(pages):
            raise ValueError("starting deck and plan slide counts differ")
        actual = [inherited_hashes(s.slide_layout) for s in deck.slides]
        resized = (deck.slide_width, deck.slide_height) != (template.slide_width, template.slide_height)
        if resized:
            resize_canvas(deck, template, pages, plan.get("canvas_mode"))
        if resized or expected != actual:
            deck = rebind(deck, template, pages, selected)
            retargeted = True
    else:
        deck = template
        ids = deck.slides._sldIdLst
        for node in list(ids):
            ids.remove(node)
            deck.part.drop_rel(node.rId)
        for layout in selected:
            deck.slides.add_slide(layout)

    report = []
    for i, (slide, page) in enumerate(zip(deck.slides, pages), 1):
        if not page["claim"].strip() or not page["sources"]:
            raise ValueError(f"slide {i} requires a claim and source locators")
        warnings = []
        edited = []
        changes = []
        if retargeted:
            changes.append({
                "action": "retarget_layout", "layout": page["layout"],
                "placeholder_map": page.get("placeholder_map", {}),
                "inherit_geometry": page.get("inherit_geometry", []),
                "keep_local_placeholders": page.get("keep_local_placeholders", []),
            })
        if resized:
            changes.append({"action": "adapt_canvas", "keep_geometry": page.get("keep_geometry", [])})
        if page.get("inherit_background"):
            content = slide._element.find(qn("p:cSld"))
            background = content.find(qn("p:bg"))
            if background is not None:
                content.remove(background)
            slide._element.attrib.pop("showMasterSp", None)
            changes.append({"action": "inherit_background_and_master_shapes"})
        if slide._element.get("showMasterSp") in {"0", "false"}:
            warnings.append({"code": "master_artwork_hidden"})
        for shape_id, bounds in page.get("move", {}).items():
            shape = next((s for s in slide.shapes if s.shape_id == int(shape_id)), None)
            if shape is None:
                raise ValueError(f"slide {i}: move shape {shape_id} was not found")
            shape.left, shape.top, shape.width, shape.height = geometry(bounds)
            edited.append(shape.shape_id)
            changes.append({"action": "move_shape", "shape": shape.shape_id, "box_inches": bounds})
        for item in page.get("text", []):
            shape = set_text(slide, item, warnings)
            edited.append(shape.shape_id)
            changes.append({"action": "write_text", "shape": shape.shape_id})
        for item in page.get("replacements", []):
            shape = replace(slide, item)
            edited.append(shape.shape_id)
            changes.append({"action": "replace_text", **item})
        for item in page.get("visuals", []):
            if not item.get("source"):
                raise ValueError(f"slide {i} visual missing source locator")
            shape = add_visual(slide, item, plan_path.parent, warnings)
            edited.append(shape.shape_id)
            changes.append({"action": item["kind"], "shape": shape.shape_id, "source": item["source"]})
        if not starting:
            for shape in list(slide.placeholders):
                if shape.shape_id not in edited and shape.placeholder_format.type not in FURNITURE:
                    node = shape._element
                    node.getparent().remove(node)
            if not any(shape.has_text_frame and shape.text.strip() for shape in slide.shapes):
                raise ValueError(f"slide {i} has no editable text")
        if "notes" in page:
            frame = slide.notes_slide.notes_text_frame
            if frame is None:
                raise ValueError(f"slide {i} notes body is unavailable")
            locators = "\n".join(f"- {src}" for src in page["sources"])
            frame.text = f"{page['notes']}\n\nSources\n{locators}"
            changes.append({"action": "write_notes"})
        seconds = page.get("seconds")
        if seconds is not None and (not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0):
            raise ValueError(f"slide {i}: seconds must be positive")
        warnings.extend(audit_geometry(slide.shapes, deck.slide_width, deck.slide_height, set(edited)))
        if resized:
            outside = [
                finding for finding in audit_geometry(
                    slide.shapes, deck.slide_width, deck.slide_height,
                    {shape.shape_id for shape in slide.shapes},
                ) if finding["code"] in ("outside_canvas", "unresolved_geometry")
            ]
            if outside:
                raise ValueError(f"slide {i}: geometry does not fit the target canvas: {outside}")
        report.append({
            "slide": i, "claim": page["claim"], "sources": page["sources"],
            "layout": slide.slide_layout.name, "layout_index": page["layout"],
            "seconds": seconds, "notes_written": "notes" in page,
            "visual_sources": [item["source"] for item in page.get("visuals", [])],
            "uncertainty": page.get("uncertainty", []),
            "template_sha256": expected[i-1], "changes": changes, "warnings": warnings,
        })
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        work = Path(temporary) / output.name
        deck.save(work)
        reopened = Presentation(work)
        actual = [inherited_hashes(s.slide_layout) for s in reopened.slides]
        if expected != actual or len(reopened.slides) != len(pages):
            raise ValueError("reopened presentation does not match the target layout/master/theme chain")
        if (reopened.slide_width, reopened.slide_height) != (deck.slide_width, deck.slide_height):
            raise ValueError("reopened presentation changed canvas dimensions")
        for entry, slide in zip(report, reopened.slides):
            if entry["notes_written"]:
                frame = slide.notes_slide.notes_text_frame
                if frame is None or "Sources\n" not in frame.text:
                    raise ValueError(f"slide {entry['slide']} failed notes verification")
        work.replace(output)
    timed = [p["seconds"] for p in report if p["seconds"] is not None]
    return {
        "case_id": plan.get("case_id"),
        "slide_count": len(report),
        "canvas_inches": [deck.slide_width / EMU, deck.slide_height / EMU],
        "duration_seconds": sum(timed) if len(timed) == len(report) else None,
        "template_sha256": digest(template_path.read_bytes()),
        "starting_deck_sha256": digest(starting.read_bytes()) if starting else None,
        "deck_sha256": digest(output.read_bytes()), "python_pptx": pptx.__version__,
        "pages": report,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("file", type=Path)
    make = sub.add_parser("build")
    make.add_argument("--template", type=Path, required=True)
    make.add_argument("--plan", type=Path, required=True)
    make.add_argument("--output", type=Path, required=True)
    make.add_argument("--report", type=Path, required=True)
    make.add_argument("--starting", type=Path)
    options = parser.parse_args()
    try:
        if options.command == "inspect":
            print(json.dumps(describe(options.file), ensure_ascii=False, indent=2))
        else:
            if options.report.resolve() in {p.resolve() for p in
                    [options.template, options.plan, options.output, options.starting] if p}:
                raise ValueError("report must have its own path")
            report = build(options.template, options.plan, options.output, options.starting)
            options.report.parent.mkdir(parents=True, exist_ok=True)
            write_json(options.report, report)
            print(f"Verified {report['slide_count']} template inheritance chains in {options.output}")
    except Exception as exc:
        parser.exit(2, f"deck: {exc}\n")


if __name__ == "__main__":
    main()
