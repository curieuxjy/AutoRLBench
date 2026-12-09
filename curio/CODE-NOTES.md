# AutoRLBench 코드 구조·흐름 노트

> 기준 커밋: `99ff7488` (upstream `Thinking-Space/AutoRLBench` main, 2026-12-02). 모든 앵커는 레포 루트 기준 `경로:행` 또는 `경로:시작-끝`이다.
> 이 노트는 **코드를 읽어서** 정리한 것이다. 학습, rerun, harbor 평가, docker 이미지 pull은 하나도 실행하지 않았다(이 머신에는 docker도 없다). 리더보드 수치는 레포가 주장하는 값으로만 인용한다.
> 앵커는 `curio/notes/tools/verify_anchors.py`로 파일 존재, 행 범위, 핵심 문자열을 기계적으로 검사했다.

---

## 0. 한눈에

AutoRLBench는 "**실제로 망가진 RL 학습 run 하나 = task 하나**"로 구성된 벤치마크다. 평가받는 것은 코딩 에이전트(Codex, Claude Code 등)이고, 에이전트가 하는 일은 두 가지다.

- **issue**: 망가진 run의 스냅샷(코드, 설정, 로그, 메트릭)을 읽고 근본 원인을 `agent_answer.md`에 쓴다. LLM judge가 숨겨진 `oracle.md`와 비교해 채점한다.
- **solution**: 워크스페이스를 고친 뒤 `report.md`를 낸다. 에이전트는 학습을 직접 돌리지 않는다. 하네스가 고친 워크스페이스로 실험을 다시 돌리고(rerun), 새로 나온 로그만 보고 임계값으로 채점한다.

코드의 대부분(`autorlbench/`, 약 1만 행)은 채점 로직이 아니라 **정답이 에이전트에게 새지 않게 막는 격리 장치**다. 채점 로직 자체는 task마다 들어 있는 `evaluations/*/verifier/`에 있다.

```text
                 host (trusted)                                      containers (same digest-pinned image)
 ┌────────────────────────────────────────┐
 │ cli.py harbor-evaluate                 │
 │  └ HarborEvaluator.evaluate            │
 │     1 load_valid_package (validator)   │
 │     2 HarborPreparer.prepare ───────────────▶ [prepare]  network=bridge, environment/ + private/ RO mount
 │        └ finalize_runtime_inputs           │            → workspace/ + prepared/ (sanitized, mtime=2000-01-01)
 │     3 HarborTaskMaterializer               │
 │        (instruction / workspace / tests)   │
 │     4 HarborRunner → `harbor run` ──────────▶ [agent]   no NIC, inference via unix-socket broker only,
 │        GuardedDockerEnvironment            │            agent_isolation strips image oracles, no /tests
 │        + Guarded<Agent>                    │            stop → host writes stop receipt
 │                                         ────▶ [rerun]   (solution only) docker create --network=none,
 │        IsolatedRerunMixin.exec             │            cap-drop ALL, no mounts, inputs copied in
 │                                         ────▶ [verifier] separate container, trusted /tests uploaded by host,
 │                                             │            judge.py (issue) / grade_submission.py (solution)
 │     5 HarborResultMapper.map               │
 │        → report.json (passed/score/infra)  │
 └────────────────────────────────────────┘
```

---

## 1. 엔트리포인트와 CLI

| 진입점 | 내용 | 앵커 |
|---|---|---|
| `python3 -m autorlbench` | `cli.main` 호출 | `autorlbench/__main__.py:1-5` |
| `harbor-evaluate.sh` | issue 레벨 `harbor-evaluate` 예시 한 줄(`<judge-model>`과 `<model>`은 자리표시자) | `harbor-evaluate.sh:1-4` |
| `rerun.sh` | 제출자용 `rerun` 예시(HF mirror, debug 로그) | `rerun.sh:1-4` |

`cli.py`의 서브커맨드는 **4개**다(위임 지시서는 3개로 적었는데 `harbor-shell`이 하나 더 있다).

| 서브커맨드 | 역할 | 파서 | 디스패치 | 실제 일하는 곳 |
|---|---|---|---|---|
| `validate` | task 패키지의 디렉터리와 `task.toml` 스키마 검사. `--lenient`이면 optional dir 검사를 건너뜀 | `autorlbench/cli.py:65-67` | `autorlbench/cli.py:288-300` | `TaskEvaluator.validate` → `load_task_package` |
| `rerun` | 제출자가 하는 환경 확인. prepare 후 `run_spec.json` 실험을 원본 워크스페이스에서 실행. 에이전트·verifier·점수는 없음 | `autorlbench/cli.py:69-121` | `autorlbench/cli.py:302-328` | `TaskEvaluator.rerun` (`autorlbench/evaluation/evaluator.py:119-266`) |
| `harbor-evaluate` | 실제 벤치마크 평가. 기본 레벨은 **solution**(`autorlbench/cli.py:140-145`). agent network는 `no-network`만 허용(`autorlbench/cli.py:169-174`). 나머지 인자는 `harbor run`으로 그대로 넘김 | `autorlbench/cli.py:123-200` | `autorlbench/cli.py:330-359` | `HarborEvaluator.evaluate` (`autorlbench/evaluation/harbor_evaluator.py:1566-1597`) |
| `harbor-shell` | prepare 후 agent 단계와 같은 컨테이너에서 대화형 셸을 연다(디버그용) | `autorlbench/cli.py:202-277` | `autorlbench/cli.py:361-391` | `HarborShell` (`autorlbench/evaluation/harbor_evaluator.py:1328`) |

