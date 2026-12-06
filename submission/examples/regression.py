"""Exercise the delivery gate with synthetic positive and negative fixtures."""
import argparse
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory

from pptx import Presentation
from pptx.chart.data import CategoryChartData


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")


def check_category_order(skill, source, tests):
    deck = Presentation(source)
    shape = next(shape for shape in deck.slides[1].shapes if shape.shape_id == 4)
    data = CategoryChartData()
    data.categories = ["Gravel", "Bare soil", "Mulch"]
    data.add_series("Runoff", list(shape.chart.series[0].values))
    shape.chart.replace_data(data)
    swapped = tests / "swapped-categories.pptx"
    report = tests / "category-audit.json"
    deck.save(swapped)
    run([
        sys.executable, str(skill / "scripts/audit.py"), str(swapped),
        "--plan", str(skill / "examples/plan.json"), "--out", str(report),
    ], check=True)
    records = json.loads(report.read_text())
    findings = records["issues"]
    assert [(row["code"], row["page"], row["shape"], row["kind"]) for row in findings] == [
        ("evidence_mismatch", 2, 4, "chart_categories")
    ]
    assert any(check["kind"] == "chart_series" and check["passed"]
               for check in records["pages"][1]["evidence"])
    print("PASS: swapped labels identified on slide 2, object 4, with values unchanged.")


def exercise(demo, tests):
    skill = Path(__file__).resolve().parents[1]
    deck = demo / "presentation.pptx"
    render = demo / "render/new/render.json"
    export = json.loads(render.read_text())
    review = tests / "review.json"
    review_data = {
        "deck_sha256": export["input"]["sha256"],
        "pages": [
            {"slide": i, "status": "passed", "preview_sha256": preview["sha256"],
             "observation": "Simulated review for the fictional interface fixture."}
            for i, preview in enumerate(export["previews"], 1)
        ],
    }
    write(review, review_data)
    candidate = tests / "candidate.json"
    write(candidate, {"case_id": "SYN-RUNOFF", "status": "complete"})
    report = tests / "report.json"
    check = [
        sys.executable, str(skill / "scripts/deliver.py"), "--plan", str(skill / "examples/plan.json"),
        "--render", str(render), "--review", str(review), "--candidate", str(candidate),
        "--output", str(demo), "--report", str(report), "--result-key", "status",
    ]
    result = demo / "result.json"
    if result.exists():
        raise ValueError("run the example in a fresh directory before this regression")
    run([*check, "--deck", str(deck), "--required", "render/new/presentation.pdf"], check=True)
    assert json.loads(result.read_text()) == json.loads(candidate.read_text())
    result.unlink()
    check_category_order(skill, deck, tests)

    broken = demo / "regression-synthetic-broken.pptx"
    if broken.exists():
        raise ValueError("a previous regression fixture exists")
    changed = Presentation(deck)
    slide = changed.slides[1]
    objects = {shape.shape_id: shape for shape in slide.shapes}
    caption = objects[3]
    caption.text = caption.text.replace("30 mm", "30 cm").replace("Table 1", "Table 2")
    data = CategoryChartData()
    data.categories = ["Bare soil", "Gravel", "Mulch"]
    data.add_series("Runoff", [18, 11, 17])
    objects[4].chart.replace_data(data)
    objects[4].chart.value_axis.axis_title.text_frame.text = "Runoff depth (cm)"
    slide.notes_slide.notes_text_frame.text = "Misassigned note"
    changed.save(broken)
    try:
        review_data["pages"][0]["preview_sha256"] = "stale-review"
        write(review, review_data)
        partial = {"case_id": "SYN-RUNOFF", "status": "partial"}
        write(result, partial)
        attempt = run([*check, "--deck", str(broken), "--required", "missing-required.json"])
        assert attempt.returncode == 2 and json.loads(result.read_text()) == partial
        failures = json.loads(report.read_text())["failures"]
        codes = {item["code"] for item in failures}
        assert {"evidence_mismatch", "notes_content_mismatch", "export_deck_hash_mismatch",
                "missing_delivery_file", "review_page_unverified"} <= codes
        assert {(item["page"], item["shape"]) for item in failures
                if item["code"] == "evidence_mismatch"} == {(2, 3), (2, 4)}
        assert any(item.get("kind") == "chart_series" for item in failures)
        print("PASS: expected blockers identified:", ", ".join(sorted(codes)))
    finally:
        broken.unlink()
        result.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demo", type=Path)
    with TemporaryDirectory() as temporary:
        exercise(parser.parse_args().demo.resolve(), Path(temporary))
