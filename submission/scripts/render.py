"""Export a PPTX, or validate an alternate PDF export, and rasterize with Poppler."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def run(cmd, timeout=90):
    result = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or str(cmd))
    return result.stdout.strip(), result.stderr.strip()


def artifact(file):
    return {
        "file": file.name, "bytes": file.stat().st_size,
        "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("--slides", required=True, type=int)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--office", help="alternate LibreOffice executable")
    parser.add_argument("--candidate-pdf", type=Path, help="PDF exported from this same PPTX by another renderer")
    parser.add_argument("--renderer-label", help="renderer name/version for --candidate-pdf")
    options = parser.parse_args()
    if options.slides < 1 or options.deck.suffix.lower() != ".pptx":
        parser.error("supply a PPTX and positive slide count")
    if bool(options.candidate_pdf) != bool(options.renderer_label):
        parser.error("--candidate-pdf requires --renderer-label and vice versa")
    if options.candidate_pdf and options.office:
        parser.error("choose --candidate-pdf or --office")
    office = options.office or shutil.which("soffice") or shutil.which("libreoffice")
    raster = shutil.which("pdftoppm")
    if not raster or (not office and not options.candidate_pdf):
        parser.exit(2, "render: pdftoppm and LibreOffice or a candidate PDF are required\n")
    try:
        options.out.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=options.out) as directory:
            base = Path(directory).resolve()
            pdf = base / f"{options.deck.stem}.pdf"
            if options.candidate_pdf:
                shutil.copyfile(options.candidate_pdf, pdf)
                office_stderr = ""
                version = options.renderer_label
            else:
                _, office_stderr = run([
                    office, f"-env:UserInstallation={(base / 'profile').as_uri()}", "--headless",
                    "--convert-to", "pdf", "--outdir", str(base), str(options.deck.resolve()),
                ])
                version, _ = run([office, "--version"], timeout=20)
            if not pdf.is_file() or pdf.stat().st_size == 0:
                raise RuntimeError("LibreOffice produced no PDF")
            _, raster_stderr = run([raster, "-r", "120", "-png", str(pdf), str(base / "slide")])
            pages = sorted(base.glob("slide-*.png"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
            numbers = [int(p.stem.rsplit("-", 1)[1]) for p in pages]
            if numbers != list(range(1, options.slides + 1)):
                raise RuntimeError(f"rendered pages {numbers} differ from expected {options.slides}")

            font_log = None
            if shutil.which("pdffonts"):
                font_log, _ = run(["pdffonts", str(pdf)])
            per_page_text = None
            if shutil.which("pdftotext"):
                extracted, _ = run(["pdftotext", "-layout", str(pdf), "-"])
                per_page_text = [len(re.sub(r"\s", "", page)) for page in extracted.split("\f")]
                per_page_text = per_page_text[:options.slides]
            raster_out, raster_err = run([raster, "-v"], timeout=10)
            report = {
                "input": artifact(options.deck), "pdf": artifact(pdf),
                "previews": [artifact(page) for page in pages], "page_count": len(pages),
                "renderer": version, "export_source": "alternate_pdf" if options.candidate_pdf else "libreoffice",
                "pdf_rasterizer": (raster_out or raster_err).splitlines()[0],
                "exported_fonts": font_log, "extractable_nonspace_chars": per_page_text,
                "diagnostics": [item for item in (office_stderr, raster_stderr) if item],
                "visual_review": "pending",
            }
            for file in [pdf, *pages]:
                file.replace(options.out / file.name)
            (options.out / "render.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        print(f"Rendered {len(pages)} slides to PDF and PNG under {options.out}")
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"render: {exc}\n")


if __name__ == "__main__":
    main()