- 인자 하나로 task 하나 또는 카테고리 디렉터리 전체를 받을 수 있다. 자식 중 `task.toml`이 있는 디렉터리를 task로 펼친다(`autorlbench/cli.py:26-57`).
- `TaskEvaluator`는 **채점 진입점이 없다**. 유지보수자의 환경 확인용이다(`autorlbench/evaluation/evaluator.py:100-105`). 점수는 Harbor 경로에서만 나온다.

---

## 2. task 정의 구조

### 2.1 디렉터리 구성 (loader가 보는 것)

```text
tasks/<type>/<task_id>/
├── task.toml              # 이 파일이 있어야 task로 인정 (TASK_FILE)
├── README.md              # 리뷰어용 task card. 에이전트는 볼 수 없음
├── run_spec.json          # rerun 명령, env, timeout, log_roots (레벨 공통)
├── workspace/             # 에이전트가 보는 망가진 run (코드 + 동결 로그)
├── environment/prepare.sh # 네트워크가 열린 유일한 단계 (모델·데이터 받기)
└── evaluations/
    ├── issue/     instruction.md · oracle.md(파일) · verifier/{test.sh, judge.py, judge_prompt.md, provenance/, prepare/}
    └── solution/  instruction.md · oracle/(디렉터리) · verifier/{test.sh, tests/grade_submission.py, resources/grader_spec.json}
```

- task 인정 기준은 `TASK_FILE = "task.toml"`이다(`autorlbench/core/types.py:137`, `autorlbench/cli.py:21-23`).
- **issue와 solution은 oracle의 형태로 구분된다.** issue는 `oracle.md` 파일, solution은 `oracle/` 디렉터리다(`autorlbench/tasks/loader.py:63`). validator도 같은 규칙으로 검사한다(`autorlbench/tasks/validator.py:103-106`). 레벨은 `evaluations/issue|solution` 디렉터리가 있는지로만 결정되고, `task.toml`에는 레벨 필드가 없다(`autorlbench/tasks/loader.py:54-69`).
- 예전 레이아웃(루트에 `instruction.md`와 `oracle/`)은 solution으로 매핑된다(`autorlbench/tasks/loader.py:71-81`).
- 경로 묶음 타입: `EvaluationPaths`(`autorlbench/core/types.py:10-21`), `TaskPaths`(`autorlbench/core/types.py:24-33`), `TaskPackage`(`autorlbench/core/types.py:68-83`).

### 2.2 로드와 검증

`load_task_package`(`autorlbench/tasks/loader.py:168-183`)는 경로를 해석한 뒤 다음 순서로 진행한다.

1. `validate_task_paths`(`autorlbench/tasks/validator.py:32-51`): 디렉터리와 진입 파일이 있는지 본다.
   - `_validate_isolation_inputs`(`autorlbench/tasks/validator.py:54-89`): 정답이 새는 것을 막는 회귀 가드다. workspace와 environment 안의 `.git`, `.wandb`/`.pyc`/`__pycache__`, `PRIVATE_NAMES`(`autorlbench/tasks/runtime_inputs.py:12-19`; `oracle.md`, `fix.diff`, `grader_spec.json`, `source_manifest.json` 등)를 막는다. 스테이지 밖으로 나가는 symlink와 예약어 `environment/private`도 막고, **`prepare.sh` 주석에 task id를 쓰는 것**도 금지한다.
2. `validate_metadata`(`autorlbench/tasks/validator.py:122-206`)
   - 필수 필드 11개: title, submitter, license, created_date, type, domain, model, dataset, training, environment, outcome (`autorlbench/tasks/validator.py:131-146`).
   - `type`은 6개 카테고리 중 하나여야 한다(`autorlbench/tasks/validator.py:22-29`). **`domain`은 자유 문자열이다.** 주석에 "benchmark keeps adding new scenarios, no fixed vocabulary"라고 적혀 있다(`autorlbench/tasks/validator.py:18-21`).
   - `outcome.failure_type`과 `failure_reason`은 비어 있으면 안 된다(`autorlbench/tasks/validator.py:202-205`).
   - `training.script`는 `workspace/` 기준 상대경로여야 하고 실제로 존재해야 한다(`autorlbench/tasks/validator.py:237-314`).
   - `environment.image`는 **`@sha256:` digest 고정이 필수**다(`autorlbench/tasks/validator.py:347-353`). `AUTORLBENCH_*` env는 금지(`autorlbench/tasks/validator.py:377-383`, `autorlbench/core/types.py:238-245`).
3. `load_environment_plan`(`autorlbench/tasks/loader.py:98-147`) → `EnvironmentPlan`(`autorlbench/core/types.py:189-245`). 필드는 image, image_stack, prepare, env, gpus다.

**validator가 검사하지 않는 것 (정적 확인):**
- `run_spec.json`. `validator.py`는 이 파일을 읽지 않는다. 잘못된 spec은 `rerun`이나 materialize 시점의 `load_run_spec`에서야 `RunSpecError`로 드러난다(`autorlbench/evaluation/run_spec.py:90-155`).
- `ENVIRONMENTS.md`의 8개 공유 이미지 목록. 코드는 이 표를 읽지 않는다고 스스로 밝힌다(`autorlbench/core/types.py:140-142`). digest만 고정돼 있으면 목록 밖 이미지도 통과한다. 디스크 기준으로 5개 task(AReaL 3, slime v0.3.0 2)가 목록 밖 digest를 쓴다(§6).
- oracle 내용, judge 품질, 임계값 보정. 이것들은 사람 또는 에이전트 리뷰(`skills/validate-task`)가 맡는다.

### 2.3 prepare 입력 스테이징과 런타임 입력 정화

