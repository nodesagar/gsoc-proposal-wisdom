#!/usr/bin/env python3
"""Run the full proposal corpus distillation pipeline."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from _common import CORPUS_DATA_PATH, DEFAULT_CORPUS_ROOT, GENERATED_DIR, MANIFEST_PATH, PATTERNS_PATH, PROMPTS_PATH, SCORES_PATH


def run_step(script_name: str, *args: str) -> None:
    """Run one sibling script with the current Python interpreter."""
    script_path = Path(__file__).resolve().parent / script_name
    command = [sys.executable, str(script_path), *args]
    subprocess.run(command, check=True)


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Run the full GSoC proposal corpus pipeline.")
    parser.add_argument(
        "--corpus-root",
        default=str(DEFAULT_CORPUS_ROOT),
        help="Path to the proposal corpus root.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(GENERATED_DIR),
        help="Directory for generated artifacts.",
    )
    args = parser.parse_args()

    corpus_root = Path(args.corpus_root).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest = output_dir / MANIFEST_PATH.name
    corpus_data = output_dir / CORPUS_DATA_PATH.name
    patterns = output_dir / PATTERNS_PATH.name
    scores = output_dir / SCORES_PATH.name
    prompts = output_dir / PROMPTS_PATH.name

    run_step("01_walk_corpus.py", "--corpus-root", str(corpus_root), "--output", str(manifest))
    run_step("02_extract_structure.py", "--manifest", str(manifest), "--output", str(corpus_data))
    run_step("03_mine_patterns.py", "--corpus-data", str(corpus_data), "--output", str(patterns))
    run_step("04_score_proposals.py", "--patterns", str(patterns), "--corpus-data", str(corpus_data), "--output", str(scores))
    run_step("05_prepare_prompts.py", "--patterns", str(patterns), "--output", str(prompts))

    print(f"Pipeline completed. Generated artifacts in {output_dir}")


if __name__ == "__main__":
    main()
