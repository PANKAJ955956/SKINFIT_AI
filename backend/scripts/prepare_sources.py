"""Prepare local, rights-cleared educational documents for editorial review."""

from pathlib import Path
import re, json, argparse
from hashlib import sha256


def sections(path):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Document exceeds 8 MiB")
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(path)
        if reader.is_encrypted or len(reader.pages) > 120:
            raise ValueError("Unsupported PDF")
        for i, page in enumerate(reader.pages):
            yield f"page {i + 1}", page.extract_text()
    elif path.suffix.lower() == ".md":
        parts = re.split(r"(?m)^#{1,6}\s+(.+)$", path.read_text(encoding="utf8"))
        yield "overview", parts[0]
        yield from zip(parts[1::2], parts[2::2])
    else:
        raise ValueError("Use PDF or Markdown")


def prepare(path, meta):
    required = {
        "title",
        "source",
        "version",
        "publisher",
        "review_date",
        "evidence",
        "keywords",
        "category",
    }
    if not required.issubset(meta):
        raise ValueError("Missing document metadata")
    for section, body in sections(path):
        for paragraph in re.split(r"\n\s*\n", body):
            words = paragraph.split()
            for start in range(0, len(words), 150):
                text = " ".join(words[start : start + 150])
                key = sha256(
                    (meta["source"] + "\n" + section + "\n" + text).encode()
                ).hexdigest()[:24]
                yield dict(
                    meta,
                    id=key,
                    section=section,
                    body=text,
                    publication_date=meta.get("publication_date"),
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("document", "metadata", "draft"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    rows = list(
        prepare(args.document, json.loads(args.metadata.read_text(encoding="utf8")))
    )
    if not rows:
        raise SystemExit("No extractable content")
    with args.draft.open("x", encoding="utf8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)