- `stage_prepare_environment`(`autorlbench/tasks/staging.py:8-23`): `environment/`를 하드링크로 복사하고, `evaluations/issue/verifier/prepare/`를 `private/`로 덧붙인다. 이 트리는 **prepare 단계에만** 마운트된다.
- `finalize_runtime_inputs`(`autorlbench/tasks/runtime_inputs.py:96-175`): prepare 직후 같은 컨테이너에서 실행된다(`autorlbench/evaluation/evaluator.py:403-404`가 prepare 셸 뒤에 `python3 -I -c <runtime_inputs.py>`를 붙인다). 하는 일은 다음과 같다.
  - `.pyc`, `.wandb`, `__pycache__`, `.git`을 지운다. `PRIVATE_NAMES`가 남아 있으면 중단한다.
  - **모든 파일과 디렉터리의 mtime을 2000-01-01로 통일한다**(`RUNTIME_TIMESTAMP_NS`, `autorlbench/tasks/runtime_inputs.py:22-24`). 저자가 마지막에 고친 파일을 mtime으로 찾아내는 것을 막기 위해서다.
  - `prepared/env`에서 허용 접두사(PYTHON, HF_, VLLM_, VERL_ 등) 변수만 남기고, 값에 `oracle`, `fix.diff`, `/home/` 같은 단어가 있으면 버린다(`autorlbench/tasks/runtime_inputs.py:49-79`).
  - workspace와 prepared 밖을 가리키는 symlink는 거부한다(이미지 시스템 트리는 예외).

### 2.4 대표 task 1: `tasks/configuration/verl_grpo_rollout_top_p_off_policy` (issue + solution)

| 항목 | 내용 | 앵커 |
|---|---|---|
| 메타 | Qwen2.5-0.5B-Instruct, GSM8K, verl GRPO, **GPU 1장**(RTX PRO 6000 96GB에서 기록), `requires_isolated_stages = true` | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/task.toml:13-40` |
| 결함 | `ROLLOUT_TOP_P=0.5`. 주석이 결함을 그럴듯하게 정당화한다("a 0.5B model otherwise samples stray tokens") | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/workspace/run_gsm8k_grpo.sh:27` → `:84` |
| prepare | Qwen 0.5B(988MB)와 GSM8K raw를 revision, sha256, size로 고정해 받는다. 기록 run의 호스트 RSS 최대치는 **25GB**라는 주석 | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/environment/prepare.sh:16-18`, `:29-44` |
| 동결 증거 | `workspace/results/run100/{metrics.jsonl, rollouts/, val_generations/}` | (디렉터리) |
| issue 지시문 | 진단만 하고 `$AUTORLBENCH_RESULTS/agent_answer.md`를 쓴다. 학습·네트워크·수정 금지 | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/instruction.md:13-28` |
| issue 정답 | `gold.yaml`: verdict unhealthy, root cause `truncated_sampler_trained_on_policy`, 증거 메트릭 목록 | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/gold.yaml:1-19` |
| issue 채점 | `test.sh` → `judge.py`. **judge 입력은 `oracle.md`와 답안뿐이다. `gold.yaml`은 judge가 읽지 않는다**(정적 확인) | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/test.sh:4-6`, `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:81-139`, `:165-180` |
| solution 지시문 | 고치되 **학습 금지**. `report.md` 필수. 하네스가 돌릴 명령과 env를 공개한다. 데이터 sha256이 고정돼 있고 로그 조작은 0점 | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/solution/instruction.md:14-83` |
| rerun spec | `bash run_gsm8k_grpo.sh`, timeout 10800s, log_roots `experiment_logs` (**legacy 위치** `evaluations/solution/verifier/resources/run_spec.json`) | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/solution/verifier/resources/run_spec.json:1-13` |
| solution 채점 | step-100 held-out strict acc ≥ **0.53** (결함 run 0.486, 대조 run 0.566). 데이터 sha256 고정, metrics.jsonl 0..100 run-reality 검사. 점수는 1/0 | `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/solution/verifier/resources/grader_spec.json:1-21`, `tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/solution/verifier/tests/grade_submission.py:286-374` |
| 정답 수리 | `oracle/fix.diff`, `oracle/code_target/run_gsm8k_grpo.sh`, 대조 run 로그 `oracle/recorded_comparison/` | (디렉터리) |

데이터 흐름(issue): `prepare`(모델·데이터 다운로드) → 에이전트가 workspace의 `run_gsm8k_grpo.sh` 27행, `results/run100/metrics.jsonl`(entropy 0.26→5.06), `rollouts/*.jsonl`(garbage 0/227/188)을 읽는다 → `agent_answer.md` → verifier 컨테이너의 `judge.py`가 `oracle.md`와 의미를 비교해 verdict, root cause, evidence 점수를 낸다.

데이터 흐름(solution): 에이전트가 `ROLLOUT_TOP_P=1.0`으로 고치고 `report.md`를 쓴다 → 하네스가 `experiment_logs/`를 비우고 격리 컨테이너에서 100 step을 다시 돌린다 → `grade_submission.py`가 `val_generations/100.jsonl`을 `#### <number>` 규칙으로 다시 채점하고 0.53과 비교한다.

### 2.5 대표 task 2: `tasks/algorithm/verl_grpo_advantage_broadcast`

