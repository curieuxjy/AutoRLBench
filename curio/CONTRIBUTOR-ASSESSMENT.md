# AutoRLBench 기여 가능성 평가

> 기준: upstream `99ff7488`(2026-12-02), 사이트 `contribute.html`(2026-12-03 열람), upstream PR #89–#150 및 이슈 #132, #133의 메인테이너 답변.
> 분석만 했다. 학습, rerun, 이미지 pull은 하지 않았다. 컴퓨트 추정 가운데 "추정"이라고 표시한 값은 측정값이 아니다.

## 결론

**조건부로 가능하다.** 규칙상 막힌 곳은 없다. 실제로 막는 요인은 세 가지다.
(1) 이 머신에 docker가 없어서 필수 관문인 `autorlbench rerun` 시작 증거를 만들 수 없다.
(2) 메인테이너가 "frontier agent에게 너무 쉽다"는 이유로 대부분의 제출을 반려한다.
(3) 공저자 마감(31 December)까지 약 4주다.

robotics RL은 규칙상 받을 수 있고 비-LLM 선례(게임 PPO)도 하나 있다. 다만 Isaac 계열 시뮬레이터는 공유 이미지 규칙과 맞지 않는다. 현실적인 첫 기여는 **MuJoCo/Gymnasium 기반 CPU PPO task** 또는 **0.5B급 verl GRPO 1-GPU task**이고, 두 경우 모두 "조용하고 grep 한 번으로 드러나지 않는 결함"이어야 한다.

---

## 1. 기여 단위와 요건

