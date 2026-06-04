from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
import tensorflow as tf

from app.diagnosis_arbitrator import arbitrate_diagnosis
from app.ollama_client import DEFAULT_MODEL, ask_gemma, ask_gemma_stream


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
DATA_PATH = PROJECT_ROOT / "data" / "training.csv"


@dataclass
class Prediction:
    label: str
    confidence: float


class LocalTeachingAgent:
    def __init__(
        self,
        model_path: Path | None = None,
        vectorizer_path: Path | None = None,
        label_encoder_path: Path | None = None,
        data_path: Path | None = None,
        ollama_model: str = DEFAULT_MODEL,
    ) -> None:
        self.model_path = model_path or MODELS_DIR / "ann_model.keras"
        self.vectorizer_path = vectorizer_path or MODELS_DIR / "vectorizer.pkl"
        self.label_encoder_path = label_encoder_path or MODELS_DIR / "label_encoder.pkl"
        self.data_path = data_path or DATA_PATH
        self.ollama_model = ollama_model

        self.model = self._load_model()
        self.vectorizer = joblib.load(self.vectorizer_path)
        self.label_encoder = joblib.load(self.label_encoder_path)
        self.examples = pd.read_csv(self.data_path)
        self.label_explanations = (
            self.examples.drop_duplicates("label").set_index("label")["explanation"].to_dict()
        )

    def _load_model(self) -> tf.keras.Model:
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"ANN 模型不存在：{self.model_path}。请先运行 python scripts/train_ann.py"
            )
        return tf.keras.models.load_model(self.model_path)

    def predict(self, sentence: str) -> Prediction:
        features = self.vectorizer.transform([sentence]).toarray()
        probabilities = self.model.predict(features, verbose=0)[0]
        class_index = int(probabilities.argmax())
        label = str(self.label_encoder.inverse_transform([class_index])[0])
        confidence = float(probabilities[class_index])
        return Prediction(label=label, confidence=confidence)

    def lookup_explanation(self, label: str) -> str:
        if label == "存在句":
            return "表示某人或某物在某地。"
        return self.label_explanations.get(label, "暂无基础解释。")

    def rule_based_diagnosis(self, sentence: str, predicted_label: str) -> str:
        messages: list[str] = []

        if (
            ("行きます" in sentence or "行きました" in sentence)
            and "へ" not in sentence
            and "に" not in sentence
            and "を行きます" not in sentence
            and "を行きました" not in sentence
        ):
            messages.append(
                "这里可能缺少表示移动目的地的助词。表示去某地时，一般用「へ」或「に」，如「学校へ行きます」。"
            )

        if predicted_label == "地点へ行きます" and (
            "を行きます" in sentence or "を行きました" in sentence
        ):
            messages.append(
                "这里可能把助词「を」用错了。表示去某地时，一般用「へ」或「に」，如「京都へ行きます」。"
            )

        if "名词を动词" in predicted_label and "を" not in sentence:
            messages.append("这个句型通常需要用「を」标记动作对象。")

        if predicted_label == "过去式疑问句" and "何しましたか" in sentence:
            messages.append("更自然的表达是「何をしましたか」，这里「何」后面通常加「を」。")

        return "\n".join(messages) if messages else "未发现明显基础错误。"

    def explain(
        self,
        sentence: str,
        use_ollama: bool = True,
        teaching_model: str | None = None,
    ) -> dict[str, Any]:
        prediction = self.predict(sentence)
        explanation = self.lookup_explanation(prediction.label)
        rule_diagnosis = self.rule_based_diagnosis(sentence, prediction.label)
        model = teaching_model or self.ollama_model

        gemma = None
        if use_ollama:
            gemma = ask_gemma(
                sentence=sentence,
                label=prediction.label,
                explanation=explanation,
                diagnosis=rule_diagnosis,
                confidence=prediction.confidence,
                model=model,
            )
        arbitration = arbitrate_diagnosis(
            sentence=sentence,
            ann_label=prediction.label,
            ann_confidence=prediction.confidence,
            rule_diagnosis=rule_diagnosis,
            gemma_text=gemma,
        )
        final_explanation = self.lookup_explanation(str(arbitration["final_label"]))

        return {
            "sentence": sentence,
            "label": arbitration["final_label"],
            "confidence": prediction.confidence,
            "explanation": final_explanation,
            "diagnosis": arbitration["final_diagnosis"],
            "ann_label": prediction.label,
            "ann_confidence": prediction.confidence,
            "rule_diagnosis": rule_diagnosis,
            "final_label": arbitration["final_label"],
            "final_diagnosis": arbitration["final_diagnosis"],
            "archive_status": arbitration["archive_status"],
            "arbitration_reason": arbitration["reason"],
            "gemma_suggested_label": arbitration["gemma_suggested_label"],
            "gemma": gemma,
            "teaching_model_used": model if use_ollama else "",
        }

    def explain_stream(self, sentence: str, use_ollama: bool = True) -> dict[str, Any]:
        prediction = self.predict(sentence)
        explanation = self.lookup_explanation(prediction.label)
        rule_diagnosis = self.rule_based_diagnosis(sentence, prediction.label)
        arbitration = arbitrate_diagnosis(
            sentence=sentence,
            ann_label=prediction.label,
            ann_confidence=prediction.confidence,
            rule_diagnosis=rule_diagnosis,
        )
        final_explanation = self.lookup_explanation(str(arbitration["final_label"]))

        gemma_stream = None
        if use_ollama:
            gemma_stream = ask_gemma_stream(
                sentence=sentence,
                label=prediction.label,
                explanation=explanation,
                diagnosis=rule_diagnosis,
                model=self.ollama_model,
            )

        return {
            "sentence": sentence,
            "label": arbitration["final_label"],
            "confidence": prediction.confidence,
            "explanation": final_explanation,
            "diagnosis": arbitration["final_diagnosis"],
            "ann_label": prediction.label,
            "ann_confidence": prediction.confidence,
            "rule_diagnosis": rule_diagnosis,
            "final_label": arbitration["final_label"],
            "final_diagnosis": arbitration["final_diagnosis"],
            "archive_status": arbitration["archive_status"],
            "arbitration_reason": arbitration["reason"],
            "gemma_suggested_label": arbitration["gemma_suggested_label"],
            "gemma_stream": gemma_stream,
        }
