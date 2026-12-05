"""Publish the reviewed result contract only after delivery checks pass."""
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from audit import audit, digest, read_json


BLOCKING = {
    "slide_count_mismatch", "missing_role", "unknown_role_shape",
    "notes_content_mismatch", "missing_starting_notes_reference", "notes_preservation_mismatch",
    "export_deck_hash_mismatch", "export_page_count_mismatch", "export_artifact_mismatch",
    "pdf_anchor_missing", "pdf_text_unverified",
    "invalid_evidence_check", "missing_required_evidence", "evidence_mismatch",
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        json.dump(data, temp, ensure_ascii=False, indent=2)
        temp.write("\n")
    Path(temp.name).replace(path)


def check_file(path, root, failures):
    try:
        path.resolve().relative_to(root)
    except ValueError:
        failures.append({"code": "artifact_outside_output", "path": str(path)})
        return
    if not path.is_file() or path.stat().st_size == 0:
        failures.append({"code": "missing_delivery_file", "path": str(path)})


def check_review(review, export, slide_count, failures):
    if review.get("deck_sha256") != export["input"]["sha256"]:
        failures.append({"code": "review_deck_hash_mismatch"})
    reviews = review.get("pages")
    if not isinstance(reviews, list) or len(reviews) != slide_count:
        failures.append({"code": "review_page_count_mismatch"})
        return
    for number, (entry, preview) in enumerate(zip(reviews, export["previews"]), 1):
        if (
            not isinstance(entry, dict) or entry.get("slide") != number
            or entry.get("status") != "passed" or entry.get("preview_sha256") != preview["sha256"]
            or not isinstance(entry.get("observation"), str) or not entry["observation"].strip()
        ):
            failures.append({"code": "review_page_unverified", "page": number})


def finish(args):
    root = args.output.resolve()
    result = root / "result.json"
    if args.report.resolve() == result:
        raise ValueError("gate report must be distinct from result.json")
    plan = read_json(args.plan)
    candidate = read_json(args.candidate)
    if not isinstance(candidate, dict):
        raise ValueError("candidate result must be a JSON object")

    export = read_json(args.render)
    verification = audit(args.deck, args.plan, args.render, args.starting)
    failures = [item for item in verification["issues"] if item["code"] in BLOCKING]
    for filename in args.required:
        check_file(root / filename, root, failures)
    check_file(args.deck, root, failures)
    check_file(args.render.parent / export["pdf"]["file"], root, failures)
    keys = set(args.result_key) | {"case_id"}
    for key in sorted(keys - candidate.keys()):
        failures.append({"code": "missing_result_key", "key": key})
    if not plan.get("case_id") or candidate.get("case_id") != plan["case_id"]:
        failures.append({"code": "case_id_mismatch"})
    check_review(read_json(args.review), export, verification["slide_count"], failures)
    report = {
        "gate": "blocked" if failures else "passed",
        "deck_sha256": digest(args.deck), "failures": failures,
        "review_findings": [item for item in verification["issues"] if item["code"] not in BLOCKING],
        "evidence_checks": [{"slide": page["slide"], "checks": page["evidence"]}
                            for page in verification["pages"] if page["evidence"]],
    }
    write_json(args.report, report)
    if failures:
        return False
    write_json(result, candidate)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--render", type=Path, required=True, help="renderer JSON report")
    parser.add_argument("--review", type=Path, required=True, help="visual findings for each current preview")
    parser.add_argument("--candidate", type=Path, required=True, help="candidate result.json outside final path")
    parser.add_argument("--output", type=Path, required=True, help="deliverable root")
    parser.add_argument("--report", type=Path, required=True, help="write gate diagnostics here")
    parser.add_argument("--starting", type=Path)
    parser.add_argument("--required", action="append", default=[], help="additional required path relative to output")
    parser.add_argument("--result-key", action="append", default=[], help="additional required result contract key")
    args = parser.parse_args()
    try:
        if args.candidate.resolve() == args.output.resolve() / "result.json":
            raise ValueError("candidate must be distinct from result.json")
        if not finish(args):
            parser.exit(2, f"Delivery blocked. See {args.report}\n")
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.exit(2, f"Delivery blocked: {exc}\n")
    print(f"Verified result written to {args.output / 'result.json'}")


if __name__ == "__main__":
    main()
