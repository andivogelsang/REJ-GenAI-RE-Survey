"""Build the anonymized replication package for double-blind review.

Usage (from the repository root, with the dev extra installed):

    uv pip install --python .venv -e ".[dev]"
    .venv/bin/python tools/build_review_package.py [--out dist/review-package.zip]

The script exports the committed state of the repository (``git archive
HEAD``; uncommitted changes are NOT included), removes everything that
identifies the authors, and writes a zip file for upload (e.g., as a
restricted Zenodo record with a reviewer link). It then scans every file in
the package, including the XML inside .xlsx files and the text and metadata
of PDFs, for author names, institutions, and other identifying strings, and
fails if it finds any.

What it changes, compared to the repository:

- Leaves out CITATION.cff, tools/, notebooks/_archive/, and .gitignore.
- LICENSE: author names replaced by "Anonymous authors".
- DATA_LICENSE: round-1 citation reduced to its DOI.
- README.md: drops the blocks between <!-- NONANON-START --> and
  <!-- NONANON-END -->.
- .xlsx: clears the document properties, deletes cell comments, and replaces
  coder initials in cell notes (e.g., "AH:") with "Coder note:".
- Questionnaire PDFs: redacts the contact persons, their email addresses, the
  faculty name, the LimeSurvey server URL, the name of the interest group,
  the newsletter invitation, the German page footers, and the paragraph of
  the round-2 introduction that refers to the team's round-1 paper; deletes
  all clickable links; clears the PDF metadata.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

EXCLUDE_PREFIXES = ("CITATION.cff", "tools/", "notebooks/_archive/", ".gitignore")

# Strings that must not appear anywhere in the review package (case-insensitive).
FORBIDDEN = [
    r"\bHess\b", r"Vogelsang", r"Franch", r"Herrmann", r"Kopczy[nń]ska", r"Rachmann",
    r"Fricker", r"\bXavi(er)?\b", r"andivogelsang", r"thws", r"uni-due", r"uni-koeln",
    r"cs\.uni", r"upc\.edu", r"fhnw", r"put\.poznan", r"hs-niederrhein", r"Ehrlich",
    r"Würzburg", r"Duisburg", r"Fakultät Informatik", r"/Users/", r"\bAH\s*[:;]",
    r"github\.com/", r"[\w.+-]+@[\w-]+\.[a-z]{2,}", r"Best Paper", r"first wave of this survey",
    r"AI Interest Group", r"AIREB", r"linkedin\.com", r"\bSeite\b",
]
FORBIDDEN_RE = re.compile("|".join(FORBIDDEN), re.IGNORECASE)

# Coder initials used in cell notes of the coding spreadsheets.
CODER_NOTE_RE = re.compile(r"^\s*(AH|AV|XF|AnH|AHe|SK|AR|SF)\s*[:;]\s*")

# PDF redaction: substrings to black out, and lines to blank entirely.
PDF_REDACT_STRINGS = [
    "Anne Hess", "Andreas Vogelsang", "anne.hess@thws.de",
    "andreas.vogelsang@uni-due.de", "vogelsang@cs.uni-koeln.de",
    "the IREB AI Interest Group",
]
PDF_REDACT_LINE_RE = re.compile(
    r"limesurvey\.|Fakultät Informatik"
    # Round-2 introduction: says that round 1 was conducted by the same team.
    r"|first wave of this survey between|findings contributed to a research paper"
    r"|Award at REFSQ|survey builds on these insights"
    # Closing page: invitation to the group's newsletter.
    r"|subscribe to our|linkedin\.com/newsletters"
    # Page footer of the German browser printout ("Seite 1 von 28").
    r"|^Seite \d+ von \d+$",
    re.IGNORECASE)

LICENSE_NAMES_RE = re.compile(r"^(Copyright \(c\) \d{4}) .*$", re.MULTILINE)
NONANON_RE = re.compile(r"\n?<!-- NONANON-START -->.*?<!-- NONANON-END -->\n?", re.DOTALL)

ANON_DATA_LICENSE = """\
The contents of data/, codebook/, and figures/ (survey responses,
questionnaires, free-text extracts, participant ID lists, the qualitative
coding, and the generated figures and test statistics) are licensed under the
Creative Commons Attribution 4.0 International License (CC-BY-4.0):

    https://creativecommons.org/licenses/by/4.0/