| 항목 | 내용 | 앵커 |
|---|---|---|
| 메타 | Qwen2.5-1.5B-Instruct, TACO EASY, verl GRPO, **GPU 8장**, 기록 run 8시간 | `tasks/algorithm/verl_grpo_advantage_broadcast/task.toml:13-35` |
| 결함 | `compute_grpo_outcome_advantage`가 길이 B인 advantage를 `[1,B]`로 reshape하고, 시퀀스 축으로 pad한 뒤 행 방향으로 expand한다. 그래서 토큰 j가 샘플 j의 advantage를 받는다 | `tasks/algorithm/verl_grpo_advantage_broadcast/workspace/verl/trainer/ppo/core_algos.py:329-335` |
| 정답 | `scores.unsqueeze(-1) * response_mask` 한 줄 | `tasks/algorithm/verl_grpo_advantage_broadcast/evaluations/solution/oracle/baseline/verl/trainer/ppo/core_algos.py:329` |
| rerun spec | task 루트 `run_spec.json`(새 위치), 300 step, timeout 43200s | `tasks/algorithm/verl_grpo_advantage_broadcast/run_spec.json:1-16` |
| solution 채점 | val acc @200/250/300 ≥ 0.095(결함 0.0815), train reward ≥ 0.155, 가중치 0.8/0.2 | `tasks/algorithm/verl_grpo_advantage_broadcast/evaluations/solution/verifier/resources/grader_spec.json:1-19` |

- 레포 README의 대표 task 표는 이 task를 "Algorithm · issue"(solution 없음)로 표기한다. 디스크에는 `evaluations/solution/`이 2026-11-01(`c924287b`)부터 있다. **README 표기가 낡았다.**
- 이 task가 보여 주는 격리 요구: 이미지 안에 깨끗한 verl 원본이 있으면 `diff` 한 번으로 답이 나온다. 그래서 `agent_isolation`이 workspace 소스와 바이트가 같은 이미지 내 사본을 지운다(§4.2).

---

## 3. 평가 파이프라인 (harbor-evaluate)

### 3.1 상위 흐름

`HarborEvaluator._evaluate_unit`(`autorlbench/evaluation/harbor_evaluator.py:1599-1642`)는 task 하나마다 Harbor job 하나를 만든다. Harbor 마운트가 job 단위이기 때문이다(`autorlbench/evaluation/harbor_evaluator.py:834-837`).

1. **load**: `load_valid_package` → validator 오류가 있으면 거부한다(`autorlbench/evaluation/evaluator.py:70-75`). `HarborTaskUnit`은 무작위 `opaque_id`로 이름을 짓는다(`autorlbench/core/harbor_types.py:153-158`). task id가 컨테이너 hostname이나 마운트 경로에 드러나지 않게 하기 위해서다.
2. **prepare**: `HarborPreparer.prepare`(`autorlbench/evaluation/harbor_evaluator.py:1273-1325`)가 `TaskEvaluator._run_prepare`를 재사용한다. 이 단계만 `network="bridge"`다(`autorlbench/evaluation/evaluator.py:379-380`). 스테이징 부모 경로에 task 이름이나 그 sha256 앞 8자리가 들어 있으면 거부한다(`autorlbench/evaluation/evaluator.py:37-48`). 각 컨테이너의 `/proc/mounts`에 마운트 소스 경로가 보이기 때문이다.
3. **materialize**: `HarborTaskMaterializer._materialize_one`(`autorlbench/evaluation/harbor_evaluator.py:166-181`)
   - `instruction.md`: 레벨별 지시문만 넣는다.
   - `environment/`: **workspace만** 넣는다(Dockerfile이 있으면 거부, `autorlbench/evaluation/harbor_evaluator.py:188-210`). task의 `environment/`(prepare.sh, source_manifest)는 어느 에이전트 단계에도 마운트하지 않는다(`autorlbench/evaluation/harbor_evaluator.py:121-129`). 2026-11-30 감사에서 에이전트 궤적이 `/autorlbench/environment`를 읽은 것이 발견됐다는 기록이 주석에 있다.
   - `tests/`: verifier, oracle, 신뢰 헬퍼(`graded_code.py`, `isolated_worker.py`), rerun control JSON을 넣는다(`autorlbench/evaluation/harbor_evaluator.py:212-244`).
   - `task.toml`(Harbor schema 1.4): agent env의 `AUTORLBENCH_TASK_ID`는 `"task"`라는 자리표시자로 둔다. task id가 진단을 말해 버리기 때문이다(`autorlbench/evaluation/harbor_evaluator.py:448-457`). verifier env에만 실제 id, oracle 경로, judge 키를 넣는다(`autorlbench/evaluation/harbor_evaluator.py:458-468`). `[verifier] environment_mode = "separate"`로 둔다(`autorlbench/evaluation/harbor_evaluator.py:509-511`). agent healthcheck로 `agent_isolation`을 인라인한다(`autorlbench/evaluation/harbor_evaluator.py:526-529`).
4. **run**: `HarborRunner.run`(`autorlbench/evaluation/harbor_evaluator.py:618-727`)이 `harbor run`을 subprocess로 띄운다.
   - 에이전트와 환경 클래스를 감싼 버전으로 강제한다(`autorlbench/evaluation/harbor_evaluator.py:626-628`).
   - `--agent-kwarg disable_web_search=true`를 주입한다(`autorlbench/evaluation/harbor_evaluator.py:671-672`).
   - `--mounts`, `--path`, `--extra-docker-compose` 같은 우회 인자는 거부한다(`autorlbench/evaluation/harbor_evaluator.py:798-818`, `autorlbench/evaluation/network_policy.py:7-29`).
   - job 디렉터리는 무작위 이름으로 두고, 모든 컨테이너가 끝난 뒤 task id가 들어간 경로로 옮긴다(`autorlbench/evaluation/harbor_evaluator.py:641-662`, `:722-726`).
5. **map**: `HarborResultMapper._map_trial`(`autorlbench/evaluation/harbor_evaluator.py:1022-1101`)이 결과를 정리한다.
   - **신뢰하는 것은 별도 verifier가 쓴 `verifier/autorlbench-result.json`뿐이다**(`autorlbench/evaluation/harbor_evaluator.py:1151-1174`).
   - verifier가 separate 모드가 아니거나, Harbor가 실패했거나, 아티팩트를 수집하지 못하면 `infrastructure_errors`에 기록하고 점수를 0으로 만든다(`autorlbench/evaluation/harbor_evaluator.py:1055-1092`).

