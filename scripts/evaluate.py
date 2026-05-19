from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import pandas as pd
import tensorflow as tf
from sklearn.metrics import accuracy_score


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATA_PATH = PROJECT_ROOT / "data" / "training.csv"
MODELS_DIR = PROJECT_ROOT / "models"


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    vectorizer = joblib.load(MODELS_DIR / "vectorizer.pkl")
    label_encoder = joblib.load(MODELS_DIR / "label_encoder.pkl")
    model = tf.keras.models.load_model(MODELS_DIR / "ann_model.keras")

    x = vectorizer.transform(df["text"].astype(str)).toarray().astype("float32")
    probabilities = model.predict(x, verbose=0)
    predicted_indexes = probabilities.argmax(axis=1)
    predicted_labels = label_encoder.inverse_transform(predicted_indexes)
    confidence = probabilities.max(axis=1)

    accuracy = accuracy_score(df["label"], predicted_labels)
    print(f"Accuracy: {accuracy:.4f}")
    if len(df) < 50:
        print("提示：当前样本量很小，这只是训练集内评估，不能代表真实泛化能力。")

    print("\n逐条预测结果：")
    for row, predicted_label, score in zip(df.itertuples(index=False), predicted_labels, confidence):
        mark = "OK" if row.label == predicted_label else "MISS"
        print(
            f"[{mark}] text={row.text} | true={row.label} | pred={predicted_label} | confidence={score:.3f}"
        )

    result_df = pd.DataFrame(
        {
            "label": df["label"],
            "predicted": predicted_labels,
            "correct": df["label"].to_numpy() == predicted_labels,
        }
    )
    summary = (
        result_df.groupby("label")
        .agg(samples=("label", "size"), correct=("correct", "sum"))
        .assign(accuracy=lambda data: data["correct"] / data["samples"])
        .reset_index()
    )

    print("\n按 label 汇总：")
    for row in summary.itertuples(index=False):
        print(f"{row.label}: {row.correct}/{row.samples} accuracy={row.accuracy:.3f}")


if __name__ == "__main__":
    main()