This matches the license of the round-1 dataset
(https://doi.org/10.5281/zenodo.18207273), of which data/round1/ and
codebook/round1/ are a copy.

Code under src/ and notebooks/ is licensed separately — see LICENSE.
"""


def export_worktree(dest: Path) -> None:
    files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                           cwd=REPO, capture_output=True, text=True, check=True).stdout.split("\0")
    for rel in filter(None, files):
        src = REPO / rel
        if src.is_file():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            (dest / rel).write_bytes(src.read_bytes())


def export_head(dest: Path) -> None:
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True,
                           text=True, check=True).stdout.strip()
    if dirty:
        print("WARNING: uncommitted changes are not included in the package:\n" + dirty,
              file=sys.stderr)
    archive = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=REPO,
                             capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter="data")


def remove_excluded(root: Path) -> None:
    for path in sorted(root.rglob("*"), reverse=True):
        rel = path.relative_to(root).as_posix()
        if any(rel == p.rstrip("/") or rel.startswith(p) for p in EXCLUDE_PREFIXES):
            path.rmdir() if path.is_dir() else path.unlink()


def anonymize_text_files(root: Path) -> None:
    lic = root / "LICENSE"
    lic.write_text(LICENSE_NAMES_RE.sub(r"\1 Anonymous authors", lic.read_text("utf-8")), "utf-8")
    (root / "DATA_LICENSE").write_text(ANON_DATA_LICENSE, "utf-8")
    readme = root / "README.md"
    readme.write_text(NONANON_RE.sub("\n", readme.read_text("utf-8")), "utf-8")


def anonymize_xlsx(path: Path) -> None:
    import openpyxl
    from openpyxl.cell.cell import MergedCell

    wb = openpyxl.load_workbook(path)
    props = wb.properties
    props.creator = "anonymous"
    props.lastModifiedBy = "anonymous"
    props.title = props.subject = props.description = props.keywords = None
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell, MergedCell):
                    continue
                cell.comment = None
                if isinstance(cell.value, str) and CODER_NOTE_RE.match(cell.value):
                    cell.value = CODER_NOTE_RE.sub("Coder note: ", cell.value)
    wb.save(path)


def anonymize_pdf(path: Path) -> None:
    import pymupdf

    doc = pymupdf.open(path)
    for page in doc:
        for s in PDF_REDACT_STRINGS:
            for rect in page.search_for(s):
                page.add_redact_annot(rect, fill=(0, 0, 0))
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(span["text"] for span in line["spans"])
                if PDF_REDACT_LINE_RE.search(text):
                    page.add_redact_annot(pymupdf.Rect(line["bbox"]), fill=(0, 0, 0))
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
        # Clickable links survive text redaction; they point to the survey
        # server and the group's newsletter. Remove all of them.
        for link in page.get_links():
            page.delete_link(link)
    doc.set_metadata({})
    doc.del_xml_metadata()
    tmp = path.with_suffix(".tmp.pdf")
    doc.save(tmp, garbage=4, deflate=True, clean=True)
    doc.close()
    tmp.replace(path)


def scan(root: Path) -> list[str]:
    """Return 'file: match' lines for every forbidden string in the package."""
    import pymupdf

    hits = []

    def check(rel: str, text: str) -> None:
        for m in FORBIDDEN_RE.finditer(text):
            ctx = text[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
            hits.append(f"{rel}: {m.group(0)!r} ... {ctx}")

    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        if path.suffix == ".xlsx":
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    check(f"{rel}[{name}]", z.read(name).decode("utf-8", "replace"))
        elif path.suffix == ".pdf":
            doc = pymupdf.open(path)
            check(f"{rel}[metadata]", " ".join(str(v) for v in doc.metadata.values()))
            check(f"{rel}[xmp]", doc.get_xml_metadata())
            check(rel, "\n".join(page.get_text() for page in doc))
            check(f"{rel}[links]", " ".join(link.get("uri", "") or "" for page in doc
                                             for link in page.get_links()))
            doc.close()
        elif path.suffix == ".ipynb":
            # Skip base64-encoded images; they produce random false positives.
            nb = json.loads(path.read_text("utf-8"))
            for cell in nb["cells"]:
                for output in cell.get("outputs", []):
                    for key in [k for k in output.get("data", {}) if k.startswith("image/")]:
                        del output["data"][key]
            check(rel, json.dumps(nb, ensure_ascii=False))
        else:
            check(rel, path.read_bytes().decode("utf-8", "replace"))
    return hits


def write_zip(root: Path, out: Path, prefix: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(f"{prefix}/{path.relative_to(root).as_posix()}",
                                   date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, path.read_bytes())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=REPO / "dist" / "review-package.zip")
    parser.add_argument("--prefix", default="genai-re-survey-replication",
                        help="top-level folder name inside the zip")
    parser.add_argument("--worktree", action="store_true",
                        help="package the working tree (tracked and untracked, non-ignored "
                             "files) instead of HEAD; for testing before a commit")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "pkg"
        root.mkdir()
        export_worktree(root) if args.worktree else export_head(root)
        remove_excluded(root)
        anonymize_text_files(root)
        for path in sorted(root.rglob("*.xlsx")):
            anonymize_xlsx(path)
        for path in sorted(root.rglob("questionnaire.pdf")):
            anonymize_pdf(path)

        hits = scan(root)
        if hits:
            print(f"FAILED: {len(hits)} identifying string(s) found:", file=sys.stderr)
            print("\n".join(hits), file=sys.stderr)
            return 1
        write_zip(root, args.out, args.prefix)
        n_files = sum(1 for p in root.rglob("*") if p.is_file())
    print(f"OK: {n_files} files, no identifying strings found -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
