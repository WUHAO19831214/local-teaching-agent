from __future__ import annotations

import argparse
import os
import sys
import uuid
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.local_agent import LocalTeachingAgent
from app.diagnosis_arbitrator import arbitrate_diagnosis
from app.ollama_client import DEFAULT_MODEL, check_ollama_available, is_model_available
from app.review_manager import record_error_if_needed
from app.student_profile import ensure_student_profile, log_interaction


def print_ann_sections(result: dict[str, object]) -> None:
    print("\n【ANN识别结果】", flush=True)
    print(f"句子：{result['sentence']}", flush=True)
    print(f"ANN初判：{result.get('ann_label', result['label'])}", flush=True)
    print(f"置信度：{float(result.get('ann_confidence', result['confidence'])):.3f}", flush=True)
    print("【最终归档】", flush=True)
    print(f"最终标签：{result.get('final_label', result['label'])}", flush=True)
    print(f"归档状态：{result.get('archive_status', 'safe')}", flush=True)
    reason = str(result.get("arbitration_reason") or "")
    if reason:
        print(f"仲裁原因：{reason}", flush=True)
    print(f"基础解释：{result['explanation']}", flush=True)
    print("【错误诊断】", flush=True)
    print(result.get("final_diagnosis") or result.get("diagnosis") or "未发现明显基础错误。", flush=True)
    print("【Gemma教学解释】", flush=True)


def update_result_with_gemma_review(agent: LocalTeachingAgent, result: dict[str, object], gemma_text: str) -> None:
    arbitration = arbitrate_diagnosis(
        sentence=str(result["sentence"]),
        ann_label=str(result.get("ann_label") or result["label"]),
        ann_confidence=float(result.get("ann_confidence") or result["confidence"]),
        rule_diagnosis=str(result.get("rule_diagnosis") or result.get("diagnosis") or ""),
        gemma_text=gemma_text,
    )
    result.update(
        {
            "label": arbitration["final_label"],
            "diagnosis": arbitration["final_diagnosis"],
            "explanation": agent.lookup_explanation(str(arbitration["final_label"])),
            "final_label": arbitration["final_label"],
            "final_diagnosis": arbitration["final_diagnosis"],
            "archive_status": arbitration["archive_status"],
            "arbitration_reason": arbitration["reason"],
            "gemma_suggested_label": arbitration["gemma_suggested_label"],
        }
    )


def print_result(result: dict[str, object], ann_only: bool) -> None:
    print_ann_sections(result)
    if ann_only:
        print("ANN-only 模式未调用 Gemma。", flush=True)
    else:
        print(result["gemma"] or "未检测到 Ollama 或模型调用失败，当前使用 ANN-only 模式。", flush=True)


def explain_sentence(
    agent: LocalTeachingAgent,
    sentence: str,
    use_ollama: bool,
    stream: bool,
    student_id: str,
    subject: str,
    course: str,
    lesson: str,
    session_id: str,
    no_log: bool,
) -> None:
    if not stream:
        result = agent.explain(sentence, use_ollama=use_ollama)
        print_result(result, ann_only=not use_ollama or result.get("gemma") is None)
        log_result_if_needed(
            result=result,
            student_id=student_id,
            subject=subject,
            course=course,
            lesson=lesson,
            session_id=session_id,
            use_ollama=use_ollama and result.get("gemma") is not None,
            no_log=no_log,
            agent_response_summary=str(result.get("gemma") or "")[:300],
        )
        return

    result = agent.explain_stream(sentence, use_ollama=use_ollama)
    print_ann_sections(result)
    gemma_stream = result.get("gemma_stream")
    if not use_ollama or gemma_stream is None:
        print("ANN-only 模式未调用 Gemma。", flush=True)
        log_result_if_needed(
            result=result,
            student_id=student_id,
            subject=subject,
            course=course,
            lesson=lesson,
            session_id=session_id,
            use_ollama=False,
            no_log=no_log,
        )
        return

    chunks: list[str] = []
    for chunk in gemma_stream:
        chunks.append(str(chunk))
        print(chunk, end="", flush=True)
    print(flush=True)
    gemma_text = "".join(chunks)
    before_status = str(result.get("archive_status", "safe"))
    before_label = str(result.get("final_label", result.get("label", "")))
    update_result_with_gemma_review(agent, result, gemma_text)
    if before_status != result.get("archive_status") or before_label != result.get("final_label"):
        print("【Gemma复核后的最终归档】", flush=True)
        print(f"最终标签：{result.get('final_label')}", flush=True)
        print(f"归档状态：{result.get('archive_status')}", flush=True)
        print(f"仲裁原因：{result.get('arbitration_reason')}", flush=True)
    log_result_if_needed(
        result=result,
        student_id=student_id,
        subject=subject,
        course=course,
        lesson=lesson,
        session_id=session_id,
        use_ollama=True,
        no_log=no_log,
        agent_response_summary=gemma_text[:300],
    )


