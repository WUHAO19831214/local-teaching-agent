from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from textbook_parser.validate_structured_lesson import validate_structured_lesson


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate structured textbook lesson output.")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lesson", required=True)
    args = parser.parse_args()

    report = validate_structured_lesson(args.subject, args.course, args.lesson)
    print(f"Validation report: {report['output_dir']}/validation_report.md")
    print(f"Vocabulary rows: {report['vocabulary_count']}")
    print(f"Grammar points: {report['grammar_points_count']}")
    print(f"Examples: {report['examples_count']}")
    print(f"Training candidates: {report['training_candidates_count']}")
    print(f"Unknown labels: {report['unknown_label_count']}")
    print("Core grammar coverage:")
    for label, covered in report["core_grammar_coverage"].items():
        print(f"  - {label}: {'yes' if covered else 'no'}")


if __name__ == "__main__":
    main()

