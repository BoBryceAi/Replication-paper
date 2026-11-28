"""Build or verify the public PDF archive using only checked-in metadata."""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "assets" / "data" / "library.json"
README = ROOT / "README.md"
PAPERS = ROOT / "papers"
SUMMARY_CSV = "calculated_batch_summary.csv"
START = "<!-- archive:start -->"
END = "<!-- archive:end -->"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def date_label(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError(f"Expected YYYY-MM-DD, received {value!r}")
    return f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"


def check_slug(value):
    if not SLUG.fullmatch(value):
        raise ValueError(f"Invalid paper slug: {value!r}")


def optional_number(row, column, convert):
    text = (row.get(column) or "").strip()
    return convert(text) if text else None


def pdf_digest(path):
    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise ValueError(f"Invalid PDF header: {path}")
        stream.seek(0)
        size = os.fstat(stream.fileno()).st_size
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        return digest, size


def load_batch(batch_root):
    if not batch_root.is_dir():
        raise ValueError(f"Batch directory does not exist: {batch_root}")
    summary = batch_root / SUMMARY_CSV
    metadata = {}
    if summary.is_file():
        with summary.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"slug", "paper"}.issubset(reader.fieldnames or []):
                raise ValueError(f"{summary} must have slug and paper columns")
            for row in reader:
                slug = (row["slug"] or "").strip()
                check_slug(slug)
                if slug in metadata:
                    raise ValueError(f"Duplicate slug {slug!r} in {summary}")
                title = (row["paper"] or "").strip()
                if not title:
                    raise ValueError(f"Missing title for {slug!r} in {summary}")
                try:
                    metadata[slug] = {
                        "title": title,
                        "rows": optional_number(row, "rows", int),
                        "entities": optional_number(row, "unique_entities", int),
                        "headlineTerm": (row.get("headline_term") or "").strip(),
                        "headlineEstimate": optional_number(row, "headline_estimate", float),
                        "headlineP": optional_number(row, "headline_p", float),
                    }
                except ValueError as exc:
                    raise ValueError(f"Invalid metadata for {slug!r} in {summary}") from exc
    else:
        for folder in sorted(batch_root.iterdir()):
            if (folder / "paper" / "main.pdf").is_file():
                check_slug(folder.name)
                metadata[folder.name] = {}
    if not metadata:
        raise ValueError(f"No papers selected for publication in {batch_root}")

    sources = {slug: batch_root / slug / "paper" / "main.pdf" for slug in metadata}
    missing = [str(source) for source in sources.values() if not source.is_file()]
    if missing:
        raise ValueError("Selected PDFs are missing:\n  " + "\n  ".join(missing))
    return metadata, sources


def build_paper(batch_date, slug, source, metadata):
    pdf_path = PAPERS / batch_date / f"{slug}.pdf"
    digest, size = pdf_digest(source)

    for field in ("rows", "entities"):
        value = metadata.get(field)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{batch_date}/{slug}: {field} must be a nonnegative integer")
    for field in ("headlineEstimate", "headlineP"):
        value = metadata.get(field)
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError(f"{batch_date}/{slug}: {field} must be a finite number")
    p = metadata.get("headlineP")
    if p is not None and not 0 <= p <= 1:
        raise ValueError(f"{batch_date}/{slug}: p-value lies outside [0, 1]")

    return {
        "slug": slug,
        "title": metadata.get("title") or slug.replace("-", " "),
        "date": batch_date,
        "pdfName": pdf_path.name,
        "pdfUrl": pdf_path.relative_to(ROOT).as_posix(),
        "rows": metadata.get("rows"),
        "entities": metadata.get("entities"),
        "headlineTerm": metadata.get("headlineTerm") or "PDF available",
        "headlineEstimate": metadata.get("headlineEstimate"),
        "headlineP": p,
        "pdfSizeBytes": size,
        "pdfSizeLabel": f"{size / 1048576:,.1f} MB" if size >= 1048576 else f"{size / 1024:,.0f} KB",
        "pdfSha256": digest,
    }


