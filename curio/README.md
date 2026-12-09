# curio/ — AutoRLBench 구조 파악과 기여 가능성 정리

> 이 디렉터리만 우리 산출물이다. 레포의 나머지는 upstream [Thinking-Space/AutoRLBench](https://github.com/Thinking-Space/AutoRLBench)(Apache-2.0) `99ff7488`과 같고 수정하지 않았다. 이 fork를 upstream 기여용으로도 쓸 수 있도록 main은 건드리지 않고 `curio/code-notes` 브랜치에만 기록한다.

## 파악한 것
- **무엇인가**: task 하나는 실제로 망가진 RL 학습 run 하나다. 코딩 에이전트는 두 가지를 한다. issue는 근본 원인을 진단하는 것으로, LLM judge가 숨겨진 oracle과 비교해 채점한다. solution은 워크스페이스를 고치는 것이고, 하네스가 격리 컨테이너에서 다시 학습을 돌려 임계값으로 채점한다.
- **엔트리포인트**: `python3 -m autorlbench {validate, rerun, harbor-evaluate, harbor-shell}`. 점수는 `harbor-evaluate`에서만 나온다. 흐름은 prepare(네트워크가 열린 유일한 단계) → Harbor agent(NIC 없음, 추론 broker만 허용) → solution rerun(`--network=none`, 바인드 마운트 없음) → 별도 verifier 순서다.
- **코드 대부분은 정답 누출 방지 장치다.** task id 은닉, mtime을 2000-01-01로 통일, 이미지 안의 깨끗한 프레임워크 사본 삭제, oracle과 prepare 레시피를 마운트하지 않음, broker 모델 고정, agent 정지 receipt.
- **규모(디스크에서 센 값)**: task 51개(6개 카테고리), solution tier 21개. 사이트의 "49"는 2026-11-26 값이고, README News의 "18/13"은 2026-11-02 커밋 시점 값이다.

## 진행한 것
| 항목 | 내용 |
|---|---|
| 클론 | `--filter=blob:limit=1m` 부분 클론에 sparse-checkout을 더했다. 로컬 작업트리에서는 `page/agent-trace/`(1,067개, 1.55GB)와 1MB 초과 파일 274개(`tasks/` 273개, `page/` 1개)를 뺐다. fork라 원격 레포 용량은 그대로다 |
| 실행 | 없음. 학습, rerun, docker를 쓰지 않았다(이 머신에는 docker가 없다). stdlib 스크립트로 메타 집계와 앵커 검사만 했다 |
| 산출 | [CODE-NOTES.md](CODE-NOTES.md): 구조와 흐름, 파일:라인 앵커 187개 · [CONTRIBUTOR-ASSESSMENT.md](CONTRIBUTOR-ASSESSMENT.md): 기여 요건, 컴퓨트, 범위 판정 · [notes/task_inventory.tsv](notes/task_inventory.tsv): 51개 task의 GPU, 모델, timeout · [notes/tools/verify_anchors.py](notes/tools/verify_anchors.py): 앵커 검사기 · [CODE-GUIDE.html](CODE-GUIDE.html): 주장 vs 코드 매핑 덱 34장(자체포함 HTML, 로컬에서 브라우저로 열기. 원본 스펙 `code-guide.spec.json`, 생성기 `code-guide.gen.py`) |
| 원본 수정 | 없음 |

## 걸린 지점 (다음 사람 주의)
- **issue 불합격 답안이 infra error로 분류될 수 있다(정적 추론).** judge는 불합격이어도 부분 점수와 exit 1을 낸다. 2026-12-01에 들어온 wrapper는 이 조합을 "verifier reported credit despite an unsuccessful exit"로 표시한다(`autorlbench/evaluation/harbor_evaluator.py:326-353`). 그러면 결과 수집 스크립트가 해당 run을 invalid로 셀 수 있다. 실행 확인은 하지 않았다.
- `tests/test_cybertron_driver.py`는 12-02에 삭제된 `skills/cybertron-evaluate/`를 참조한다. `runtimes/agent_namespace.py`, `llrun.c`, `sandbox_probe.py`는 현재 하네스에서 호출되지 않는 잔재다.
- validator는 `run_spec.json`과 "8개 공유 이미지 목록"을 검사하지 않는다. 실제로 5개 task가 목록 밖 이미지를 쓴다.
- 기여 결론은 **조건부 가능**이다. docker를 설치해야 하고, 메인테이너의 "too simple" 반려(최근 실제 제출 28건 중 18건)를 넘어야 하며, 공저자 마감은 31 December다. robotics RL은 규칙상 받을 수 있지만 Isaac 계열은 공유 이미지 규칙 때문에 불가하다. MuJoCo나 CPU PPO는 가능하다.

## 더 보기
- [notes/progress.md](notes/progress.md): 작업 순서 기록
