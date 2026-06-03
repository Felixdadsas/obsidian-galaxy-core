from __future__ import annotations

import argparse
import json
from pathlib import Path

FATAL_MARKERS = {
    "traceback": ("traceback_or_exception", "fatal_marker:traceback"),
    "exception:": ("traceback_or_exception", "fatal_marker:exception"),
    "syntaxerror": ("syntax_error", "fatal_marker:syntaxerror"),
    "modulenotfounderror": ("traceback_or_exception", "fatal_marker:modulenotfounderror"),
    "no such file or directory": ("no_such_file_or_directory", "fatal_marker:no_such_file_or_directory"),
}

NEXT_ACTIONS = {
    "status_not_done": "inspect executor output and fix the task packet or execution path before retrying",
    "missing_result_file": "ensure the executor writes the final message to the expected result markdown path",
    "empty_result": "rerun the executor and make sure it emits a non-empty final markdown result",
    "traceback_or_exception": "inspect the result markdown and fix the failing code or path",
    "syntax_error": "fix the syntax error in the generated output or referenced code",
    "no_such_file_or_directory": "verify referenced paths exist in the current workspace",
    "workspace_mismatch": "keep result files inside the expected workspace family",
    "unknown": "inspect the result markdown, then re-plan before retrying",
}


def first_fatal_marker(content: str) -> tuple[str, str, str] | None:
    lowered = content.lower()
    for marker, (category, reason) in FATAL_MARKERS.items():
        if marker in lowered:
            return category, reason, marker
    return None


def next_action_for(category: str, accepted: str) -> str:
    if accepted == "accepted":
        return "result passed the rule gate and can be reviewed by a supervisor"
    return NEXT_ACTIONS.get(category, NEXT_ACTIONS["unknown"])


def reject(record: dict, category: str, reason: str, note: str) -> None:
    record["validation_result"] = "failed"
    record["accepted_or_rejected"] = "rejected"
    record.setdefault("notes", []).append(note)
    if not record.get("rejection_category"):
        record["rejection_category"] = category
    if not record.get("rejection_reason"):
        record["rejection_reason"] = reason


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gate an agent result JSON before writeback.")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--result-json", required=True)
    parser.add_argument("--workspace-root", required=True)
    parser.add_argument("--writeback-target", default="review-inbox")
    args = parser.parse_args(argv)

    result_json = Path(args.result_json).resolve()
    workspace_root = Path(args.workspace_root).resolve()
    data = json.loads(result_json.read_text(encoding="utf-8"))

    result_file = Path(data["result_file"]).resolve()
    status = data.get("status", "failed")
    try:
        candidate_path = str(result_file.relative_to(workspace_root))
    except ValueError:
        candidate_path = str(result_file)

    record = {
        "source_task_id": args.task_id,
        "target_memory_area": args.writeback_target,
        "content_type": "agent_result_markdown",
        "candidate_path": candidate_path,
        "validation_result": "passed",
        "accepted_or_rejected": "accepted",
        "rejection_category": "",
        "rejection_reason": "",
        "notes": [],
    }

    if not str(result_file).startswith(str(workspace_root)):
        reject(record, "workspace_mismatch", "result_path_outside_workspace", "result file path is outside workspace root")

    if status != "done":
        reject(record, "status_not_done", f"executor_status_{status}", f"executor status is {status}")

    content = ""
    if not result_file.exists():
        reject(record, "missing_result_file", "missing_result_file", "result markdown file does not exist")
    else:
        content = result_file.read_text(encoding="utf-8", errors="replace")
        if not content.strip():
            reject(record, "empty_result", "empty_result_file", "result markdown file is empty")

    if record["accepted_or_rejected"] == "accepted":
        fatal_match = first_fatal_marker(content)
        if fatal_match:
            category, reason, marker = fatal_match
            reject(record, category, reason, f"found fatal marker {marker}")

    if record["accepted_or_rejected"] == "rejected" and not record["rejection_category"]:
        record["rejection_category"] = "unknown"
    if record["accepted_or_rejected"] == "rejected" and not record["rejection_reason"]:
        record["rejection_reason"] = "unknown_rejection"

    record["next_action"] = next_action_for(record["rejection_category"], record["accepted_or_rejected"])
    record["notes"] = "; ".join(record["notes"])

    out_path = result_json.with_name(result_json.stem + ".writeback.json")
    out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(str(out_path))
    return 0 if record["accepted_or_rejected"] == "accepted" else 1


if __name__ == "__main__":
    raise SystemExit(main())