def build_library(previous, batch_date=None, optional_root=None):
    # Read saved article metadata by date/slug so rerunning outside the research workspace
    # preserves all titles, estimates, and row counts.
    catalog = {}
    sources = {}
    for batch in previous["batches"]:
        day = batch["date"]
        date_label(day)
        if day in catalog:
            raise ValueError(f"Duplicate archive batch: {day}")
        papers = catalog[day] = {}
        for paper in batch["papers"]:
            slug = paper["slug"]
            check_slug(slug)
            if slug in papers:
                raise ValueError(f"Duplicate archive slug: {day}/{slug}")
            papers[slug] = paper

    for path in sorted(PAPERS.glob("*/*")):
        if path.suffix.lower() != ".pdf":
            continue
        if path.suffix != ".pdf":
            raise ValueError(f"PDF extension must be lowercase: {path}")
        day, slug = path.parent.name, path.stem
        date_label(day)
        check_slug(slug)
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Expected a regular PDF file: {path}")
        sources[day, slug] = path
        catalog.setdefault(day, {}).setdefault(slug, {})

    imports = {}
    if optional_root is not None:
        incoming, imported_sources = load_batch(optional_root)
        papers = catalog.setdefault(batch_date, {})
        for slug, source in imported_sources.items():
            papers.setdefault(slug, {}).update(incoming[slug])
            sources[batch_date, slug] = source
            imports[PAPERS / batch_date / f"{slug}.pdf"] = None

    batches = []
    for day, entries in sorted(catalog.items(), reverse=True):
        built = []
        for slug, metadata in entries.items():
            source = sources.get((day, slug))
            if source is None:
                raise ValueError(f"Archive record has no matching PDF: papers/{day}/{slug}.pdf")
            paper = build_paper(day, slug, source, metadata)
            built.append(paper)
            target = ROOT / paper["pdfUrl"]
            if target in imports:
                imports[target] = (source, paper["pdfSha256"])
        if not built:
            continue
        pdf_bytes = sum(item["pdfSizeBytes"] for item in built)
        batches.append({
            "date": day,
            "dateLabel": date_label(day),
            "paperCount": len(built),
            "totalRows": sum(item["rows"] or 0 for item in built),
            "totalEntitiesReported": sum(item["entities"] or 0 for item in built),
            "totalPdfBytes": pdf_bytes,
            "totalPdfBytesMb": round(pdf_bytes / 1048576, 2),
            "significantCount": sum(item["headlineP"] is not None and item["headlineP"] < 0.05 for item in built),
            "papers": built,
        })

    old_summary = previous["summary"]
    if batches == previous["batches"]:
        timestamp = old_summary["generatedAtUtc"]
        timestamp_label = old_summary["generatedAtLabel"]
    else:
        refreshed = datetime.now(UTC)
        timestamp = refreshed.strftime("%Y-%m-%dT%H:%M:%SZ")
        timestamp_label = f"{date_label(refreshed.date().isoformat())} at {refreshed:%H:%M} UTC"
    summary = {
        "totalPapers": sum(batch["paperCount"] for batch in batches),
        "totalBatches": len(batches),
        "totalRows": sum(batch["totalRows"] for batch in batches),
        "significantHeadlines": sum(batch["significantCount"] for batch in batches),
        "totalPdfBytes": sum(batch["totalPdfBytes"] for batch in batches),
        "generatedAtUtc": timestamp,
        "generatedAtLabel": timestamp_label,
        "latestBatchDate": batches[0]["date"] if batches else None,
        "latestBatchLabel": batches[0]["dateLabel"] if batches else "No batch yet",
    }
    return {"site": previous["site"], "summary": summary, "batches": batches}, imports