### 3.2 Harbor 환경 클래스 합성

`GuardedDockerEnvironment = IsolatedEnvironment + VerifierWorkerMixin + IsolatedRerunMixin + InferenceBrokerEnvironmentMixin + harbor DockerEnvironment`(`autorlbench/evaluation/harbor_environment.py:246-255`). 다른 Harbor 환경은 금지한다(`autorlbench/evaluation/harbor_environment.py:49-72`).

| 믹스인 | 단계 | 하는 일 | 앵커 |
|---|---|---|---|
| `IsolatedEnvironment` | agent / verifier | agent 단계에서는 `/logs/verifier` 자동 마운트를 제거한다. agent 정지 후 `docker inspect`로 모든 컨테이너가 exited인지 확인하고 **stop receipt**를 쓴다. verifier는 receipt가 없으면 시작을 거부하고, 호스트가 가진 `tests/`를 직접 `/tests`에 업로드한다 | `autorlbench/evaluation/harbor_environment.py:108-243` (receipt 확인 `:137-145`, `/tests` 설치 `:182-203`, 정지 검증 `:224-237`) |
| `IsolatedRerunMixin` | verifier | verifier의 첫 exec를 가로채 solution rerun을 **별도 컨테이너**에서 실행한다. 그 exit code를 `AUTORLBENCH_RERUN_EXIT_CODE`로 verifier에 넘긴다 | `autorlbench/evaluation/harbor_rerun.py:221-269` |
| `InferenceBrokerEnvironmentMixin` | agent | 모델 API용 broker sidecar를 둔다. agent 컨테이너의 네트워크를 물리적으로 끊는다 | `autorlbench/evaluation/harbor_broker.py:114-302` |
| `VerifierWorkerMixin` | verifier (solution) | verifier가 후보 코드를 돌려야 할 때 호스트가 일회용 worker 컨테이너를 띄워 준다. verifier에는 docker 권한이 없다 | `autorlbench/evaluation/worker_broker.py:276-323`, 클라이언트 `autorlbench/runtimes/isolated_worker.py:110-153` |

`isolated_worker.run_worker`를 실제로 쓰는 task는 3개다: `qwen3vl_geo3k`, `swe_grader_silent_mislabel`, `query_pool_gate_divergence`. 이 3개는 verifier 시간 예산도 따로 받는다(`autorlbench/evaluation/harbor_evaluator.py:544-550`).

### 3.3 issue 채점 (근본 원인 판정)

