#!/usr/bin/env python3
"""Generate curio/code-guide.spec.json (the AutoRLBench claim-vs-code deck spec).

This generator is the source of truth for the deck text. Code blocks carry only
file + lines; their text is injected from disk by html-deck's verify_refs.py --fill.

  python3 curio/code-guide.gen.py            # writes curio/code-guide.spec.json
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = "tasks/configuration/verl_grpo_rollout_top_p_off_policy"
ADV = "tasks/algorithm/verl_grpo_advantage_broadcast"
HE = "autorlbench/evaluation/harbor_evaluator.py"


def c(file, lines, note="", rev=None):
    block = {"file": file, "lines": lines, "note": note, "text": ""}
    if rev:
        block["rev"] = rev
    return block


meta = {
    "title": "AutoRLBench",
    "subtitle": "주장 vs 코드 매핑 가이드 (구조·흐름 중심)",
    "slug": "autorlbench",
    "paper_url": "",
    "project_url": "https://thinking-space.github.io/AutoRLBench/",
    "code_repo": "https://github.com/curieuxjy/AutoRLBench",
    "commit": "",
    "authors": "AutoRLBench Team (Thinking-Space)",
    "venue": "벤치마크 · 논문 미공개(사이트 일정상 2027년 초)",
}

S = []

# 1 ---------------------------------------------------------------- title
S.append({
    "layout": "title",
    "title": "AutoRLBench — 주장 vs 코드 매핑 가이드",
    "subtitle": "망가진 RL 학습 run을 에이전트가 진단·수리하는 벤치마크는 무엇을 어떻게 채점하고, 정답 누출을 어떻게 막는가",
    "bullets": [
        "주장의 출처: 프로젝트 사이트(index · blog · contribute)와 레포 README · CONTRIBUTING · ENVIRONMENTS. 논문이 아직 없으므로 이 문서들의 서술을 '주장'으로 삼는다.",
        "구조·흐름 중심 덱이다. 학습·rerun·harbor 평가를 실행하지 않았고, 모든 매핑은 코드를 읽어 확인한 🟡 정적 등급이다. 리더보드 수치는 레포·사이트가 주장한 값으로만 인용한다.",
    ],
})

# 2 ---------------------------------------------------------------- summary
S.append({
    "layout": "text",
    "title": "한 장 요약",
    "lead": "task 하나는 실제로 망가진 RL 학습 run 하나다. 에이전트는 그 run을 진단하거나(issue) 고친다(solution).",
    "bullets": [
        "**issue**: 에이전트가 쓴 `agent_answer.md`를 LLM judge가 숨겨진 `oracle.md`와 비교한다. 학습은 다시 돌지 않는다.",
        "**solution**: 에이전트는 코드만 고치고 `report.md`를 낸다. 학습은 하네스가 네트워크 없는 별도 컨테이너에서 다시 돌리고(rerun), 그 새 로그만 임계값과 비교한다.",
        "코드의 무게중심: 하네스(`autorlbench/`, 약 9,800행)에서 채점 로직은 얇다. 대부분은 **정답이 에이전트에게 새지 않게 막는 장치**이고, 그 대부분이 2026-12-01 커밋 하나(`e0acbf3d` \"fix leakage\")로 들어왔다. 공개 리더보드보다 새 코드다.",
        "코드로 확인한 주요 어긋남: ① 부분 점수를 가진 불합격 채점에 infrastructure error 표지가 붙는다 ② README의 빠른 시작 명령이 issue-only task를 만나면 배치 전체가 멈춘다 ③ 사이트·README·task 카드의 숫자와 규칙 여럿이 코드와 다르다.",
    ],
    "notes": "논문이 없는 벤치마크라 '주장'은 사이트와 README의 서술이다. 덱의 축은 CLI → task 로딩·검증 → harbor 평가 파이프라인 → 채점 → 격리 → 결과 매핑 순서다.",
})

# 3 ---------------------------------------------------------------- map
S.append({
    "layout": "map",
    "title": "주장 vs 코드 한눈에",
    "table": {
        "headers": ["주장", "출처", "코드", "검증"],
        "rows": [
            ["task 하나 = 망가진 RL run 하나, 레벨은 issue · solution", "README:37 · 사이트 index", "`tasks/loader.py:54-69`", "🟡"],
            ["실행 흐름은 prepare → agent → [rerun] → verifier", "README:133-141", "`harbor_evaluator.py:1614-1634`", "🟡"],
            ["prepare가 네트워크를 가진 유일한 단계", "README:140", "`evaluator.py:379-380` · `cli.py:175-180`", "⚠️ verifier 기본 public"],
            ["issue: LLM judge, 가중치 0.2/0.6/0.2, 합격 ≥ 0.8", "contribute · task README", "`judge.py:189-196`", "⚠️ 세 조건 AND"],
            ["solution: 에이전트는 학습 금지, 하네스가 rerun한 새 run만 채점", "README:145", "`harbor_rerun.py:57-218` · `run_spec.py:64-67`", "🟡"],
            ["report.md 없으면 rerun도 채점도 없다", "README:145", "`harbor_evaluator.py:311-318`", "🟡"],
            ["oracle·verifier는 verifier 단계에만", "README:143", "`harbor_environment.py:137-145`, `:189-203`", "🟡 업로드 방식"],
            ["외부 참조·채점 기준 약화를 막는다", "blog Case Study", "`harbor_broker.py:252-256` · `agent_isolation.py:86-93`", "🟡 · ⚠️ 감시는 사후"],
            ["모든 task는 8개 공유 이미지 중 하나", "ENVIRONMENTS.md:3-7", "`validator.py:347-353` · `types.py:140-142`", "⚠️ 5개 목록 밖"],
            ["49 tasks · 21 solution", "사이트 index", "`tasks/*/*/task.toml` 51개", "⚠️ 숫자 낡음"],
            ["대표 task: top_p 설정 결함 · GRPO advantage broadcast", "README Tasks", "`run_gsm8k_grpo.sh:27` · `core_algos.py:329-335`", "🟡"],
        ],
    },
    "notes": "🟡 = 코드를 읽어 확인(실행 안 함). ⚠️ = 문서 서술과 코드가 다르다. 경로는 autorlbench/ 접두사를 줄였다.",
})

# 4 ---------------------------------------------------------------- repo map
S.append({
    "layout": "text",
    "title": "레포 구조 지도",
    "lead": "채점 규칙은 하네스가 아니라 task 안에 있다. 하네스는 '어느 단계가 무엇을 볼 수 있나'를 관리한다.",
    "table": {
        "headers": ["경로", "역할"],
        "rows": [
            ["`autorlbench/cli.py`", "진입점 4개: `validate` · `rerun` · `harbor-evaluate` · `harbor-shell`"],
            ["`autorlbench/tasks/`", "task 로딩(`loader`) · 검증(`validator`) · prepare 산출물 정화(`runtime_inputs`)"],
            ["`autorlbench/evaluation/harbor_*.py`", "평가 파이프라인(prepare → materialize → `harbor run` → 결과 매핑)과 Harbor 환경 믹스인(broker · rerun · receipt)"],
            ["`autorlbench/runtimes/`", "컨테이너 안에서 도는 가드: `agent_isolation` · `api_relay` · `graded_code`. `agent_namespace` · `llrun.c` · `sandbox_probe`는 현재 호출자가 없다"],
            ["`tasks/<type>/<id>/`", "51개 task 패키지(6개 카테고리). 채점 스크립트는 task마다 `evaluations/*/verifier/`에 들어 있다"],
            ["`skills/`", "에이전트가 따르는 작업 지침: build-task · package-task · validate-task · harbor-evaluate"],
            ["`page/`", "사이트 소스와 리더보드 원천(`trace-data.js`). 원천을 만드는 `scripts/import_*.py`는 레포에 없다"],
        ],
    },
    "notes": "agent_namespace/llrun.c/sandbox_probe를 구동하던 skills/cybertron-evaluate/는 12-01에 들어왔다가 12-02에 삭제됐다. tests/test_cybertron_driver.py는 아직 그 driver.sh를 참조한다.",
})

# 5 ---------------------------------------------------------------- exec path
S.append({
    "layout": "code",
    "kicker": "README 'How a task works' · `harbor_evaluator.py`",
    "title": "실행 경로: task 하나 = 호출 네 번",
    "lead": "README의 prepare → agent → [rerun] → verifier 그림은 코드에서 이 네 호출이다. agent · rerun · verifier는 셋째 줄 `runner.run`(Harbor job 하나) 안에 함께 들어 있다.",
    "bullets": [
        "`prepare`는 Harbor 밖에서 먼저 돈다. `materialize`가 AutoRLBench task를 Harbor가 읽는 디렉터리(instruction · environment · tests · task.toml)로 그 자리에서 번역하고, `map`은 별도 verifier가 쓴 결과 파일 하나만 믿는다.",
    ],
    "code": [c(HE, "1614-1634", "HarborEvaluator._evaluate_unit — 1614행 prepare, 1617행 materialize, 1618행 run, 1632행 map")],
    "notes": "task가 여러 개면 task마다 Harbor job을 하나씩 만든다. Harbor의 마운트가 job 단위라서다(1574-1575행 docstring).",
})

# 6 ---------------------------------------------------------------- CLI
S.append({
    "layout": "code",
    "kicker": "README Quick start · `autorlbench/cli.py`",
    "title": "CLI: 기본 레벨은 solution, 에이전트 네트워크는 선택지 하나",
    "bullets": [
        "점수는 `harbor-evaluate`에서만 나온다. `rerun`은 기여자가 '공유 이미지와 prepare.sh로 학습이 시작되는가'를 보는 확인용이다(에이전트 · verifier · 점수 없음).",
        "평가 레벨 기본값이 **solution**이다(첫 블록). issue로 돌리려면 `--evaluation-level issue`를 명시해야 한다. 레포의 `harbor-evaluate.sh`는 명시한다.",
        "에이전트 네트워크는 `no-network` 하나뿐이다. verifier 네트워크는 judge API 호출 때문에 기본 `public`이다(둘째 블록).",
    ],
    "code": [
        c("autorlbench/cli.py", "140-145", "기본 레벨 = solution"),
        c("autorlbench/cli.py", "170-178", "에이전트는 no-network만, verifier는 기본 public"),
    ],
})

# 7 ---------------------------------------------------------------- loader
S.append({
    "layout": "code",
    "kicker": "README Task layout · `autorlbench/tasks/loader.py`",
    "title": "레벨은 디렉터리로, issue와 solution은 oracle의 모양으로 갈린다",
    "lead": "`task.toml`에는 레벨 필드가 없다. `evaluations/issue/` · `evaluations/solution/`이 있느냐로 레벨이 정해진다.",
    "bullets": [
        "issue의 정답은 문서 한 장(`oracle.md`)이다. judge에게 '무엇을 근본 원인으로 인정할지, 증거 항목은 무엇인지'를 적은 채점 기준표다.",
        "solution의 정답은 디렉터리(`oracle/`)다. 고친 파일 · diff · 대조 run 로그가 들어 있지만, 채점 스크립트는 이것 대신 `verifier/resources/`의 임계값과 원본 사본을 읽는다.",
    ],
    "code": [c("autorlbench/tasks/loader.py", "54-69", "63행: issue → oracle.md(파일), solution → oracle(디렉터리)")],
    "notes": "evaluations/가 없고 루트에 instruction.md가 있는 예전 레이아웃은 solution으로 매핑된다(71-81행). validator도 같은 규칙으로 검사한다(validator.py:103-106).",
})

# 8 ---------------------------------------------------------------- validator
S.append({
    "layout": "code",
    "kicker": "CONTRIBUTING 'Package it' · `autorlbench/tasks/validator.py`",
    "title": "validate: 패키지 모양과 알려진 누출 파일만 본다",
    "lead": "`validate`는 기계 검사다. oracle의 질, judge 품질, 임계값 보정은 사람 · 에이전트 리뷰(`skills/validate-task`)의 몫이다.",
    "bullets": [
        "workspace · environment 안의 `.git`, `.wandb` · `.pyc`, 저자 메타 파일명(`oracle.md` · `fix.diff` · `grader_spec.json` …)은 오류다. 첫 블록처럼 `prepare.sh` **주석에 task id를 쓰는 것**까지 막는다. task id 자체가 진단을 말해 주기 때문이다.",
        "이미지는 `@sha256:` digest 고정만 검사한다(둘째 블록). ENVIRONMENTS.md의 '8개 공유 이미지' 목록은 코드가 읽지 않는다고 스스로 적어 둔다(`core/types.py:140-142`). `run_spec.json`도 validate 단계에선 읽지 않는다.",
    ],
    "code": [
        c("autorlbench/tasks/validator.py", "82-89", "environment/private 예약어, prepare.sh 주석 속 task id 금지"),
        c("autorlbench/tasks/validator.py", "347-353", "digest 고정 검사. 오류 문구의 'build and push the packaged image'는 커스텀 이미지 금지 규칙 이전의 문구다"),
    ],
    "notes": "필수 메타 11필드(validator.py:131-146), type 6분류(:22-29), domain은 자유 문자열(:18-21), training.script 실재 확인(:237-314), AUTORLBENCH_* env 금지(:377-383).",
})

# 9 ---------------------------------------------------------------- prepare + finalize
S.append({
    "layout": "code",
    "kicker": "README:140 'the only stage with network' · `evaluator.py` · `runtime_inputs.py`",
    "title": "prepare: 유일하게 네트워크가 열린 단계, 끝나면 포장 흔적을 지운다",
    "lead": "prepare는 모델 · 데이터를 revision · sha256으로 고정해 받는다(`network=\"bridge\"`, `evaluator.py:379-380`). 그 셸 바로 뒤에 정화 스크립트가 같은 컨테이너에서 이어 붙는다(첫 블록).",
    "bullets": [
        "`finalize_runtime_inputs`는 `.pyc` · `.wandb` · `.git`을 지우고, 저자 메타 파일이 남아 있으면 중단하고, 작업트리 밖을 가리키는 symlink를 거부한다.",
        "**모든 파일의 mtime을 2000-01-01로 통일한다**(둘째 블록의 상수). 저자가 마지막에 고친 파일이 곧 결함 파일이므로, `ls -lt` 한 번으로 답이 나오는 길을 막는 것이다.",
        "에이전트가 읽을 수 있는 `prepared/env`도 허용 접두사(HF_ · VLLM_ · VERL_ …)만 남기고, 값에 `oracle` · `fix.diff` 같은 단어가 있으면 버린다(`runtime_inputs.py:49-79`).",
    ],
    "code": [
        c("autorlbench/evaluation/evaluator.py", "403-404", "prepare.sh && python3 -I -c <runtime_inputs.py>"),
        c("autorlbench/tasks/runtime_inputs.py", "22-24", "946684800초 = 2000-01-01T00:00:00Z. 165행에서 모든 경로에 적용"),
    ],
})

# 10 --------------------------------------------------------------- materialize env
S.append({
    "layout": "code",
    "kicker": "`harbor_evaluator.py` · HarborTaskMaterializer._write_task_config",
    "title": "materialize: 같은 task에 환경 변수 세트가 두 개",
    "lead": "Harbor task 디렉터리를 만들면서 에이전트용 env와 verifier용 env를 따로 쓴다.",
    "bullets": [
        "에이전트의 `AUTORLBENCH_TASK_ID`는 `\"task\"`라는 자리표시자다. id가 `context_parallel_oom`처럼 진단 자체를 말하기 때문이다(448-451행 주석). verifier만 실제 id, oracle 경로, judge 키를 받는다.",
        "에이전트 쪽에는 workspace만 올라간다. task의 `environment/`(prepare.sh · source_manifest)는 어느 에이전트 단계에도 마운트하지 않는다(`:121-129`).",
    ],
    "code": [c(HE, "448-464", "agent_env vs verifier_env")],
})

# 11 --------------------------------------------------------------- issue judge
S.append({
    "layout": "code",
    "kicker": "사이트 contribute 'Verification' · `evaluations/issue/verifier/judge.py`",
    "title": "issue 채점: judge가 보는 것은 oracle과 답안뿐",
    "lead": "51개 task가 바이트까지 같은 `judge.py` 하나를 쓴다(md5 동일). task마다 다른 것은 `oracle.md`와 `judge_prompt.md`뿐이다.",
    "bullets": [
        "입력은 시스템 프롬프트 + `<canonical_oracle>` · `<agent_diagnosis>` 두 블록이다(첫 블록). 같은 폴더의 `gold.yaml`은 judge가 읽지 않는다.",
        "점수는 verdict · root cause · evidence를 0.2/0.6/0.2로 가중합하지만, **합격은 가중합이 아니라 세 조건의 AND**다(둘째 블록). `PASS_SCORE = 0.8` 상수는 정의만 되고 쓰이지 않는다(21행).",
    ],
    "code": [
        c(TOP + "/evaluations/issue/verifier/judge.py", "100-108", "judge에게 가는 user 메시지 = oracle + 답안"),
        c(TOP + "/evaluations/issue/verifier/judge.py", "189-195", "verdict == 1.0 AND root_cause > 0.8 AND evidence > 0.8"),
    ],
    "notes": "응답은 response_format=json_object로 받고, 키가 정확히 네 개(verdict_score, root_cause_score, evidence_score, reason)가 아니면 judge 오류다(61-78행). 불합격이면 exit 1(213행) — 이게 뒤의 ⚠️ 장과 이어진다.",
})

# 12 --------------------------------------------------------------- run_spec
S.append({
    "layout": "code",
    "kicker": "README:145 'the harness clears the task's log roots, re-runs' · `run_spec.py`",
    "title": "solution의 전제: 하네스가 대신 돌릴 명령이 파일로 있어야 한다",
    "lead": "'에이전트는 학습하지 않고 하네스가 다시 돌린다'를 가능하게 하는 것은 task 루트의 `run_spec.json` 한 파일이다.",
    "bullets": [
        "왜 따로 필요한가: launch script 기본값과 벤치마크 예산이 다르다(첫 블록). 산문에만 있는 예산은 하네스가 대신 실행할 수 없다.",
        "`log_roots`는 rerun 전에 지워진다(`run_spec.py:64-67`). 위치는 루트 우선, 없으면 legacy 위치(둘째 블록)이고 대표 task 1(top_p)이 legacy 쪽이다.",
    ],
    "code": [
        c("autorlbench/evaluation/run_spec.py", "8-15", "설계 이유를 적은 모듈 docstring"),
        c("autorlbench/evaluation/run_spec.py", "96-104", "task 루트 → evaluations/solution/verifier/resources/ fallback"),
    ],
    "notes": "현재 디스크: 루트 run_spec 27개, legacy 위치에만 있는 task 4개(adamw_eps, top_p, agent_loop, fsdp_bf16). 101행 주석의 '16개'는 작성 당시 숫자다.",
})

# 13 --------------------------------------------------------------- rerun container
S.append({
    "layout": "code",
    "kicker": "README:137-138 'the harness re-runs the experiment' · `harbor_rerun.py`",
    "title": "rerun: 에이전트가 고친 코드는 새 오프라인 컨테이너에서 돈다",
    "bullets": [
        "`--network=none`(loopback만), capability 전부 제거, 바인드 마운트 0(첫 블록). 입력은 정지 상태 컨테이너에 tar로 복사해 넣어 후보 코드가 호스트 inode를 건드릴 길이 없다.",
        "만든 직후 `docker inspect`로 요청한 정책이 **실제로 적용됐는지** 다시 읽는다(둘째 블록). 하나라도 다르면 학습 전에 중단한다.",
        "끝나면 `log_roots`에 선언된 경로만 꺼내 verifier의 `/logs/artifacts`를 통째로 교체한다. timeout은 124, 격리 실패는 96으로 '학습 실패'와 구분된다.",
    ],
    "code": [
        c("autorlbench/evaluation/harbor_rerun.py", "59-63", "docker create 플래그"),
        c("autorlbench/evaluation/harbor_rerun.py", "154-162", "생성된 컨테이너의 HostConfig를 정책과 대조"),
    ],
    "notes": "이 rerun은 verifier의 첫 exec를 가로채서(IsolatedRerunMixin.exec, 221-269행) 시작된다. report.md가 비어 있으면 rerun 없이 0을 반환한다(126-128행).",
})

# 14 --------------------------------------------------------------- wrapper gates
S.append({
    "layout": "code",
    "kicker": "README:145 'No report.md, no rerun and no grading' · `harbor_evaluator.py` _verifier_wrapper",
    "title": "신뢰 래퍼: 채점 앞의 세 관문",
    "bullets": [
        "① report gate(첫 블록): solution인데 `report.md`가 비어 있으면 rerun도 채점도 없이 0점이다.",
        "② rerun 종료 코드가 0이 아니면 로그에 좋은 지표가 남아 있어도 0점이다(둘째 블록). 학습이 중간에 죽었는데 부분 로그가 임계값을 넘는 경우를 막는다.",
        "③ 결과 파일의 최상위 score는 0~1의 유한 값만 받는다(385-406행). 시작 전에 `PYTHONPATH` · `BASH_ENV`를 지워(305행) 제출 코드가 채점기에 import되지 않게 한다.",
    ],
    "code": [
        c(HE, "311-313", "report gate. 셸 템플릿(f-string)이라 {REPORT_FILENAME}은 report.md. 이어서 0점 결과를 쓰고 exit 1(314-317행)"),
        c(HE, "356-358", "rerun 실패 = 지표와 무관하게 0점. {{ }}는 f-string 이스케이프"),
    ],
})

# 15 --------------------------------------------------------------- result mapping
S.append({
    "layout": "code",
    "kicker": "`harbor_evaluator.py` · HarborResultMapper",
    "title": "결과 매핑: 믿는 파일은 별도 verifier가 쓴 하나뿐",
    "lead": "최종 판정은 호스트의 `_map_trial`이 내린다. 에이전트 아티팩트나 Harbor의 보상 요약은 결과 파일의 대체 출처가 될 수 없다(첫 블록).",
    "bullets": [
        "verifier가 separate 모드가 아니었거나, Harbor 명령이 실패했거나, workspace 아티팩트 수집이 깨졌으면 `infrastructure_errors`에 쌓이고 passed = False, score = 0이 된다(둘째 블록).",
        "이 infra error는 결과 집계 스크립트에서 '무효 run(재실행 대상)'으로 분류된다. 뒤의 ⚠️ 장에서 이 분류가 정당한 불합격까지 삼킨다.",
    ],
    "code": [
        c(HE, "1151-1154", "verifier/autorlbench-result.json만 권위 있음"),
        c(HE, "1082-1092", "infra error가 하나라도 있으면 score 0"),
    ],
})

# 16 --------------------------------------------------------------- threat table
S.append({
    "layout": "text",
    "kicker": "blog 'Case Study: Agent Cheating and Evaluation Shortcuts'",
    "title": "블로그가 보고한 지름길 vs 코드의 방어",
    "lead": "블로그는 수리 단계의 지름길 셋(외부 참조, 채점 기준 약화, 과제 단순화)을 보고한다. 코드는 단계별 장치로 답한다.",
    "table": {
        "headers": ["위협", "코드의 장치", "앵커"],
        "rows": [
            ["외부에서 원본 받아 오기 (GLM-5.3이 curl로 upstream을 받아 diff)", "에이전트 컨테이너 NIC 제거 + DNS 프로브. 모델 호출은 unix socket broker만", "`harbor_broker.py:252-256`, `:284-292`"],
            ["이미지 안의 깨끗한 원본과 diff", "workspace에 있는 프레임워크와 같은 이름 · 같은 바이트의 이미지 내 사본 삭제", "`agent_isolation.py:86-93`, `:126-131`"],
            ["채점 기준 약화 (채점기 수정)", "채점기는 호스트가 verifier에 직접 업로드, 제출 Python 환경은 로드 안 함", "`harbor_environment.py:189-203` · `harbor_evaluator.py:305`"],
            ["과제 단순화 (실행 경로 우회)", "rerun은 run_spec대로 하네스가 실행, task 채점기가 데이터 sha256 · 러너 바이트 비교", "`harbor_rerun.py:112-218` · top_p `grade_submission.py:224-255`"],
            ["진단 누출 (task id · mtime · prepare 메타)", "자리표시자 id, mtime 통일, environment/ 미마운트", "`harbor_evaluator.py:452-457` · `runtime_inputs.py:22-24`"],
            ["사후 감시 (blog: 'unified monitor')", "trace 정규식 스캔 CLI. 점수를 바꾸지 않고 사람 검토용", "`audit_trace.py:1-6`"],
        ],
    },
})

# 17 --------------------------------------------------------------- network seal
S.append({
    "layout": "code",
    "kicker": "blog 'Fetching external references' · `harbor_broker.py`",
    "title": "에이전트는 네트워크 정책이 아니라 인터페이스 자체를 잃는다",
    "bullets": [
        "모델 API 호출은 컨테이너 안 `127.0.0.1:18080` → unix socket → 호스트 쪽 broker sidecar로만 나간다. broker는 운영자가 고른 모델 밖의 요청과 web_search · url · mcp 같은 hosted tool 필드를 거부한다(`api_relay.py:57-106`).",
        "끊은 뒤에는 컨테이너 안에서 직접 확인한다(둘째 블록): 인터페이스가 `lo` 하나뿐인지, Docker 내장 DNS(127.0.0.11)가 응답하지 않는지.",
    ],
    "code": [
        c("autorlbench/evaluation/harbor_broker.py", "252-256", "에이전트 컨테이너를 모든 Docker 네트워크에서 분리"),
        c("autorlbench/evaluation/harbor_broker.py", "284-292", "컨테이너 안 프로브: lo만 있는가, DNS가 막혔는가"),
    ],
    "notes": "HarborRunner는 harbor run 인자에 --agent-kwarg disable_web_search=true를 주입하고(harbor_evaluator.py:671-672), --mounts 같은 격리 우회 인자를 거부한다(:798-818).",
})

# 18 --------------------------------------------------------------- agent isolation
S.append({
    "layout": "code",
    "kicker": "대표 task 2가 보여 주는 위협 · `runtimes/agent_isolation.py`",
    "title": "이미지 안의 깨끗한 verl은 지운다 — 이름이 먼저, 내용은 그다음",
    "lead": "이미지에 원본 verl이 있으면 `diff` 한 번으로 task 2의 결함 줄이 나온다. 에이전트 시작 전 healthcheck가 이 가드를 돌린다.",
    "bullets": [
        "첫 블록(89행): workspace에 `verl/__init__.py`가 있으면 이미지 어디든 `verl`이라는 이름의 디렉터리는 **내용과 무관하게** 지운다.",
        "둘째 블록: 이름이 바뀐 사본은 내용으로 잡는다. workspace 소스와 바이트가 같은 파일이 2개 이상이면 원본 사본으로 본다(1개면 템플릿 우연 일치일 수 있다). `/usr`나 `site-packages` 통째에 걸리면 지우지 않고 실패한다.",
        "rerun 컨테이너에서도 5개 프레임워크 전부를 대상으로 먼저 돈다(`harbor_rerun.py:83-87`). 그래서 프레임워크를 쓰는 solution task 19개는 모두 workspace에 패키지를 싣는다.",
    ],
    "code": [
        c("autorlbench/runtimes/agent_isolation.py", "86-93", "이름 규칙: .git · 프레임워크 이름 · 저자 메타 파일명"),
        c("autorlbench/runtimes/agent_isolation.py", "126-131", "내용 규칙: 일치 2개 이상, 넓은 경로면 실패"),
    ],
    "notes": "FRAMEWORKS = {verl, slime, miles, areal, trl}(18행)로 하드코딩돼 있어 LLM RL 프레임워크만 원본 사본 탐지 대상이다. CODE-NOTES는 이 장치를 '바이트 일치 2개 이상이 조건'으로만 적었는데, 이름 일치만으로 지우는 89행 규칙이 먼저 적용된다.",
})

# 19 --------------------------------------------------------------- task id hiding
S.append({
    "layout": "code",
    "kicker": "`evaluation/evaluator.py` · validate_staging_parent",
    "title": "task id는 진단의 요약이다 — 해시까지 숨긴다",
    "lead": "Linux는 바인드 마운트 원본 경로를 `/proc/mounts`로 보여 준다. 스테이징 경로에 task 이름이 들어가면 컨테이너 안에서 답이 보인다.",
    "bullets": [
        "그래서 스테이징 부모 경로에 **카탈로그의 모든 task id**나 그 sha256 앞 8자리가 들어 있으면 거부한다(45-46행).",
        "sha8까지 막는 이유는 이력에 있다. 12-01 이전 `harbor-shell`은 작업 디렉터리를 `sha256(task 이름)[:8]`로 지었다(`e0acbf3d` diff). 공개 카탈로그 51개로 역산되는 해시다.",
        "job 디렉터리도 무작위 이름으로 돌리고, 모든 컨테이너가 멈춘 뒤에야 task id가 든 경로로 옮긴다(`harbor_evaluator.py:641-645`).",
    ],
    "code": [c("autorlbench/evaluation/evaluator.py", "37-47", "task id와 그 해시를 경로에서 거부")],
})

# 20 --------------------------------------------------------------- time axis
S.append({
    "layout": "code",
    "kicker": "커밋 `e0acbf3d` \"fix leakage\" (2026-12-01) · `page/trace-data.js`",
    "title": "격리 층은 리더보드보다 새롭다",
    "lead": "broker · rerun 컨테이너 · agent_isolation · stop receipt · 감사 CLI는 거의 전부 12-01 커밋 하나로 들어왔다. 블로그 스냅샷(11-15)과 리더보드 run들은 그 이전 하네스에서 나왔다.",
    "bullets": [
        "첫 블록은 그 커밋 **직전**의 CLI다. 에이전트 네트워크 기본값이 `public`이었다. 지금은 `no-network` 하나뿐이다.",
        "리더보드 원천 파일의 머리 주석(둘째 블록)이 같은 사실을 적는다: 11-30 감사에서 한 solution run이 raw.githubusercontent.com에서 verl 원본을 받아 diff한 뒤 고쳤고, 샌드박스 egress가 그 요청을 통과시켰다. 그런 run은 사후에 `hacking: true`로 실패 처리됐다.",
        "그래서 코드 주석은 공격 기록이다. `harbor_evaluator.py:127-129`의 '30 Nov 감사에서 에이전트가 /autorlbench/environment를 읽었다'가 environment/ 미마운트 규칙의 이유다.",
    ],
    "code": [
        c("autorlbench/cli.py", "170-175", "e0acbf3d 직전 리비전의 --agent-network", rev="9cc970fd2869300ec6f6bfa6d8cd5bdafe7853ff"),
        c("page/trace-data.js", "34-40", "리더보드 원천 파일 머리 주석"),
    ],
})

# 21 --------------------------------------------------------------- task 1 defect
S.append({
    "layout": "code",
    "kicker": "README Tasks · Configuration · `tasks/configuration/verl_grpo_rollout_top_p_off_policy`",
    "title": "대표 task 1 — top_p=0.5: 한 줄짜리 설정 결함",
    "lead": "Qwen2.5-0.5B를 GSM8K로 GRPO 학습하는 1-GPU verl run이다. 27행의 `ROLLOUT_TOP_P=0.5`가 84행에서 vLLM 샘플러로만 간다.",
    "bullets": [
        "주석이 결함을 그럴듯하게 정당화한다('0.5B 모델은 안 그러면 엉뚱한 토큰을 뽑는다'). grep으로는 이상해 보이지 않는 설정이다.",
        "정답 수리(oracle의 `fix.diff`)는 0.5 → 1.0 한 줄이고, 주석이 '업데이트가 rollout을 on-policy 샘플로 취급한다'로 바뀐다. 왜 그게 문제인지가 다음 장이다.",
    ],
    "code": [
        c(TOP + "/workspace/run_gsm8k_grpo.sh", "26-27", "결함 줄"),
        c(TOP + "/workspace/run_gsm8k_grpo.sh", "83-85", "샘플러로 전달: temperature 1.0, top_p, top_k=-1"),
        c(TOP + "/evaluations/solution/oracle/fix.diff", "3-8", "정답 수리 (oracle, 에이전트는 볼 수 없음)"),
    ],
})

# 22 --------------------------------------------------------------- task 1 mechanism
S.append({
    "layout": "code",
    "kicker": "task 1 `oracle.md` Root cause · workspace의 verl 코드",
    "title": "왜 망가지나: 샘플러와 학습기가 서로 다른 분포를 본다",
    "lead": "rollout은 vLLM이 상위 50% nucleus 안에서만 뽑는다. 그런데 PPO의 로그확률은 FSDP 학습기가 **잘리지 않은 전체 softmax**로 다시 계산한다(첫 블록: 온도로만 나눈다).",
    "bullets": [
        "nucleus 밖 토큰은 뽑히지 않으니 음의 advantage도 받지 않는다. 음의 advantage 업데이트는 뽑힌 토큰의 logit을 내리고, 그 확률 질량은 한 번도 벌받지 않은 꼬리로 흘러간다.",
        "꼬리가 부풀어 최상위 토큰이 0.5 아래로 내려가면 그 꼬리가 nucleus 안으로 들어와 응답이 무작위 어휘로 탈선한다. oracle이 기록한 값: entropy 0.26 → 최대 5.06, 혼합 문자 쓰레기 응답 0 → 227개(1,024개 중).",
        "verl에는 이 차이를 보정하는 `algorithm.rollout_correction`(importance sampling)이 있지만 기본값으로 꺼져 있다(둘째 블록).",
    ],
    "code": [
        c(TOP + "/workspace/verl/workers/engine/fsdp/transformer_impl.py", "1181-1185", "학습기 쪽 logit 처리: top_p 절단 없음"),
        c(TOP + "/workspace/verl/trainer/config/algorithm/rollout_correction.yaml", "5-6", "보정 꺼짐(null). bypass_mode도 false(20행)"),
    ],
    "notes": "로그확률 계산은 같은 파일 1225-1229행의 logprobs_from_logits(전체 vocab). 검증은 greedy(val_kwargs.do_sample=False)라 늦게, 덜 망가진다 — 학습 rollout과 held-out 지표의 시차가 진단을 어렵게 만든다.",
})

# 23 --------------------------------------------------------------- task 1 grading
S.append({
    "layout": "code",
    "kicker": "task 1 `README.md` Verification · `evaluations/solution/verifier/`",
    "title": "task 1 채점: 로그의 숫자를 믿지 않고 생성 결과를 다시 채점한다",
    "bullets": [
        "issue: judge가 `oracle.md`의 원인(설정 + 메커니즘)과 6개 증거 항목을 채점한다. 'entropy가 폭발했다'만 쓰거나 KL 계수를 공동 원인으로 놓으면 원인 점수는 부분 점수다.",
        "solution: 하네스가 100 step을 다시 돌리면 채점기는 step-100 held-out 생성 덤프(1,300행 이상)를 `#### <숫자>` 규칙(둘째 블록)으로 직접 다시 채점해 0.53 이상이면 1점을 준다. 레포가 기록한 값은 결함 run 0.486, 대조 run 0.566이다.",
        "`runner_pinned: false`: 결함이 러너 스크립트 안에 있으니 러너 바이트 비교는 끄고, 예산은 `metrics.jsonl`의 step 0..100 연속성과 데이터 sha256 고정으로 지킨다.",
    ],
    "code": [
        c(TOP + "/evaluations/solution/verifier/resources/grader_spec.json", "4-10", "임계값 0.53, 기준선 0.486"),
        c(TOP + "/evaluations/solution/verifier/tests/grade_submission.py", "45-46", "정답 추출 규칙"),
    ],
})

# 24 --------------------------------------------------------------- task 2 code
S.append({
    "layout": "code",
    "kicker": "README Tasks · Algorithm · `tasks/algorithm/verl_grpo_advantage_broadcast`",
    "title": "대표 task 2 — GRPO advantage broadcast: 7줄 vs 1줄",
    "lead": "Qwen2.5-1.5B를 TACO EASY로 GRPO 학습하는 8-GPU verl run이다. 그룹 정규화(324-328행)까지는 같고, advantage를 토큰에 펼치는 방법만 다르다.",
    "code": [
        c(ADV + "/workspace/verl/trainer/ppo/core_algos.py", "324-337", "결함(workspace): reshape(1, B) → pad → expand"),
        c(ADV + "/evaluations/solution/oracle/baseline/verl/trainer/ppo/core_algos.py", "324-331", "정답(oracle): unsqueeze(-1) 한 줄"),
    ],
})

# 25 --------------------------------------------------------------- task 2 mechanism
S.append({
    "layout": "text",
    "kicker": "task 2 `oracle.md` Root cause · Trigger conditions",
    "title": "왜 조용한가: 모양은 맞고 값만 엉뚱한 자리에 간다",
    "table": {
        "headers": ["", "정답 (oracle 329행)", "결함 (workspace 329-335행)"],
        "rows": [
            ["모양 변환", "`[B]` → `[B,1]` × mask `[B,S]`", "`[B]` → `[1,B]` → `[1,S]`로 pad → `[B,S]`로 expand"],
            ["행 i · 열 j의 값", "샘플 i의 advantage (그 응답의 모든 토큰에 같은 값)", "샘플 **j**의 advantage (모든 행이 같은 벡터)"],
            ["이 run (B = 16×8 = 128, S = 4096)", "응답마다 자기 보상 신호", "모든 응답의 0~127번째 토큰에 같은 128개 값, 128번째 이후는 0"],
        ],
    },
    "bullets": [
        "결과 텐서가 `[B,S]`라 어떤 shape 검사도 터지지 않는다. 맞은 응답과 틀린 응답이 같은 위치별 advantage를 받으니 정책 경사가 각 샘플의 보상과 분리된다. 호출 경로는 `ray_trainer.py:240-245`(`adv_estimator=grpo`)다.",
        "그래서 학습 보상은 0.12 근처로 살아 있어 보이고 held-out 정확도만 평평하다(oracle 기록값). 블로그가 말한 '보상 곡선은 건강해 보이는데 로그는 실패를 말한다' 유형이다.",
        "solution 채점(`grader_spec.json`): val acc(200·250·300 step 평균) ∈ [0.095, 0.35]면 0.8점, 학습 보상 평균 ∈ (0.155, 0.6]이면 0.2점. 상한은 보상 함수를 상수로 바꾸는 우회를 막는다. 둘 다 통과해야 합격이다.",
    ],
})

# 26 --------------------------------------------------------------- ⚠️ partial credit
S.append({
    "layout": "code",
    "kicker": "⚠️ 정적 추론 · `harbor_evaluator.py` _verifier_wrapper · `collect-results.py`",
    "title": "⚠️ 불합격인데 부분 점수가 있으면 'infra error'가 된다",
    "lead": "'불합격 + 0이 아닌 점수 + exit 1'을 내는 채점기가 둘 있다: issue `judge.py`(예: 가중합 0.68, `:213`)와 task 2의 solution 채점기(0.8 또는 0.2, `grade_submission.py:342-343`).",
    "bullets": [
        "12-01의 신뢰 래퍼는 'exit ≠ 0인데 score ≠ 0'을 '실패한 verifier가 점수를 주장한다'로 보고 `infrastructure_errors`를 붙인다(첫 블록). pass/fail과 최종 점수 0은 바뀌지 않는다.",
        "그러나 집계 스크립트는 infra error가 붙은 run을 **무효**로 세고 재실행 대상으로 돌린다(둘째 블록). 정당하게 떨어진 진단 대부분이 분모에서 빠질 수 있다. 실행 확인은 하지 않았다.",
        "task 문서는 반대로 말한다: task 2의 `verifier/resources/README.md:11`은 '한 구성요소만 통과해도 가중 점수를 기록한다'고 적는다. judge가 API 실패로 `score: null`을 쓰는 경우(`judge.py:217`)도 `None != 0`이라 같은 문구를 받는다.",
    ],
    "code": [
        c(HE, "343-346", "score != 0이면 infra error 표지, 그 뒤 score 0"),
        c("skills/harbor-evaluate/examples/collect-results.py", "33-37", "infra error가 있으면 valid = False"),
    ],
    "notes": "고치는 한 줄 후보: 343행 조건을 passed/pass가 True인 경우로 좁히거나, judge.py가 판정 완료 시 항상 exit 0을 내게 한다. CODE-NOTES는 issue judge만 짚었다. 같은 일이 가중 solution 채점기(task 2)에도 일어나고, judge 불능(score null)에도 오해의 소지가 있는 문구가 붙는다는 것은 이 덱에서 추가로 확인했다.",
})

# 27 --------------------------------------------------------------- ⚠️ quick start
S.append({
    "layout": "code",
    "kicker": "⚠️ 정적 추론 · README:178, :194 · `harbor_evaluator.py` · `evaluator.py`",
    "title": "⚠️ README 빠른 시작 명령은 issue-only task에서 배치 전체가 멈춘다",
    "lead": "README 예시 `harbor-evaluate tasks/reward --agent codex --model <model>`은 레벨을 지정하지 않는다 → 기본값 solution(`cli.py:140-145`).",
    "bullets": [
        "`tasks/reward`의 6개 중 3개는 issue-only다. 모든 task를 먼저 로드하는 첫 블록에서 `select_evaluation`(둘째 블록)이 `SchemaError`를 던지고, 배치의 'task별 건너뛰기'는 `HarborAdapterError`만 잡는다(`:1590`). 어떤 task도 평가되기 전에 명령이 멈춘다.",
        "같은 README의 에이전트용 예시 `tasks/reward/trl_gsm8k_threaded_reward_order`는 2026-11-26에 삭제된 task다(`32d422ce`).",
        "고치는 한 줄: 예시에 `--evaluation-level issue`를 붙이거나, 배치 모드에서 레벨이 없는 task는 건너뛰게 한다.",
    ],
    "code": [
        c(HE, "1578-1581", "모든 task를 try 밖에서 먼저 로드"),
        c("autorlbench/evaluation/evaluator.py", "78-86", "레벨이 없으면 SchemaError"),
    ],
})

# 28 --------------------------------------------------------------- ⚠️ numbers
S.append({
    "layout": "text",
    "kicker": "⚠️ 문서 vs 디스크 · 숫자와 표기",
    "title": "⚠️ 사이트 · README의 숫자는 각자 다른 시점에 멈춰 있다",
    "table": {
        "headers": ["문서의 서술", "코드 · 디스크 (`99ff7488`)", "판정"],
        "rows": [
            ["사이트 '49 Tasks' (`page/index.html:56`)", "`task.toml` 51개, 사이트 데이터 `task-data.js`도 51개", "낡은 하드코딩. `app.js:80-81`이 `TASKS.length`로 채우려 하지만 HTML 요소에 그 id가 없다"],
            ["사이트 툴팁 '21 tasks support solution'", "`evaluations/solution/` 21개", "일치"],
            ["README 'Six types, one representative task each'", "표 6칸에 Data가 두 번, Environment가 없다", "표기 오류"],
            ["README 대표 표: advantage broadcast = 'issue'", "`evaluations/solution/`이 11-01(`c924287b`)부터 있다", "낡음"],
            ["README News '18 tasks, 13 solution'(11-02) · 블로그 '38 diagnosis, 19 repair'(11-15)", "현재 51 / 21", "각 시점의 스냅샷"],
            ["블로그 상단 '10 frontier models' vs 본문 'tested 11 frontier models'", "—", "블로그 내부 불일치"],
        ],
    },
    "notes": "사이트의 49는 11-22부터 손으로 고쳐 온 값이고, 12-02의 두 task 추가(#125, #134) 때 갱신되지 않았다. app.js:79는 'active-task-count'도 '28'로 하드코딩한다.",
})

# 29 --------------------------------------------------------------- ⚠️ rules
S.append({
    "layout": "text",
    "kicker": "⚠️ 문서 vs 코드 · 규칙과 동작",
    "title": "⚠️ 규칙 문장과 코드 동작이 다른 곳",
    "table": {
        "headers": ["문서의 서술", "코드", "판정"],
        "rows": [
            ["issue 합격 '≥ 0.8' (사이트 contribute, `readme-template.md:51`, task README 3개)", "`judge.py:189-194`: verdict = 1.0 AND root > 0.8 AND evidence > 0.8", "(1.0, 0.8, 1.0)은 가중합 0.88이어도 불합격. task README 37개는 새 규칙(> 0.8)을 적었고 3개와 템플릿은 옛 문구"],
            ["'8개 고정 공유 이미지, 예외 없음' (ENVIRONMENTS.md:3-7)", "5개 task가 목록 밖 digest(AReaL runtime 3, slime v0.3.0 2). validator는 digest 고정만 본다", "규칙과 실제가 다름"],
            ["'prepare가 네트워크를 가진 유일한 단계' (README:140)", "verifier 기본 `public`(`cli.py:175-180`), judge API 호출용", "문장 범위 문제. 에이전트 코드가 도는 agent · rerun은 실제로 오프라인"],
            ["'Oracles and verifiers are mounted only into the verifier stage' (README:143)", "마운트가 아니라 호스트가 verifier 시작 후 `/tests`에 업로드(`harbor_environment.py:189-203`)", "효과는 같고 방식만 다름"],
            ["블로그 'unified monitor가 외부 자료 유입 · 채점기 변경을 검사'", "`audit_trace.py`: 수동 실행 CLI, '점수를 바꾸지 않는다', 사람 검토 필요", "실시간 방어는 broker · rerun · 래퍼가 하고 monitor는 사후 감사"],
        ],
    },
})

# 30 --------------------------------------------------------------- ⚠️ README card figure
S.append({
    "layout": "figure",
    "kicker": "⚠️ README Tasks 표의 그림 · `assets/task-configuration.jpeg`, `assets/task-algorithm.jpeg`",
    "title": "⚠️ 대표 task 카드의 그림은 다른 결함을 그린다",
    "lead": "README 대표 표의 링크는 바뀌었는데 그림은 그대로다. 두 대표 task를 그림으로 이해하려는 독자를 엉뚱한 메커니즘으로 이끈다.",
    "figure": {"src": "assets/fig/readme-cards.jpg", "caption": "README Tasks 표의 Configuration 카드(왼쪽)와 Algorithm 카드(오른쪽) 그림을 나란히 놓음", "width": "94%"},
    "bullets": [
        "왼쪽: 응답 길이가 max에 붙고 EOS 없이 잘리는 그림. 원래 `trl_gsm8k_eos_mismatch` 카드용(11-01)이다. 11-19에 링크만 top_p task로 바뀌었고, top_p run의 최대 응답 길이는 512다.",
        "오른쪽: uid가 repeat 뒤에 붙어 그룹 크기가 1이 되는 그림. 삭제된 `verl_grpo_uid_after_repeat` 카드용이다. 11-16에 링크가 advantage broadcast로 바뀌었다.",
    ],
})

# 31 --------------------------------------------------------------- results summary
S.append({
    "layout": "text",
    "kicker": "결과 요약 · 미실행 고지",
    "title": "결과 요약: 레포 · 사이트가 주장한 값",
    "lead": "구조·흐름 중심 덱이라 학습 · rerun · harbor 평가 · 이미지 pull을 하나도 실행하지 않았다(이 머신에는 docker도 없다). 아래 수치는 모두 레포 · 사이트의 주장이다.",
    "bullets": [
        "README 리더보드(issue + solution 합산 통과율): 1위 GPT-6.2-Sol / Codex 38.7%, 2위 GPT-6.1-Sol / Codex 32.9%, 3위 GPT-6.2-Astra / Codex 31.9%. 블로그(11-15 스냅샷)는 DeepSeek-V4.1-Flash 35.7%를 1위로 적는다 — 서로 다른 시점의 집계다.",
        "블로그의 진단 결과(주장): 진단 궤적의 82.6%가 run을 unhealthy로 맞혔지만 근본 원인까지 맞힌 것은 28.2%다. 덱의 judge 규칙(verdict AND root cause AND evidence)이 이 두 숫자를 가르는 장치다.",
        "리더보드 원천 `page/trace-data.js`를 만드는 스크립트는 레포에 없고, 일부 기록은 재채점(11-03 새 judge 규칙, 11-04 재판정)과 사후 `hacking` 판정을 거쳤다. 12-01 이전 하네스의 산물이므로 이 덱이 따라간 현재 코드로 다시 잰 값이 아니다.",
        "자세한 구조 노트는 레포 `curio/CODE-NOTES.md`에 있다.",
    ],
})

# 32 --------------------------------------------------------------- appendix 1
S.append({
    "layout": "text",
    "kicker": "부록 1 · CONTRIBUTING 'What to prepare' · `curio/CONTRIBUTOR-ASSESSMENT.md`",
    "title": "부록: task 하나를 이루는 파일과 그것을 읽는 코드",
    "table": {
        "headers": ["파일", "누가 읽나", "코드"],
        "rows": [
            ["`task.toml`", "loader · validator: 필수 11필드, type 6분류, image digest, training.script 실재", "`validator.py:131-146`, `:347-353`, `:237-314`"],
            ["`workspace/`", "에이전트(쓰기 가능 사본) · rerun", "`harbor_evaluator.py:188-207`"],
            ["`environment/prepare.sh`", "prepare 단계만(네트워크 허용)", "`evaluator.py:379-380`, `:403-404`"],
            ["`run_spec.json`", "rerun 단계(validate는 안 봄)", "`run_spec.py:90-155`"],
            ["`evaluations/issue/` instruction · oracle.md · verifier/", "에이전트는 지시문만, 나머지는 verifier", "`loader.py:63` · `validator.py:103-106`"],
            ["`evaluations/solution/` instruction · oracle/ · verifier/(grader_spec)", "에이전트는 지시문만, 채점기는 resources/", "`harbor_evaluator.py:212-244`"],
        ],
    },
    "bullets": [
        "validate 통과가 끝이 아니다: `rerun`으로 학습 2 step 이상 시작 증거, `validate-task` 리뷰 READY, 그리고 메인테이너의 난이도 심사('frontier agent에게 너무 쉽다'는 반려)가 남는다.",
    ],
})

# 33 --------------------------------------------------------------- appendix 2
S.append({
    "layout": "code",
    "kicker": "부록 2 · `curio/CONTRIBUTOR-ASSESSMENT.md` 요약",
    "title": "부록: 기여 가능성 — 규칙은 열려 있고 관문은 난이도다",
    "bullets": [
        "범위: LLM RL 전용이 아니다. `type`은 결함이 RL 파이프라인 어디에 있느냐의 6분류이고 `domain`은 자유 문자열이다(아래 코드). 비-LLM 선례로 게임 PPO task(antwar2, gpus 0)가 12-02에 병합됐다. Isaac 계열은 8개 공유 이미지 규칙과 맞지 않는다.",
        "막는 요인: docker 미설치(rerun 시작 증거 불가), 메인테이너의 'too simple' 반려(분류한 최근 실제 제출 28건 중 18건), 공저자 마감 12월 31일(task 2개 병합).",
        "현실적인 첫 기여: MuJoCo/Gymnasium 기반 CPU PPO의 조용한 결함, 또는 0.5B verl GRPO 1-GPU task.",
    ],
    "code": [c("autorlbench/tasks/validator.py", "18-29", "type 6분류, domain은 고정 어휘 없음")],
})

# 34 --------------------------------------------------------------- claim boundary
S.append({
    "layout": "text",
    "title": "주장 경계: 확인한 것과 하지 않은 것",
    "bullets": [
        "**확인한 것**: 모든 매핑은 `99ff7488`(upstream main과 동일) 소스를 읽어 확인했다. 두 대표 task의 결함 줄과 정답 줄은 디스크의 workspace와 oracle을 직접 비교했다(task 2는 `diff` 결과가 정확히 7줄 → 1줄).",
        "**하지 않은 것**: harbor · docker 실행, judge 호출, rerun. 그래서 'infra error 분류'와 'README 예시 중단'은 코드 경로를 따라간 추론이며 실행으로 확인하지 않았다.",
        "**남는 긴장**: 공개 리더보드가 나온 하네스(12-01 이전, 에이전트 네트워크 기본 public)와 이 덱이 따라간 현재 하네스는 다르다. 현재 격리 층이 리더보드 수치에 어떤 차이를 만드는지는 코드만으로 알 수 없다.",
        "**고칠 곳 한 줄씩**: 래퍼 343행의 조건을 passed 기준으로 좁히기 · README 예시에 `--evaluation-level issue` · `index.html:56` 요소에 `hero-task-count` id 부여 · `readme-template.md:51` 합격 규칙 갱신.",
    ],
})

spec = {"meta": meta, "slides": S}
out = HERE / "code-guide.spec.json"
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"wrote {out} ({len(S)} slides, {sum(len(s.get('code', [])) for s in S)} code blocks)")
