"""Export a PPTX with LibreOffice and rasterize every PDF page with Poppler."""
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
    options = parser.parse_args()
    if options.slides < 1 or options.deck.suffix.lower() != ".pptx":
        parser.error("supply a PPTX and positive slide count")
    office = shutil.which("soffice") or shutil.which("libreoffice")
    raster = shutil.which("pdftoppm")
    if not office or not raster:
        parser.exit(2, "render: LibreOffice and pdftoppm are required\n")
    try:
        options.out.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=options.out) as directory:
            base = Path(directory).resolve()
            pdf = base / f"{options.deck.stem}.pdf"
            _, office_stderr = run([
                office, f"-env:UserInstallation={(base / 'profile').as_uri()}", "--headless",
                "--convert-to", "pdf", "--outdir", str(base), str(options.deck.resolve()),
            ])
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
            version, _ = run([office, "--version"], timeout=20)
            raster_out, raster_err = run([raster, "-v"], timeout=10)
            report = {
                "input": artifact(options.deck), "pdf": artifact(pdf),
                "previews": [artifact(page) for page in pages], "page_count": len(pages),
                "renderer": version, "pdf_rasterizer": (raster_out or raster_err).splitlines()[0],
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
