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


def main() -> None:
    set_seed()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_PATH)
    required_columns = {"text", "label", "explanation", "pattern", "lesson"}
    missing = required_columns.difference(df.columns)
    if missing:
        raise ValueError(f"training.csv 缺少字段：{sorted(missing)}")

    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(1, 3))
    x = vectorizer.fit_transform(df["text"].astype(str)).toarray().astype("float32")

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["label"].astype(str))

    model = build_model(input_dim=x.shape[1], output_dim=len(label_encoder.classes_))
    model.fit(x, y, epochs=260, batch_size=4, verbose=0)

    loss, accuracy = model.evaluate(x, y, verbose=0)
    model.save(MODELS_DIR / "ann_model.keras")
    joblib.dump(vectorizer, MODELS_DIR / "vectorizer.pkl")
    joblib.dump(label_encoder, MODELS_DIR / "label_encoder.pkl")

    print("ANN training complete.")
    print(f"Samples: {len(df)}")
    print(f"Labels: {len(label_encoder.classes_)}")
    print(f"Training accuracy: {accuracy:.4f}")
    print(f"Saved model: {MODELS_DIR / 'ann_model.keras'}")
    print(f"Saved vectorizer: {MODELS_DIR / 'vectorizer.pkl'}")
    print(f"Saved label encoder: {MODELS_DIR / 'label_encoder.pkl'}")


if __name__ == "__main__":
    main()