def log_result_if_needed(
    result: dict[str, object],
    student_id: str,
    subject: str,
    course: str,
    lesson: str,
    session_id: str,
    use_ollama: bool,
    no_log: bool,
    agent_response_summary: str = "",
) -> None:
    if no_log:
        return
    log_interaction(
        student_id=student_id,
        session_id=session_id,
        sentence=str(result["sentence"]),
        predicted_label=str(result["label"]),
        confidence=float(result["confidence"]),
        diagnosis=str(result["diagnosis"]),
        use_ollama=use_ollama,
        subject=subject,
        course=course,
        lesson=lesson,
        agent_response_summary=agent_response_summary,
        ann_label=str(result.get("ann_label") or result["label"]),
        ann_confidence=float(result.get("ann_confidence") or result["confidence"]),
        final_label=str(result.get("final_label") or result["label"]),
        final_diagnosis=str(result.get("final_diagnosis") or result["diagnosis"]),
        archive_status=str(result.get("archive_status") or "safe"),
        arbitration_reason=str(result.get("arbitration_reason") or ""),
        rule_diagnosis=str(result.get("rule_diagnosis") or result["diagnosis"]),
        gemma_suggested_label=str(result.get("gemma_suggested_label") or ""),
    )
    record_error_if_needed(
        student_id=student_id,
        session_id=session_id,
        sentence=str(result["sentence"]),
        predicted_label=str(result["label"]),
        diagnosis=str(result["diagnosis"]),
        subject=subject,
        course=course,
        lesson=lesson,
        ann_label=str(result.get("ann_label") or result["label"]),
        final_label=str(result.get("final_label") or result["label"]),
        final_diagnosis=str(result.get("final_diagnosis") or result["diagnosis"]),
        archive_status=str(result.get("archive_status") or "safe"),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Minna no Nihongo teaching agent CLI.")
    parser.add_argument("--ann-only", action="store_true", help="只运行 ANN + 规则诊断。")
    parser.add_argument("--no-stream", action="store_true", help="回退旧的一次性 Gemma 输出模式。")
    parser.add_argument("--sentence", type=str, help="直接分析一句日语，适合脚本化测试。")
    parser.add_argument("--student", default="default_student")
    parser.add_argument("--subject", default="japanese")
    parser.add_argument("--course", default="minna_no_nihongo")
    parser.add_argument("--lesson", default="006")
    parser.add_argument("--no-log", action="store_true", help="不记录本次互动到学情档案。")
    args = parser.parse_args()

    ollama_ready = check_ollama_available() and is_model_available(DEFAULT_MODEL)
    use_ollama = (not args.ann_only) and ollama_ready
    stream = not args.no_stream
    if not args.ann_only and not ollama_ready:
        print("未检测到 Ollama，当前使用 ANN-only 模式。", flush=True)

    agent = LocalTeachingAgent()
    session_id = str(uuid.uuid4())
    if not args.no_log:
        ensure_student_profile(args.student, args.subject, args.course, args.lesson)

    if args.sentence:
        explain_sentence(
            agent,
            args.sentence.strip(),
            use_ollama=use_ollama,
            stream=stream,
            student_id=args.student,
            subject=args.subject,
            course=args.course,
            lesson=args.lesson,
            session_id=session_id,
            no_log=args.no_log,
        )
        return

    if not sys.stdin.isatty():
        lines = [line.strip() for line in sys.stdin if line.strip()]
        if not lines:
            print("未提供输入句子。可手动运行：python scripts/chat_cli.py --ann-only", flush=True)
            return
        for sentence in lines:
            explain_sentence(
                agent,
                sentence,
                use_ollama=use_ollama,
                stream=stream,
                student_id=args.student,
                subject=args.subject,
                course=args.course,
                lesson=args.lesson,
                session_id=session_id,
                no_log=args.no_log,
            )
        return

    print("本地日语导学 Agent。输入 exit 退出。", flush=True)
    while True:
        try:
            sentence = input("\n请输入日语句子> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if sentence.lower() in {"exit", "quit", "q"}:
            break
        if not sentence:
            continue
        explain_sentence(
            agent,
            sentence,
            use_ollama=use_ollama,
            stream=stream,
            student_id=args.student,
            subject=args.subject,
            course=args.course,
            lesson=args.lesson,
            session_id=session_id,
            no_log=args.no_log,
        )


if __name__ == "__main__":
    main()