def build_readme(original, library):
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("README must contain exactly one pair of archive markers")
    head, _, rest = original.partition(START)
    if END not in rest:
        raise ValueError("README archive markers are out of order")
    _, _, tail = rest.partition(END)

    summary = library["summary"]
    lines = [
        START, "## Current Archive", "",
        f"- published reports: {summary['totalPapers']}",
        f"- published batches: {summary['totalBatches']}",
        f"- analyzed rows across published reports: {summary['totalRows']:,}",
        f"- headline estimates with p < .05: {summary['significantHeadlines']}",
        f"- latest batch: {summary['latestBatchLabel']}",
        "", "## Latest Batch", "",
    ]

    quote = chr(96)
    if library["batches"]:
        for paper in library["batches"][0]["papers"]:
            title = paper["title"].replace("[", r"\[").replace("]", r"\]")
            rows = f"{paper['rows']:,}" if paper["rows"] is not None else "NA"
            entities = f"{paper['entities']:,}" if paper["entities"] is not None else "NA"
            headline = "PDF available"
            if paper["headlineEstimate"] is not None:
                estimate = round(paper["headlineEstimate"], 4)
                headline = f"{quote}{paper['headlineTerm']} = {estimate}{quote}"
                p = paper["headlineP"]
                if p is not None:
                    p_label = "< .001" if p < 0.001 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"
                    headline += f", {quote}p = {p_label}{quote}"
            lines.append(f"- [{title}]({paper['pdfUrl']}) - rows: {rows}, entities: {entities}, {headline}")
    else:
        lines.append("- No published batch has been detected yet.")
    return head + "\n".join([*lines, END]) + tail


def update_files(imports, text_outputs):
    # Stage and verify the whole import before publishing any files.
    with TemporaryDirectory(prefix=".archive-stage-", dir=ROOT) as stage_name:
        stage = Path(stage_name)
        replacements = []
        for target, (source, expected_digest) in imports.items():
            if target.is_file():
                with target.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == expected_digest:
                        continue
            prepared = stage / f"new-{len(replacements)}"
            shutil.copyfile(source, prepared)
            if pdf_digest(prepared)[0] != expected_digest:
                raise ValueError(f"PDF changed while staging: {source}")
            replacements.append((prepared, target))
        for target, content in text_outputs.items():
            prepared = stage / f"new-{len(replacements)}"
            prepared.write_text(content, encoding="utf-8", newline="\n")
            replacements.append((prepared, target))
        backups = {}
        for i, (_, target) in enumerate(replacements):
            if target.exists():
                backup = stage / f"old-{i}"
                shutil.copyfile(target, backup)
                backups[target] = backup

        completed = []
        created_dirs = set()
        try:
            for prepared, target in replacements:
                if not target.parent.exists():
                    target.parent.mkdir()
                    created_dirs.add(target.parent)
                prepared.replace(target)
                completed.append((target, backups.get(target)))
        except BaseException:
            for target, backup in reversed(completed):
                if backup is None:
                    target.unlink()
                else:
                    backup.replace(target)
            for folder in created_dirs:
                folder.rmdir()
            raise


def run(check, batch_date, batch_root):
    current_library = LIBRARY.read_text(encoding="utf-8")
    current_readme = README.read_text(encoding="utf-8")
    library, imports = build_library(json.loads(current_library), batch_date, batch_root)
    new_library = json.dumps(library, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    new_readme = build_readme(current_readme, library)
    outputs = {
        path: proposed
        for path, current, proposed in (
            (LIBRARY, current_library, new_library),
            (README, current_readme, new_readme),
        )
        if current != proposed
    }

    if check and outputs:
        paths = ", ".join(path.relative_to(ROOT).as_posix() for path in outputs)
        raise ValueError(f"Archive differs from checked-in output: {paths}. Run python tools/archive.py")
    if not check and (outputs or imports):
        update_files(imports, outputs)
    summary = library["summary"]
    print(f"Verified {summary['totalPapers']} reports across {summary['totalBatches']} batches.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the checked-in outputs without writing")
    parser.add_argument("--date", help="release date in YYYY-MM-DD form")
    parser.add_argument("--batch-root", type=Path, help="directory containing the selected papers and optional summary CSV")
    args = parser.parse_args()
    if (args.date is None) != (args.batch_root is None) or (args.check and args.date is not None):
        parser.error("supply --date and --batch-root together, or run --check by itself")
    try:
        if args.date is not None:
            date_label(args.date)
        if args.check:
            run(True, None, None)
        else:
            lock = ROOT / ".archive-write.lock"
            try:
                lock.touch(exist_ok=False)
            except FileExistsError:
                raise ValueError(f"Another archive refresh holds {lock.name}") from None
            try:
                run(False, args.date, args.batch_root)
            finally:
                lock.unlink()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Archive error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
