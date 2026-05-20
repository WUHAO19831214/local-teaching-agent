from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from textbook_parser.parse_minna import structure_textbook


def main() -> None:
    parser = argparse.ArgumentParser(description="Structure OCR textbook output for ANN review.")
    parser.add_argument("--source", required=True, help="OCR 输出目录，包含 .md/.json/images。")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lesson", required=True)
    args = parser.parse_args()

    result = structure_textbook(args.source, args.subject, args.course, args.lesson)
    structured = result["structured"]
    print(f"Structured lesson saved to: {result['target']}")
    print(f"Vocabulary rows: {len(structured['vocabulary'])}")
    print(f"Grammar points: {len(structured['grammar_points'])}")
    print(f"Examples: {len(structured['examples'])}")
    print(f"Exercises: {len(structured['exercises'])}")
    print(f"Training candidates: {len(structured['training_candidates'])}")


if __name__ == "__main__":
    main()

