from __future__ import annotations

import csv
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.student_profile import ERROR_LOG_FIELDS, default_progress, ensure_student_profile, student_dir


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
ARCHIVE_ROOT = DATA_DIR / "student_archives"
BACKUP_ROOT = DATA_DIR / "backups"
GRAPHS_DIR = DATA_DIR / "graphs"
SESSIONS_DIR = DATA_DIR / "sessions"
SAFE_ARCHIVE_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def now_stamp() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y%m%d_%H%M%S")


def relative_path(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def validate_archive_name(archive_name: str) -> str:
    name = (archive_name or "").strip()
    if not name:
        raise ValueError("请输入档案名称。")
    if not SAFE_ARCHIVE_RE.match(name):
        raise ValueError("档案名称只能包含字母、数字、下划线和短横线。")
    if "/" in name or "\\" in name or ".." in name:
        raise ValueError("档案名称不能包含路径分隔符或 ..。")
    return name


def copy_dir_if_exists(source: Path, target: Path, warnings: list[str] | None = None) -> bool:
    if not source.exists():
        if warnings is not None:
            warnings.append(f"目录不存在，已跳过：{relative_path(source)}")
        return False
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target)
    return True


def list_student_archives() -> dict[str, Any]:
    ARCHIVE_ROOT.mkdir(parents=True, exist_ok=True)
    archives: list[dict[str, Any]] = []
    for path in sorted(ARCHIVE_ROOT.iterdir(), key=lambda item: item.name):
        if not path.is_dir():
            continue
        meta_path = path / "archive_meta.json"
        meta: dict[str, Any] = {}
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8") or "{}")
            except json.JSONDecodeError:
                meta = {}
        archives.append(
            {
                "archive_name": meta.get("archive_name") or path.name,
                "saved_at": meta.get("saved_at") or "",
                "student_id": meta.get("student_id") or "",
                "path": relative_path(path),
            }
        )
    archives.sort(key=lambda item: item.get("saved_at") or "", reverse=True)
    return {"archive_root": relative_path(ARCHIVE_ROOT), "archives": archives}


def backup_current_student_state(student_id: str = "default_student", reason: str = "student_state") -> Path:
    backup_path = BACKUP_ROOT / f"{reason}_{now_stamp()}"
    warnings: list[str] = []
    copy_dir_if_exists(student_dir(student_id), backup_path / "students" / student_id, warnings)
    copy_dir_if_exists(GRAPHS_DIR, backup_path / "graphs", warnings)
    copy_dir_if_exists(SESSIONS_DIR, backup_path / "sessions", warnings)
    backup_path.mkdir(parents=True, exist_ok=True)
    (backup_path / "backup_meta.json").write_text(
        json.dumps(
            {
                "student_id": student_id,
                "reason": reason,
                "saved_at": now_iso(),
                "warnings": warnings,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return backup_path


def save_student_archive(student_id: str, archive_name: str, note: str = "") -> dict[str, Any]:
    name = validate_archive_name(archive_name)
    ensure_student_profile(student_id)
    archive_path = ARCHIVE_ROOT / name
    if archive_path.exists():
        raise ValueError("该档案已存在，请换一个档案名称。")
    warnings: list[str] = []
    copy_dir_if_exists(student_dir(student_id), archive_path / "students" / student_id, warnings)
    copy_dir_if_exists(GRAPHS_DIR, archive_path / "graphs", warnings)
    copy_dir_if_exists(SESSIONS_DIR, archive_path / "sessions", warnings)
    archive_path.mkdir(parents=True, exist_ok=True)
    meta = {
        "archive_name": name,
        "student_id": student_id,
        "saved_at": now_iso(),
        "source_student_dir": relative_path(student_dir(student_id)),
        "contains": [
            item
            for item, path in (
                ("students", archive_path / "students"),
                ("graphs", archive_path / "graphs"),
                ("sessions", archive_path / "sessions"),
            )
            if path.exists()
        ],
        "note": note,
        "warnings": warnings,
    }
    (archive_path / "archive_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "archive_path": relative_path(archive_path), "message": "已保存当前学生数据", "warnings": warnings}


def load_student_archive(student_id: str, archive_name: str) -> dict[str, Any]:
    name = validate_archive_name(archive_name)
    archive_path = ARCHIVE_ROOT / name
    if not archive_path.exists():
        raise ValueError("指定档案不存在。")
    backup_path = backup_current_student_state(student_id, "before_load_student_archive")
    warnings: list[str] = []
    copy_dir_if_exists(archive_path / "students" / student_id, student_dir(student_id), warnings)
    copy_dir_if_exists(archive_path / "graphs", GRAPHS_DIR, warnings)
    copy_dir_if_exists(archive_path / "sessions", SESSIONS_DIR, warnings)
    ensure_student_profile(student_id)
    return {
        "ok": True,
        "loaded_archive": name,
        "backup_path": relative_path(backup_path),
        "warnings": warnings,
    }


def reset_student_state(student_id: str) -> dict[str, Any]:
    ensure_student_profile(student_id)
    backup_path = backup_current_student_state(student_id, "student_reset")
    path = student_dir(student_id)
    (path / "interaction_log.jsonl").write_text("", encoding="utf-8")
    with (path / "error_log.csv").open("w", encoding="utf-8", newline="") as file:
        csv.DictWriter(file, fieldnames=ERROR_LOG_FIELDS).writeheader()
    (path / "mastery.json").write_text("{}\n", encoding="utf-8")
    (path / "progress.json").write_text(json.dumps(default_progress(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (path / "review_queue.json").write_text("[]\n", encoding="utf-8")
    report_path = path / "report.md"
    if report_path.exists():
        report_path.unlink()
    for graph_file in ("learning_graph.json", "nodes.csv", "edges.csv", "recommendations.json"):
        target = GRAPHS_DIR / graph_file
        if target.exists():
            target.unlink()
    if SESSIONS_DIR.exists():
        for session_file in SESSIONS_DIR.glob("*.jsonl"):
            session_file.unlink()
    ensure_student_profile(student_id)
    return {"ok": True, "backup_path": relative_path(backup_path), "message": "已初始化当前学生学情"}