| 항목 | 요건 | 근거 |
|---|---|---|
| 기여 단위 | **실제 RL 학습 run 1개 = task 1개.** 결함이 있는 run은 필수이고, 고친 run은 선택이다(있으면 solution tier 후보) | `CONTRIBUTING.md:3-15`, `CONTRIBUTING.md:39-41` |
| 원재료 형식 | `buggy_workspace/`(코드 + 그 run의 산출물), `fixed_workspace/`(선택, 수정분만 달라야 함), `README.md`(결함, diff 형태의 수정, 양쪽 결과, 그럴듯하지만 틀린 진단 목록, 시드 수) | `CONTRIBUTING.md:10-37` |
| run 산출물 | stdout/stderr 전체, offline W&B 디렉터리(`run-*.wandb` 포함), 스텝별 메트릭 파일 전부, rollout 샘플 몇 개. **held-out 평가 증거**도 필요 | `CONTRIBUTING.md:22-25`, `skills/validate-task/SKILL.md:116-138` |
| 실행 환경 | 결함 run은 **8개 공유 이미지 중 하나 안에서** 실제로 돌려야 한다. 부족한 의존성은 `prepare.sh`로 덧붙이고, 커스텀 이미지 예외는 없다 | `CONTRIBUTING.md:26-31`, `ENVIRONMENTS.md:3-7`, `ENVIRONMENTS.md:71-74` |
| 자산 | 가중치, 체크포인트, 대형 데이터는 넣지 않는다. `prepare.sh`가 고정된 revision, sha256, size로 받아 온다. **비공개 모델이나 데이터는 사실상 불가** | `CONTRIBUTING.md:35-37`, `skills/validate-task/SKILL.md:140-152` |
| 완전한 실험 | 고립된 헬퍼 몇 개가 아니라 초기화, rollout, reward, 최적화, 평가를 모두 갖춘 학습 루프여야 한다. 결함을 빼도 돌아가는 baseline이어야 한다 | `skills/validate-task/SKILL.md:96-114` |
| 원인 수준 | root cause는 코드, 설정, 데이터 처리, reward 로직에서만 나온다. 로그나 W&B 차이는 원인이 될 수 없다. 반증 가능해야 하고 학습 루프 안에서 효과가 관측돼야 한다 | `skills/package-task/SKILL.md:85-86`, `skills/build-task/reference.md:6-18` |
| 결함 출처 | 회고형(양쪽 run 보유)과 **주입형(B2-injected) 모두 허용**된다. 단 시뮬레이터가 지어낸 가짜 로그는 반려된다(#105: "evidence is simulator-synthesized … We require tasks built from real RL training runs") | `skills/build-task/SKILL.md:44-56`, upstream PR #105 코멘트 |
| solution tier | 대조 arm이 깨끗하고, 임계값이 양쪽 arm을 여유 있게 가르며, **어떤 올바른 수리든 그 결과에 도달**할 때만 만든다. 그 외에는 issue-only | `skills/package-task/SKILL.md:98-113`, `skills/package-task/SKILL.md:158-164` |

## 2. 검증 절차

### 2.1 `python3 -m autorlbench validate` (기계 검사)

오류는 모두 BLOCKER다(`skills/validate-task/SKILL.md:27-35`).

- 디렉터리: `task.toml`, `workspace/`, `evaluations/{issue|solution}/{instruction.md, oracle(.md|/), verifier/test.sh}` (`autorlbench/tasks/validator.py:32-51`, `autorlbench/tasks/validator.py:92-119`)
- 누출 가드: workspace와 environment 안의 `.git`, `.wandb`, `.pyc`, 저자 메타 파일명(`oracle.md`, `fix.diff`, `grader_spec.json` …), 트리 밖을 가리키는 symlink, `environment/private`, **`prepare.sh` 주석의 task id** (`autorlbench/tasks/validator.py:54-89`, `autorlbench/tasks/runtime_inputs.py:12-19`)
- 메타 필수 11필드(`autorlbench/tasks/validator.py:131-146`). `type`은 6개 중 하나(`autorlbench/tasks/validator.py:22-29`), `domain`은 자유 문자열(`autorlbench/tasks/validator.py:18-21`)
- `training.script`는 workspace 안에 실제로 있어야 함(`autorlbench/tasks/validator.py:237-314`)
- `environment.image`는 **digest 고정**(`autorlbench/tasks/validator.py:347-353`). `AUTORLBENCH_*` env 금지(`autorlbench/tasks/validator.py:377-383`)
- 검사하지 **않는** 것: `run_spec.json`(rerun 시점에 `autorlbench/evaluation/run_spec.py:90-155`가 검사), 이미지가 8개 목록 안에 있는지(`autorlbench/core/types.py:140-142`)

### 2.2 `python3 -m autorlbench rerun` (시작 증거)

- docker로 공유 이미지를 받아 prepare와 rerun 컨테이너를 띄운다. 끝까지 돌릴 필요는 없고, **학습 스텝 2개 이상**이 `rerun.log`에 찍히면 된다(`CONTRIBUTING.md:117-134`, `skills/validate-task/SKILL.md:48-69`).
- 증거가 없으면 **BLOCKER**다. "내 머신에서는 됐다"는 인정되지 않는다(`skills/validate-task/SKILL.md:68-69`).
- `requires_isolated_stages = true` task는 local backend를 쓸 수 없다(`autorlbench/evaluation/evaluator.py:150-152`).

### 2.3 `validate-task` 리뷰 (에이전트 리뷰)

7개 체크리스트: 패키지와 메타, 완전한 RL 실험, 결함 run 증거, 자산과 재현성, rerun 시작 증거, root cause와 issue tier의 누출 점검, verifier와 점수, 라이선스·개인정보·위생(`skills/validate-task/SKILL.md:74-230`). 판정이 `READY`여야 PR을 올릴 수 있다(`skills/package-task/SKILL.md:139-143`).

### 2.4 메인테이너 리뷰 (실질 관문)

upstream PR #89–#145 가운데 닫힌 PR의 마지막 메인테이너 코멘트를 분류했다(`gh pr list`). 한 사람이 올린 일괄 스팸성 제출 #105–#123(19건)은 제외했다.

- **병합 10건**: #91, #92, #96, #98, #99, #101, #102, #103, #125, #134
- **"too simple / too obvious for frontier agents"로 반려 18건**: #90, #93, #95, #100, #104, #124, #126–#130, #135, #137–#140, #143, #145
- 반려 사유의 공통 패턴: 로그가 smoking gun을 매 스텝 찍는다. 메트릭 키 이름이 이상 상태를 그대로 말한다. docstring이 결함을 설명한다. step 0부터 전면 실패한다. 수정이 한 줄 설정 변경이다. "All agents we tested identified the root cause."
- 메인테이너가 원하는 것(#89): "no explicit error, symptoms far from the cause, a fix that takes real engineering rather than a one-line config change".
- 메인테이너는 frontier agent로 직접 돌려 보고 판정한다. **난이도가 가장 큰 관문이다.**

## 3. 공저자 조건, 일정, 라이선스

| 항목 | 내용 | 근거 |
|---|---|---|
| 공저자 | "Two valid tasks with the full workspace make you a co-author." 아이디어만 내면 acknowledgements에 이름이 실린다 | `page/contribute.html`(사이트 동일), `README.md` Contributing 절 |
| 일정 | 상시 리뷰 → **31 December: Co-author** → Early 2027: 논문과 최종 리더보드 발표 | 사이트 contribute 타임라인 |
| 남은 기간 | 2026-12-03 기준 **약 4주** | — |
| 라이선스 | 레포는 Apache-2.0. **workspace는 upstream 코드의 라이선스를 따른다.** `task.toml`의 `license` 필드는 필수이고 upstream과 호환돼야 한다 | `README.md` License 절, `skills/validate-task/SKILL.md:221-230` |
| 데이터 공개 | 모든 자산은 `prepare.sh`가 공개 출처에서 고정 revision, sha256으로 받을 수 있어야 한다. 개인정보나 금지 콘텐츠는 넣을 수 없다 | `skills/validate-task/SKILL.md:140-152`, `:221-230` |
| PR 형식 | 제목 `[New Task] …`. `package-task`가 만든 PR 본문을 붙이고, 표에 Run time과 Resources(GPU 수, 모델, VRAM)를 적는다. 피드백만 원하면 `[Proposal]` | `.github/PULL_REQUEST_TEMPLATE.md:1-24` |

## 4. 필요 컴퓨트: 기존 task의 실제 규모

51개 task의 `task.toml` gpus 분포: **0 GPU 8개, 1 GPU 17개, 2 GPU 8개, 4 GPU 4개, 8 GPU 11개, 미기재 3개.** 표 전체는 `curio/notes/task_inventory.tsv`에 있다. 각 task README의 Run time과 Resources 행에서 뽑은 가장 작은 규모는 다음과 같다.

| 규모 | task | 기록 하드웨어 / 시간 |
|---|---|---|
| CPU 전용 | `data/antwar2_ppo_opponents` (게임, PyTorch PPO) | x86 CPU 1스레드, 0 GPU, 33분 |
| CPU 전용 | `data/query_pool_gate_divergence`, `environment/swe_grader_silent_mislabel` | 파이프라인 산출물 채점, 수 초에서 수 분 |
| 1 GPU, 0.5B | `infrastructure/verl_fsdp_{bf16_master_weights, microbatch_grad_reset}`, `verl_agent_loop_response_position_restart` | **1×A100 40GB, 약 34분** |
| 1 GPU, 0.5B | `configuration/verl_grpo_rollout_top_p_off_policy`, `verl_grpo_adamw_eps_too_large` | 1×RTX PRO 6000 96GB, arm당 약 1시간. **호스트 RSS 최대 25GB**(`tasks/configuration/verl_grpo_rollout_top_p_off_policy/environment/prepare.sh:16-18`) |
| 1 GPU, 0.5B | `algorithm/trl_dapo_accumulation_normalization` (TRL) | 1 GPU, 약 7분 |
| 2 GPU 이상 | 대부분의 1.5B–4B, MoE, VL, agentic task | 2×H100부터 16×H800까지, 수십 분에서 60시간 |

### 이 머신(RTX 5090 32GB 1장, RAM 30GB, i9-14900K, docker 없음)으로 가능한 범위

| 유형 | 판정 | 이유 |
|---|---|---|
| CPU 전용 RL (게임, MuJoCo 상태 기반 제어, 작은 MLP/CNN PPO) | **가능** | antwar2라는 선례가 있다. gpus=0이면 이미지의 CUDA 버전과 무관하다. i9 24코어면 벡터 환경 PPO를 arm당 수십 분 단위로 돌릴 수 있을 것으로 추정 |
| 0.5B급 LLM GRPO, verl/TRL, 1 GPU | **조건부** | 같은 규모가 A100 40GB에서 기록됐다. 32GB면 vLLM `gpu_memory_utilization`을 조정해야 할 것으로 추정. 호스트 RAM이 문제다. 기록 run의 최대 RSS가 25GB였는데 이 머신은 30GB이고 평소에도 다른 작업이 메모리를 쓴다 |
| 1.5B 이상 LLM, 다중 GPU, MoE, VL, agentic(SWE 샌드박스) | **불가** | GPU 수, VRAM, 시간 모두 맞지 않는다 |
| VLA RL post-training (OpenVLA 7B, SimpleVLA-RL류) | **불가** | 7B VLA RL은 일반적으로 다중 80GB GPU가 필요하다. 소형 VLA로 줄이면 가능성은 있지만 4주 안에 하기에는 위험이 크다 |
| Isaac Lab / Isaac Gym 기반 로봇 RL | **불가(규칙상)** | 8개 공유 이미지에 Isaac Sim이 없다. Isaac Sim은 수 GB의 Kit 런타임이 필요하고, Isaac Gym은 Python ≤3.8을 요구하는데 이미지는 py3.10과 3.12다. ENVIRONMENTS는 "If no shared image can support the experiment even with prepare.sh, the run cannot be contributed"라고 명시한다(`ENVIRONMENTS.md:71-74`). `prepare.sh`로 덧붙이는 방식은 "pure-Python layers"를 전제로 한다(`ENVIRONMENTS.md:60-66`) |

**GPU 아키텍처 제약 (정적 판단):** RTX 5090(Blackwell, sm_120)은 CUDA 12.8 이상과 torch 2.7 이상이 필요하다. 8개 이미지 가운데 GPU task에 쓸 수 있는 것은 cu128/cu129/cu130 계열 5개다(`ENVIRONMENTS.md:26-30`). cu124/cu121 계열 3개(`ENVIRONMENTS.md:31-33`)는 GPU로 쓸 수 없고 CPU task에만 쓸 수 있다. cu130 이미지는 드라이버 ≥580이 필요하다(#132 메인테이너 답변). 이 머신은 이 조건을 충족한다.

**인프라 선결 조건:**
1. **docker와 NVIDIA Container Toolkit 설치.** sudo가 필요하므로 사용자가 결정해야 한다. 없으면 `rerun` 시작 증거를 만들 수 없어 BLOCKER다. 이슈 #132에서 메인테이너는 "패키지 버전을 이미지와 맞춘 venv에서 run을 기록해도 된다"고 답했다. 그러니 run 자체는 docker 없이 기록할 수 있지만, 시작 증거는 여전히 docker가 필요하다.
2. **디스크.** 현재 루트 파티션 여유는 약 45GB(사용률 98%)다. 공유 이미지 1개는 수십 GB로 추정되고(미측정), 여기에 모델 캐시와 run 산출물이 더해진다. 정리가 먼저다.

## 5. 범위 판정: LLM RL 전용인가

| 근거 | 방향 |
|---|---|
| validator: `type`은 RL 파이프라인 위치 기준 6분류(algorithm, configuration, reward, data, environment, infrastructure)이고 LLM에 특화된 분류가 아니다. `domain`은 자유 문자열이며 "benchmark keeps adding new scenarios"라고 적혀 있다(`autorlbench/tasks/validator.py:18-29`) | 열려 있음 |
| **선례**: `tasks/data/antwar2_ppo_opponents`는 domain "Games", 모델 "AntWar2 convolutional actor-critic", framework "PyTorch" PPO, gpus 0이다. 2026-12-02에 병합됐다(PR #134) (`tasks/data/antwar2_ppo_opponents/task.toml:1-24`) | 비-LLM RL을 받음 |
| 메인테이너(#133, AntWar2 아이디어 이슈): 열린 성능 개선 과제는 범위 밖이다. 하지만 "If you run into a concrete training defect, especially one specific to this game setting (… action space, credit assignment across long … episodes, reward shaping …), that would make an excellent task" | 비-LLM RL의 **구체적 결함**이면 환영 |
| 사이트와 문서에는 robot, Isaac, MuJoCo, locomotion이라는 단어가 한 번도 나오지 않는다(README, CONTRIBUTING, ENVIRONMENTS, 사이트 HTML, skills를 grep함) | 명시적 언급 없음 |
| 사실상 LLM 중심: 8개 이미지가 모두 LLM RL 스택(verl, slime, miles, vLLM)이다. issue와 solution 지시문의 문구는 "post-trained", "rollout, truncation"이다. 에이전트 격리의 원본 사본 탐지는 `FRAMEWORKS = {verl, slime, miles, areal, trl}`로 하드코딩돼 있다(`autorlbench/runtimes/agent_isolation.py:18`). 51개 중 50개가 LLM 또는 VLM이다 | 실무상 LLM 편향 |

**판정:** 이 벤치마크는 **LLM RL 전용이 아니다.** robotics RL을 막는 규칙은 없고 비-LLM 선례도 1건 있다. 다만 robotics task는 아직 하나도 없다. 기여한다면 공유 이미지 안에서 `prepare.sh`로 설치할 수 있는 시뮬레이터(MuJoCo, Gymnasium, Brax/MJX류)여야 한다. 확신도는 중간이다. 범위에 대한 공식 문구가 없으므로 착수 전에 `[Proposal]`로 확인하는 편이 안전하다.

## 6. 사용자 연구 축에서 나올 수 있는 후보 실패 유형

메인테이너가 반려한 패턴("한 번 grep하면 끝")을 피해야 한다. 아래 후보는 모두 **조용하고(에러 없음), 증상이 원인에서 멀리 떨어진** 결함으로 골랐다. 실현 가능성은 이 머신 기준이다.

1. **벡터 환경 autoreset 의미 변화로 리셋 전이를 학습** (MuJoCo/Gymnasium PPO, CPU, **가능**)
   Gymnasium 1.x의 기본 autoreset(next-step)에서는 종료 다음 스텝이 "리셋 스텝"이다. 0.29식으로 쓴 rollout 수집과 GAE 코드는 종료 관측 → 리셋 관측 전이(행동은 무시됨)를 정상 전이로 학습하고 advantage를 오염시킨다. 학습 보상은 오르지만 held-out 성공률과 에피소드 길이 분포가 대조 arm보다 나빠진다. 수정은 autoreset 모드에 맞게 mask와 bootstrap 처리를 바꾸는 것이다. 기록, 대조, 재실행 모두 CPU로 할 수 있다.
2. **time-limit truncation과 terminal을 섞은 bootstrap** (dexterous 또는 locomotion PPO, CPU 또는 1 GPU, **가능하지만 난이도 주의**)
   `done = terminated | truncated`로 묶어 truncation에서도 value bootstrap을 끊는다. 결과로 긴 수평선 작업(in-hand 회전 유지 등)에서 value가 과소평가된다. 고전적인 결함이라 frontier agent가 알 가능성이 높다. 코드 경로를 여러 파일에 나눈 래퍼 안에 두는 식으로 "묻어야" 한다. 사용자의 MoDeSuite 교훈(Isaac Lab `_get_dones` 반환 순서 문제)을 MuJoCo로 이식한 변형이다.
3. **Δ 관측(현재 − 직전)이 항상 0** (조작 PPO, CPU 또는 1 GPU, **가능**)
   `prev_x` 갱신이 관측 계산보다 먼저 일어나 속도 성분 관측이 0이 된다. 정책은 위치만 보고도 어느 정도 학습되므로 조용히 성능 상한이 낮아진다. 증거는 관측 통계 덤프(분산 0인 채널), 대조 arm 대비 성공률, rollout 샘플이다. 사용자의 Pixel2Catch 정적 점검 교훈과 같은 유형이다.
4. **VLA RL에서 action-chunk 단위 log-prob와 마스크 불일치** (SimpleVLA-RL류, verl 기반, **이 머신에서는 불가**)
   rollout은 chunk 단위로 샘플링하는데 학습은 토큰 단위 ratio에 패딩 토큰까지 포함해 계산한다. verl 이미지와 잘 맞고 메인테이너의 관심 영역(verl)에 정확히 들어가지만 7B VLA와 다중 GPU가 필요하다. 외부 컴퓨트가 있을 때의 후보로만 둔다.

Isaac Lab이나 Isaac Gym에서 실제로 겪은 실패는 그대로 낼 수 없다(§4). MuJoCo로 이식해 같은 메커니즘을 재현하면 "B2-injected"로 낼 수 있다. 이 경우 실제 학습 run 산출물은 반드시 있어야 한다(#105 반려 사유).

## 7. 첫 기여까지의 단계

1. **(사용자 결정)** docker와 NVIDIA Container Toolkit 설치, 디스크 확보(목표 여유 ≥100GB, 추정).
2. **후보 하나를 골라 `[Proposal]` PR이나 이슈로 범위와 난이도를 먼저 묻는다.** 비용이 거의 없고, #89와 #133에서 메인테이너가 구체적으로 답했다. "robotics(MuJoCo) PPO의 구체적 결함을 받는가"를 함께 확인한다.
3. upstream 최신 main을 받아 **fork의 main에서 브랜치를 새로 딴다.** 이 `curio/` 브랜치는 기여 PR에 섞지 않는다.
4. `skills/build-task`로 진행한다: SPEC(결함 주장 × 설정 × 증거) → `prepare.sh` → 디버그 루프 → 사전 실험 관문(전체 예산의 약 10%) → arm 순수성 `diff -rq` → 결함 arm과 수정 arm 본 실행(`skills/build-task/SKILL.md:136-167`). CPU task라면 gpus=0으로 둔다.
5. `skills/package-task`로 `tasks/<type>/<id>/`를 만들고 `validate` 오류를 0으로 맞춘다.
6. `python3 -m autorlbench rerun tasks/<type>/<id>`로 2스텝 이상 시작 증거를 남긴다.
7. `skills/validate-task`의 판정이 `READY`가 될 때까지 고친다. 특히 "frontier agent가 grep 한 번에 찾는가"를 스스로 시험한다(예: 우리 쪽 에이전트에게 issue 지시문만 주고 진단시켜 본다).
8. `[New Task]` PR을 올린다. 2개가 valid로 병합되면 공저자 조건을 충족한다. 마감은 31 December.

**일정 판단:** 4주 안에 2개를 병합시키려면 1번(인프라)을 이번 주 안에 끝내야 한다. 후보 1과 3(CPU, MuJoCo)을 병렬로 진행하는 것이 가장 현실적이다. 반려율을 생각하면 3–4개를 준비해야 2개가 통과할 가능성이 있다(추정).
