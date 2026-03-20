#!/usr/bin/env python3
"""Extract headings and structural features from manifest documents."""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import dump_json, extract_headings, extract_text, iso_now, load_json, proposal_features


def build_corpus_data(manifest_path: Path) -> dict[str, object]:
    """Expand a manifest into proposal-level structure and signal data."""
    manifest = load_json(manifest_path)
    documents = []
    for item in manifest["documents"]:
        source_path = Path(item["source_path"])
        text, warnings = extract_text(source_path)
        headings = extract_headings(text)
        features = proposal_features(text, headings)
        opening_lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ][:6]
        documents.append(
            {
                **item,
                "warnings": list(dict.fromkeys(item.get("warnings", []) + warnings)),
                "headings": headings,
                "opening_preview": " ".join(opening_lines)[:500],
                **features,
            }
        )

    return {
        "generated_at": iso_now(),
        "manifest_path": str(manifest_path),
        "corpus_root": manifest["corpus_root"],
        "document_count": len(documents),
        "documents": documents,
    }


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Extract proposal structure from a manifest.")
    parser.add_argument("--manifest", required=True, help="Path to manifest.json")
    parser.add_argument("--output", required=True, help="Path to write corpus_data.json")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()
    corpus_data = build_corpus_data(manifest_path)
    dump_json(output_path, corpus_data)
    print(f"Wrote corpus data for {corpus_data['document_count']} documents to {output_path}")


if __name__ == "__main__":
    main()
