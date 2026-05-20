from __future__ import annotations

import os
import random
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATA_PATH = PROJECT_ROOT / "data" / "training.csv"
MODELS_DIR = PROJECT_ROOT / "models"


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def build_model(input_dim: int, output_dim: int) -> tf.keras.Model:
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(input_dim,)),
            tf.keras.layers.Dense(64, activation="relu"),
            tf.keras.layers.Dropout(0.15),
            tf.keras.layers.Dense(32, activation="relu"),
            tf.keras.layers.Dense(output_dim, activation="softmax"),
        ]
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.01),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def train_ann(
    data_path: Path = DATA_PATH,
    models_dir: Path = MODELS_DIR,
    epochs: int = 260,
) -> dict[str, object]:
    set_seed()
    models_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_path)
    required_columns = {"text", "label", "explanation", "pattern", "lesson"}
    missing = required_columns.difference(df.columns)
    if missing:
        raise ValueError(f"training.csv 缺少字段：{sorted(missing)}")

    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(1, 3))
    x = vectorizer.fit_transform(df["text"].astype(str)).toarray().astype("float32")

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["label"].astype(str))

    model = build_model(input_dim=x.shape[1], output_dim=len(label_encoder.classes_))
    model.fit(x, y, epochs=epochs, batch_size=4, verbose=0)

    loss, accuracy = model.evaluate(x, y, verbose=0)
    model_path = models_dir / "ann_model.keras"
    vectorizer_path = models_dir / "vectorizer.pkl"
    label_encoder_path = models_dir / "label_encoder.pkl"
    model.save(model_path)
    joblib.dump(vectorizer, vectorizer_path)
    joblib.dump(label_encoder, label_encoder_path)

    return {
        "samples": int(len(df)),
        "labels": int(len(label_encoder.classes_)),
        "accuracy": float(accuracy),
        "loss": float(loss),
        "model_path": str(model_path),
        "vectorizer_path": str(vectorizer_path),
        "label_encoder_path": str(label_encoder_path),
    }


def main() -> None:
    result = train_ann()

    print("ANN training complete.")
    print(f"Samples: {result['samples']}")
    print(f"Labels: {result['labels']}")
    print(f"Training accuracy: {result['accuracy']:.4f}")
    print(f"Saved model: {result['model_path']}")
    print(f"Saved vectorizer: {result['vectorizer_path']}")
    print(f"Saved label encoder: {result['label_encoder_path']}")


if __name__ == "__main__":
    main()
