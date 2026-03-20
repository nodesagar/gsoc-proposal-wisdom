#!/usr/bin/env python3
"""Index proposal documents from a local corpus."""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DEFAULT_CORPUS_ROOT, dump_json, extract_headings, extract_text, iter_documents, iso_now
from _common import split_slug, detect_program, detect_status, TEXT_EXTENSIONS


def build_manifest(corpus_root: Path) -> dict[str, object]:
    """Build a manifest describing all supported documents in the corpus."""
    documents = []
    for path in iter_documents(corpus_root):
        relative_path = path.relative_to(corpus_root)
        text, warnings = extract_text(path)
        headings = extract_headings(text) if TEXT_EXTENSIONS[path.suffix.lower()] == "markdown" else []
        program, year = detect_program(relative_path.parts)
        documents.append(
            {
                "doc_id": relative_path.as_posix(),
                "relative_path": relative_path.as_posix(),
                "source_path": str(path),
                "kind": TEXT_EXTENSIONS[path.suffix.lower()],
                "status": detect_status(relative_path.parts),
                "program": program,
                "year": year,
                "size_bytes": path.stat().st_size,
                "text_chars": len(text),
                "word_count": len(text.split()),
                "heading_count": len(headings),
                "warnings": warnings,
                **split_slug(path),
            }
        )

    return {
        "generated_at": iso_now(),
        "corpus_root": str(corpus_root),
        "document_count": len(documents),
        "documents": documents,
    }


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Walk a proposal corpus and build a manifest.")
    parser.add_argument(
        "--corpus-root",
        default=str(DEFAULT_CORPUS_ROOT),
        help="Path to the proposal corpus root.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to write manifest.json.",
    )
    args = parser.parse_args()

    corpus_root = Path(args.corpus_root).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()
    manifest = build_manifest(corpus_root)
    dump_json(output_path, manifest)
    print(f"Wrote manifest for {manifest['document_count']} documents to {output_path}")


if __name__ == "__main__":
    main()
