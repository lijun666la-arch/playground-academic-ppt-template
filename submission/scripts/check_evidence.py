"""Compare source-checked expectations with editable slide objects."""
import math
import re
import unicodedata
from numbers import Real

from pptx.enum.shapes import MSO_SHAPE_TYPE


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def match_text(observed, expected, mode):
    observed, expected = normalized(observed), normalized(expected)
    if mode == "exact":
        return observed == expected
    # Avoid matching "7 mm" inside "17 mm", "-7 mm" or "0.7 mm".
    left = r"(?<![A-Za-z0-9_.\-+−])" if expected[0].isascii() and expected[0].isalnum() else ""
    right = r"(?![A-Za-z0-9_/²³⁰¹⁴⁵⁶⁷⁸⁹])" if expected[-1].isascii() and expected[-1].isalnum() else ""
    return re.search(left + re.escape(expected) + right, observed) is not None


def slide_shapes(collection):
    for shape in collection:
        yield shape
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from slide_shapes(shape.shapes)


def observed_value(shape, check):
    kind = check["kind"]
    if kind == "text" and shape.has_text_frame:
        return shape.text
    if kind == "table_cell" and shape.has_table:
        row, column = check["row"], check["column"]
        if 0 <= row < len(shape.table.rows) and 0 <= column < len(shape.table.columns):
            return shape.table.cell(row, column).text
    if kind == "chart_series" and shape.has_chart:
        series = [s for s in shape.chart.series if s.name == check["series"]]
        if len(series) == 1:
            return list(series[0].values)
    if kind == "chart_categories" and shape.has_chart:
        plots = shape.chart.plots
        if len(plots) == 1 and plots[0].categories.depth == 1:
            return [category.label for category in plots[0].categories]
    if kind == "chart_value_axis" and shape.has_chart:
        try:
            axis = shape.chart.value_axis
        except ValueError:
            return None
        if axis.has_title:
            return axis.axis_title.text_frame.text
    return None


def valid_check(check):
    if not isinstance(check, dict) or not isinstance(check.get("source"), str):
        return False
    if not check["source"].strip() or type(check.get("shape")) is not int:
        return False
    kind, expected = check.get("kind"), check.get("expected")
    if kind == "chart_categories":
        return isinstance(expected, list) and bool(expected) and all(isinstance(v, str) for v in expected)
    if kind == "chart_series":
        return (
            isinstance(check.get("series"), str) and isinstance(expected, list) and bool(expected)
            and all(value is None or (isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value))
                    for value in expected)
        )
    if kind == "table_cell" and any(type(check.get(key)) is not int for key in ("row", "column")):
        return False
    return (
        kind in ("text", "table_cell", "chart_value_axis")
        and isinstance(expected, str) and bool(expected.strip())
        and check.get("match", "exact") in ("exact", "contains")
    )


def check_slide(slide, qa, number, issue):
    expected = qa.get("evidence", [])
    if not isinstance(expected, list):
        issue("invalid_evidence_check", page=number)
        return []
    if qa.get("require_evidence") and not expected:
        issue("missing_required_evidence", page=number)
    shapes = {shape.shape_id: shape for shape in slide_shapes(slide.shapes)}
    results = []
    for check in expected:
        if not valid_check(check):
            issue("invalid_evidence_check", page=number)
            continue
        shape_id = check["shape"]
        shape = shapes.get(shape_id)
        actual = observed_value(shape, check) if shape is not None else None
        target = check["expected"]
        if isinstance(actual, str):
            passed = match_text(actual, target, check.get("match", "exact"))
        elif check["kind"] == "chart_categories" and actual is not None:
            passed = list(map(normalized, actual)) == list(map(normalized, target))
        else:
            passed = actual is not None and actual == target
        result = {
            "shape": shape_id, "kind": check["kind"], "source": check["source"],
            "expected": target, "observed": actual, "passed": passed,
        }
        results.append(result)
        if not passed:
            issue("evidence_mismatch", page=number, **result)
    return results
