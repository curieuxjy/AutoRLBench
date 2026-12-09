#!/usr/bin/env python3
"""Check `path:N` / `path:N-M` anchors in curio notes against the checkout.

Usage (from the repo root):  python3 -I curio/notes/tools/verify_anchors.py curio/CODE-NOTES.md ...

* A backticked `path:N[-M]` must name an existing file (relative to the repo root)
  whose line count covers N..M.
* A bare backticked `:N[-M]` continues the last full path seen on the same line.
* CONTENT maps selected anchors to a substring that must appear in that line range,
  so a drifting line number is caught even when the range is still in bounds.

Stdlib only; never imports or executes repository code.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FULL = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z][A-Za-z0-9]*):(\d+)(?:-(\d+))?`")
BARE = re.compile(r"`:(\d+)(?:-(\d+))?`")
TOKEN = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z][A-Za-z0-9]*):(\d+)(?:-(\d+))?`|`:(\d+)(?:-(\d+))?`")

CONTENT = {
    "autorlbench/tasks/loader.py:63": 'oracle.md" if level == "issue" else "oracle"',
    "autorlbench/tasks/validator.py:347-353": "@sha256:",
    "autorlbench/tasks/validator.py:22-29": "infrastructure",
    "autorlbench/tasks/runtime_inputs.py:22-24": "946684800",
    "autorlbench/evaluation/evaluator.py:379-380": 'network="bridge"',
    "autorlbench/evaluation/evaluator.py:471-474": 'network="none"',
    "autorlbench/evaluation/evaluator.py:403-404": "python3 -I -c",
    "autorlbench/evaluation/harbor_evaluator.py:448-457": '"AUTORLBENCH_TASK_ID": "task"',
    "autorlbench/evaluation/harbor_evaluator.py:326-353": "credit despite an unsuccessful exit",
    "autorlbench/evaluation/harbor_evaluator.py:311-318": "did not submit",
    "autorlbench/evaluation/harbor_evaluator.py:509-511": 'environment_mode = "separate"',
    "autorlbench/evaluation/harbor_evaluator.py:671-672": "disable_web_search=true",
    "autorlbench/evaluation/harbor_evaluator.py:1151-1174": "autorlbench-result.json",
    "autorlbench/evaluation/harbor_evaluator.py:544-550": "swe_grader_silent_mislabel",
    "autorlbench/evaluation/harbor_rerun.py:57-63": "--network=none",
    "autorlbench/evaluation/harbor_rerun.py:126-128": "report.md",
    "autorlbench/evaluation/harbor_rerun.py:79-82": "API_KEY",
    "autorlbench/evaluation/harbor_environment.py:246-255": "IsolatedRerunMixin",
    "autorlbench/evaluation/harbor_broker.py:240-295": "network\", \"disconnect\"",
    "autorlbench/runtimes/agent_isolation.py:18": "verl",
    "autorlbench/runtimes/api_relay.py:174": "operator-selected model set",
    "autorlbench/runtimes/llrun.c:1-16": "Landlock",
    "autorlbench/core/harbor_types.py:97-98": "no-network",
    "autorlbench/cli.py:140-145": 'default="solution"',
    "tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:189-196": 'judgment["root_cause_score"] > 0.8',
    "tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:213": 'return 0 if result["passed"] else 1',
    "tasks/configuration/verl_grpo_rollout_top_p_off_policy/workspace/run_gsm8k_grpo.sh:27": "ROLLOUT_TOP_P=0.5",
    "tasks/algorithm/verl_grpo_advantage_broadcast/workspace/verl/trainer/ppo/core_algos.py:329-335": "row.expand",
    "tasks/algorithm/verl_grpo_advantage_broadcast/evaluations/solution/oracle/baseline/verl/trainer/ppo/core_algos.py:329": "unsqueeze(-1)",
    "page/index.html:56": ">49<",
}


def check(path: str, start: int, end: int, errors: list[str], seen: set) -> None:
    key = f"{path}:{start}" + (f"-{end}" if end != start else "")
    seen.add(key)
    target = ROOT / path
    if not target.is_file():
        errors.append(f"missing file: {key}")
        return
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    if not (1 <= start <= end <= len(lines)):
        errors.append(f"out of range ({len(lines)} lines): {key}")
        return
    needle = CONTENT.get(key)
    if needle is not None and needle not in "\n".join(lines[start - 1:end]):
        errors.append(f"content assertion failed: {key} lacks {needle!r}")


def main(argv: list[str]) -> int:
    errors: list[str] = []
    seen: set = set()
    count = 0
    for note in argv:
        for line in (ROOT / note).read_text(encoding="utf-8").splitlines():
            last = None
            for match in TOKEN.finditer(line):
                if match.group(1):
                    last = match.group(1)
                    start = int(match.group(2))
                    end = int(match.group(3) or start)
                    path = last
                else:
                    if last is None:
                        continue
                    start = int(match.group(4))
                    end = int(match.group(5) or start)
                    path = last
                count += 1
                check(path, start, end, errors, seen)
    unused = sorted(set(CONTENT) - seen)
    for key in unused:
        errors.append(f"content key not referenced in notes: {key}")
    for error in errors:
        print("FAIL", error)
    print(f"checked {count} anchors, {len(CONTENT) - len(unused)} content assertions, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
