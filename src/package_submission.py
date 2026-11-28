"""Build a safe submission archive from source and evaluation artifacts."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "LiteratureExplorer-evaluation.zip"
FIXED_FILES = (
    "README.md",
    "plan.md",
    ".env.example",
    "requirements.txt",
    "report/Evaluation-report-completed.docx",
)


def submission_files():
    files = {ROOT / relative for relative in FIXED_FILES}
    files.update((ROOT / "src").glob("*.py"))
    for path in (ROOT / "data").rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        with path.open("rb") as source:
            is_pdf = source.read(5) == b"%PDF-"
        if path.suffix.lower() == ".pdf" or is_pdf or relative == "data/request_count.json":
            continue
        files.add(path)

    for path in files:
        if not path.is_file():
            raise FileNotFoundError(f"Required submission file is missing: {path.relative_to(ROOT)}")

    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def main():
    files = submission_files()
    archive_name = ARCHIVE.name
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())

    print(f"Created {ARCHIVE} with {len(files)} files.")
    print("Excluded: .env, assignment-2.md, PDFs, virtual environments, and request_count.json.")


if __name__ == "__main__":
    main()