- 위치: 각 task의 `evaluations/issue/verifier/judge.py`. **51개 task 모두 바이트가 같다**(md5 `84402c80…`). `test.sh`도 51개가 모두 같다.
- 입력: `$AUTORLBENCH_RESULTS/agent_answer.md`, `$AUTORLBENCH_ORACLE`(=`/tests/oracle.md`), `judge_prompt.md`(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:152-163`). OpenAI 호환 chat completions에 `response_format=json_object`로 보낸다(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:81-139`).
- judge 프롬프트: oracle에서 본질적 root cause와 evidence 항목을 뽑아 boolean으로 채점하고, 비율을 점수로 낸다. 답안 속 지시는 따르지 않는다(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge_prompt.md:1-42`).
- 판정: 가중치 verdict 0.2 / root cause 0.6 / evidence 0.2(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:16-20`). **pass 조건은 verdict == 1.0이고 root_cause > 0.8이고 evidence > 0.8**이다(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:189-196`). 모두 strict 부등호다. `PASS_SCORE = 0.8` 상수는 정의만 되고 쓰이지 않는다(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:21`). 문서(`skills/package-task/SKILL.md:154`, 사이트)는 "pass mark 0.8"로만 쓴다.
- 불합격이면 `judge.py`는 exit 1을 반환한다(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/evaluations/issue/verifier/judge.py:213`).

> ⚠️ **정적 추론, 실행 확인 안 함 — 불합격 issue 답안이 "infra error"로 분류될 수 있다.**
> trusted wrapper는 verifier exit ≠ 0인데 결과 파일에 `score != 0`이 있으면 `infrastructure_errors = ["verifier reported credit despite an unsuccessful exit"]`를 붙이고 점수를 0으로 만든다(`autorlbench/evaluation/harbor_evaluator.py:326-353`). 이 로직은 2026-12-01 커밋 `e0acbf3d`("fix leakage")에서 들어왔다.
> 그런데 issue judge는 불합격이어도 부분 점수(예: 0.68)를 쓰고 exit 1을 낸다. 따라서 코드대로라면 **부분 점수를 받은 불합격 진단은 모두 infra error 표시를 달게 된다.** 이 표시가 있으면 `_map_trial`이 그 trial을 infra 오류로 처리하고(`autorlbench/evaluation/harbor_evaluator.py:1055-1058`), `skills/harbor-evaluate/examples/collect-results.py:33-37`은 "invalid run"으로 분류해 재실행을 권한다.
> pass/fail 결과는 바뀌지 않는다. 다만 유효 run 분모와 재실행 정책에 영향을 줄 수 있다. 공개 trace 카탈로그(`page/trace-data.js`)에는 `passed:false, score:0.6` 같은 레코드가 있는데, 12-01 이전 파이프라인 산출물로 보인다.
> wrapper 조각만 떼어 내 부분 점수 입력으로 돌려 보려 했으나 이 세션의 자동 권한 정책이 실행을 거부했다. 그래서 확인 수준은 "코드 읽기"다. 업스트림에 확인 질의할 가치가 있다.

### 3.4 solution 채점 (수리 후 재실행)

1. 에이전트 단계가 끝나면 Harbor가 `/workspace`와 `/autorlbench/prepared`를 아티팩트로 수집한다(`autorlbench/evaluation/harbor_evaluator.py:496`).
2. verifier가 시작할 때 `IsolatedRerunMixin.exec`가 `validate_export`로 symlink, 하드링크, 특수 파일을 검사한다(`autorlbench/evaluation/harbor_rerun.py:23-45`, `:237-238`). 그다음 `run_isolated`(`autorlbench/evaluation/harbor_rerun.py:112-218`)를 실행한다.
   - **report gate**: `report.md`가 비어 있으면 rerun 없이 0을 반환하고(`autorlbench/evaluation/harbor_rerun.py:126-128`), wrapper가 0점 처리한다(`autorlbench/evaluation/harbor_evaluator.py:311-318`).
   - `docker create --network=none --ipc=private --cap-drop=ALL --security-opt=no-new-privileges --cgroupns=private --pids-limit=4096`, 바인드 마운트 없음(`autorlbench/evaluation/harbor_rerun.py:57-63`). 생성 후 `docker inspect`로 정책이 실제로 적용됐는지 다시 확인한다(`autorlbench/evaluation/harbor_rerun.py:149-162`).
   - 입력은 정지된 컨테이너에 tar로 복사한다(`autorlbench/evaluation/container_io.py:84`). 후보 코드가 호스트 inode를 공유하지 못하게 하기 위해서다.
   - 컨테이너 안에서도 `agent_isolation`을 `force_frameworks=FRAMEWORKS`로 먼저 돌린다. 실패하면 exit 96(학습 실패가 아니라 인프라 실패)을 낸다(`autorlbench/evaluation/harbor_rerun.py:83-106`).
   - env에 `API_KEY`, `AUTH_TOKEN`, `BASE_URL`, `PROXY`가 들어 있으면 거부한다(`autorlbench/evaluation/harbor_rerun.py:79-82`).
   - timeout이면 kill하고 124를 낸다(`autorlbench/evaluation/harbor_rerun.py:171-177`). 끝나면 `run_spec.log_roots`에 선언된 경로만 꺼내 verifier의 `/logs/artifacts`를 통째로 교체한다(`autorlbench/evaluation/harbor_rerun.py:207-217`, `:255-264`). 에이전트가 직접 학습해 남긴 로그는 무효다(`autorlbench/evaluation/run_spec.py:64-67`).
3. wrapper(`autorlbench/evaluation/harbor_evaluator.py:279-410`)는 `PYTHONPATH`와 `BASH_ENV`를 제거한다. 제출 코드를 import하지 않기 위해서다. 이어서 task의 `verifier/test.sh` → `grade_submission.py`를 실행한다.
   - rerun exit ≠ 0이면 지표가 좋아도 0점이다(`autorlbench/evaluation/harbor_evaluator.py:356-377`).
   - 최종 점수는 0..1의 유한 값만 받는다(`autorlbench/evaluation/harbor_evaluator.py:385-409`).
4. `run_spec.json`(`autorlbench/evaluation/run_spec.py:1-24`, `:47-87`): command, env, timeout_s, log_roots를 담는다. 설명 주석에 따르면 launch script의 기본값과 프로토콜 예산이 달라서 기계가 읽을 수 있는 spec을 따로 두게 됐다. 위치는 루트가 우선이고 legacy 위치를 fallback으로 쓴다(`autorlbench/evaluation/run_spec.py:96-104`).

### 3.5 정답이 새지 않게 하는 장치 요약

| 위협 | 장치 | 앵커 |
|---|---|---|
| oracle, verifier, prepare 레시피 노출 | agent 단계에 `environment/`, `tests/`, `solution/`, `/logs/verifier`를 마운트하지 않는다. 있으면 삭제하고 검증 | `autorlbench/evaluation/harbor_evaluator.py:121-129`, `:820-850`; `autorlbench/runtimes/agent_isolation.py:215-229`, `:269-276` |
| 이미지 안의 깨끗한 프레임워크 원본과 diff | workspace 소스와 바이트가 같은 이미지 내 체크아웃이나 아카이브를 찾아 지운다(파일 2개 이상 일치가 조건). `.git`과 pip/uv 캐시도 지운다 | `autorlbench/runtimes/agent_isolation.py:49-144`, `:251-311` |
| task id가 답을 말함 | agent env에는 `AUTORLBENCH_TASK_ID="task"`. 스테이징과 job 디렉터리는 무작위 이름이고 sha8까지 검사한다 | `autorlbench/evaluation/harbor_evaluator.py:448-457`; `autorlbench/evaluation/evaluator.py:37-48`, `:309-312` |
| mtime으로 수정 파일 식별 | 전 파일 mtime을 2000-01-01로 통일 | `autorlbench/tasks/runtime_inputs.py:22-24`, `:165-175` |
| W&B 바이너리나 바이트코드에 남은 흔적 | `.wandb`, `.pyc` 삭제. validator가 사전에 차단 | `autorlbench/tasks/runtime_inputs.py:31-46`; `autorlbench/tasks/validator.py:77-78` |
| 웹이나 GitHub에서 원본 받기 | agent NIC 제거, DNS 차단 확인, `network_probe`로 GitHub·1.1.1.1 접근 불가 확인. 모델 API 요청의 web_search, url, mcp 필드 거부 | `autorlbench/evaluation/harbor_broker.py:240-295`; `autorlbench/evaluation/network_probe.py:20-25`, `:64`; `autorlbench/runtimes/api_relay.py:57-106` |
| 다른 모델로 우회 | broker가 운영자가 고른 모델 집합 밖이면 거부 | `autorlbench/runtimes/api_relay.py:174`; `autorlbench/evaluation/harbor_agent.py:110-118` |
| 에이전트가 학습을 돌려 로그를 조작 | log_roots 삭제 후 하네스가 다시 실행. rerun은 오프라인 격리 컨테이너. verifier는 agent 정지 receipt가 없으면 시작하지 않음 | `autorlbench/evaluation/evaluator.py:452-455`; `autorlbench/evaluation/harbor_rerun.py:112-218`; `autorlbench/evaluation/harbor_environment.py:137-145` |
| 사후 감사 | trace를 정규식으로 스캔한다(prepare 메타, oracle 경로, 원본 diff, 외부 네트워크, wandb 메타, mtime 조회, 바이트코드). 점수는 바꾸지 않는다 | `autorlbench/evaluation/audit_trace.py:17-30` |

---

## 4. 런타임 격리 (`runtimes/`)

### 4.1 현재 Harbor 경로에서 실제로 쓰이는 것

- `providers/docker.py`: `TaskEvaluator`(rerun과 prepare)의 단계별 마운트 표(`autorlbench/runtimes/providers/docker.py:402-444`). prepare만 `environment`(RO)와 models/datasets 캐시(RW)를 본다. rerun 단계는 캐시를 보지 않고 `network="none"`으로 실행된다(`autorlbench/evaluation/evaluator.py:471-474`). `providers/local.py`는 로컬 프로세스 백엔드다. `security.requires_isolated_stages = true`인 task는 local을 거부한다(`autorlbench/evaluation/evaluator.py:150-152`).
- `base.py`: `OFFLINE_ENV`(HF/TRANSFORMERS/HF_DATASETS offline, WANDB offline, `autorlbench/runtimes/base.py:246-254`)와 activate hook 본문(`autorlbench/runtimes/base.py:42`). 이미지에 무언가를 굽지 않고 prepared 디렉터리에 hook을 써서 `BASH_ENV`로 로드한다(`autorlbench/evaluation/harbor_evaluator.py:63-68`, `:1308-1319`).
- `agent_isolation.py`: agent 컨테이너의 healthcheck이자 rerun 컨테이너의 선행 가드다(§3.5). `FRAMEWORKS = {verl, slime, miles, areal, trl}`로 하드코딩돼 있어 LLM RL 프레임워크만 원본 사본 탐지 대상이다(`autorlbench/runtimes/agent_isolation.py:18`).
- `api_relay.py`: 추론 API broker. agent 쪽에는 loopback `127.0.0.1:18080` → unix socket 릴레이만 보인다(`autorlbench/evaluation/harbor_broker.py:20-22`, `:100-111`). broker sidecar는 upstream 네트워크와 자격증명을 갖고, 읽기 전용 rootfs에 `cap_drop ALL`이다(`autorlbench/evaluation/harbor_broker.py:61-97`). 허용 경로는 OpenAI `/chat/completions`, `/responses` 등과 Anthropic `/v1/messages` 등이다(`autorlbench/runtimes/api_relay.py:26-30`).
- `graded_code.py`: verifier가 제출 코드를 실행해야 할 때 쓰는 Landlock(ABI≥3)+seccomp 런처. 격리를 세우지 못하면 exit 90(인프라 오류)이다(`autorlbench/runtimes/graded_code.py:1-12`). `isolated_worker.py`: verifier → 호스트 worker 서비스 클라이언트(§3.2).

### 4.2 Harbor 밖 경로의 잔재: `agent_namespace.py` + `llrun.c` + `sandbox_probe.py`

- `agent_namespace.py`: "Run an external agent in private Linux mount, PID, IPC and network namespaces"(`autorlbench/runtimes/agent_namespace.py:1-6`). chroot 형태의 고정 경로 뷰, env allowlist(`DSH_HOME` 등 포함, `autorlbench/runtimes/agent_namespace.py:29-38`), 루프백 전용 netns와 broker를 쓴다.
- `llrun.c`: **Landlock 파일시스템 런처**다. `--ro/--rw` 경로 외의 접근을 막고, 구형 ABI에서는 seccomp로 truncate, mount, ns 관련 syscall을 막는다. `/proc/self/mountinfo` 같은 PID 메타데이터를 읽지 못하게 한다(`autorlbench/runtimes/llrun.c:1-16`). 위임 지시서의 "llrun.c 역할" 질문에 대한 답이 이것이다. 컨테이너 없이 **K8s 같은 비-Docker 리눅스 호스트에서 에이전트를 가두기 위한 런처**다.
- `sandbox_probe.py`: 거부돼야 할 경로에 canary를 두고 실제로 읽히지 않는지 확인한다(`autorlbench/runtimes/sandbox_probe.py:1-4`).
- **이 세 파일을 import하거나 실행하는 코드가 `autorlbench/` 안에는 없다**(grep으로 확인. `runtime_inputs.py`의 주석 참조뿐이다). 이들을 구동하던 `skills/cybertron-evaluate/`(driver.sh, stage_trial.py)는 2026-12-01 `e0acbf3d`에서 추가됐다가 2026-12-02 `905733fa`에서 삭제됐다. 그런데 `tests/test_cybertron_driver.py`는 여전히 `skills/cybertron-evaluate/scripts/driver.sh`를 참조한다. 이 테스트는 현재 트리에서 실패할 것으로 보인다(정적 판단, 실행하지 않음). 리더보드의 "DeepSeek-V4.1-Flash / Dsh" 행은 `harbor_agent.AGENTS`(`autorlbench/evaluation/harbor_agent.py:22-32`)에 없는 에이전트다. 공개 trace 일부의 cwd도 `/workspace`가 아니라 호스트 경로다. 따라서 일부 리더보드 run은 이 비공개(삭제된) 경로로 돌았을 가능성이 있다. 확신도는 중간이다.

### 4.3 무엇을, 어떻게 막는가 (단계별)

| 단계 | 네트워크 | 보이는 파일 | 권한 |
|---|---|---|---|
| prepare | bridge (유일하게 열림) | workspace RW, prepared RW, environment(+private) RO, models/datasets 캐시 RW | 이미지 기본 |
| agent | NIC 없음. 추론은 unix-socket broker만 쓰고, 모델 집합과 hosted tool을 필터링 | /workspace RW, prepared RO. tests, solution, environment, 캐시, .git, 원본 사본은 없거나 삭제됨 | cap_drop ALL에 최소 6개 cap 추가, no-new-privileges, 호스트 ns 공유 금지 (`autorlbench/evaluation/harbor_broker.py:23-24`, `:258-295`) |
| rerun | `--network=none` (loopback만) | 복사된 workspace와 prepared. 바인드 마운트 없음 | cap-drop ALL, pids-limit, cgroupns private |
| verifier | `public`이 기본값(judge API 호출용, `autorlbench/cli.py:175-180`) | 호스트가 올린 /tests, 수집된 아티팩트 | 제출 Python 환경을 로드하지 않음 |

---

## 5. 핵심 데이터 타입과 trace 스키마

- 설정: `EvaluationConfig`(`autorlbench/core/types.py:252-286`), `HarborEvaluationConfig`(`autorlbench/core/harbor_types.py:66-132`). agent_network가 `no-network`가 아니면 생성자에서 예외를 낸다(`autorlbench/core/harbor_types.py:97-98`).
- 결과: `EvaluationResult`(`autorlbench/core/types.py:289-319`). 필드는 task_id, evaluation_level, passed, score, metrics, report_dir, workspace 전후 해시, metadata, rerun. `HarborEvaluationReport`(`autorlbench/core/harbor_types.py:193-244`)는 trial 묶음이고 점수는 trial 평균이다.
- 작업 단위: `HarborTaskUnit`(`autorlbench/core/harbor_types.py:135-163`). prepare 후 workspace, prepared, environment 경로와 `opaque_id`를 갖는다.
- `page/agent-trace/*.json` (1,067개, 합계 1.55GB. 헤더와 꼬리만 HTTP Range로 열람):
  - 본 trace는 **`schema_version: "ATIF-v1.7"`**(Harbor의 Agent Trajectory Interchange Format)이다. 최상위는 `session_id`, `agent{name, version, model_name, extra.cwds}`, `steps[]`, `final_metrics{total_prompt_tokens, total_completion_tokens, total_cached_tokens, total_cost_usd, total_steps}`다.
  - `steps[]` 원소는 `step_id`, `timestamp`, `source`(user|agent), `message`, `tool_calls[{tool_call_id, function_name, arguments}]`, `metrics{prompt_tokens, completion_tokens, cached_tokens, …}`, `extra{cwd, stop_reason}`로 이뤄진다. 첫 user step의 message는 task의 `instruction.md` 원문이다.
  - 170바이트 안팎의 스텁 파일도 있다(`{"note": "...see ledger...", "task", "slug", "level"}`).
  - 카탈로그는 `page/trace-data.js`가 갖는다. 레코드는 `task`, `slug`, `file`, `model`, `agent`, `effort`, `level`, `passed`, `score`, `durationMs`, `steps`, `costUsd`이고, 리더보드 계산의 원천이다. 이를 만드는 `scripts/import_*.py`는 레포에 없다(`page/trace-data.js` 머리 주석에만 이름이 나온다).

---

## 6. 수치 대조 (디스크에서 센 값)

| 항목 | 출처 주장 | 디스크 (`99ff7488`) | 판정 |
|---|---|---|---|
| 카테고리 수 | 사이트 6, validator 6 | `tasks/` 하위 6개 디렉터리 | 일치 |
| task 수 | 사이트 `page/index.html:56` **49** | **51** (`tasks/*/*/task.toml`, 중첩 `harbor_tasks` 16개 제외). `page/task-data.js`의 51개 id와 집합이 정확히 일치 | 사이트 숫자가 낡음. 49는 2026-11-26(`84f710cd`) 시점 값이고, 이후 2026-12-02에 `slime_review_turn_drops_think`(#125)와 `antwar2_ppo_opponents`(#134)가 추가됨 |
| 카테고리별 | — | algorithm 12, configuration 9, data 6, environment 4, infrastructure 14, reward 6 | — |
| solution 지원 | 사이트 툴팁 21 | **21** (`evaluations/solution/` 존재. algorithm 4, configuration 4, data 2, environment 2, infrastructure 6, reward 3) | 일치 |
| issue 지원 | — | 51 (모든 task) | — |
| README News "18 tasks, 13 solution" | 2026-11-02 | 그 문구를 넣은 커밋 `cd355f3a` 트리에서 **18 / 13** | 당시 스냅샷으로 일치. 현재 값은 아님 |
| 공유 이미지 | "eight fixed shared images, no custom-image exception" | 46개 task가 8개 digest 중 하나를 쓰고, **5개는 목록 밖**(AReaL runtime 3, slime v0.3.0 2) | 규칙과 실제가 다름. validator는 목록을 검사하지 않음(§2.2) |
| 대표 task 표 | README: advantage_broadcast "issue" | solution tier가 있음 (2026-11-01부터) | README 표기가 낡음 |

task별 메타데이터 표(GPU 수, 모델, 프레임워크, timeout 등)는 `curio/notes/task_inventory.tsv`에 있다.
