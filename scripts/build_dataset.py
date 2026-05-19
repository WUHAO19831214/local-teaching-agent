from __future__ import annotations

import csv
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_MD_DIR = PROJECT_ROOT / "data" / "raw_md"
TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
GENERATED_PATH = PROJECT_ROOT / "data" / "training.generated.csv"

JAPANESE_LINE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def clean_line(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^[#>*\-\d.\s]+", "", line)
    return line.strip()


def extract_sentences() -> list[str]:
    sentences: list[str] = []
    for path in sorted(RAW_MD_DIR.glob("*.md")):
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = clean_line(raw_line)
            if line and JAPANESE_LINE_RE.search(line):
                sentences.append(line)
    return list(dict.fromkeys(sentences))


def main() -> None:
    output_path = GENERATED_PATH if TRAINING_PATH.exists() else TRAINING_PATH
    sentences = extract_sentences()

    with output_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["text", "label", "explanation", "pattern", "lesson"],
        )
        writer.writeheader()
        for sentence in sentences:
            writer.writerow(
                {
                    "text": sentence,
                    "label": "",
                    "explanation": "",
                    "pattern": "",
                    "lesson": "",
                }
            )

    print(f"Extracted {len(sentences)} Japanese candidate lines.")
    print(f"Saved: {output_path}")
    if output_path == GENERATED_PATH:
        print("data/training.csv 已存在，未覆盖；已另存为 data/training.generated.csv。")


if __name__ == "__main__":
    main()
