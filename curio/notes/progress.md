# curio 진행 메모 (재개용)
- 2026-12-03 clone: fork curieuxjy/AutoRLBench (upstream과 identical @99ff7488), partial clone blob:limit=1m + sparse(no-cone): page/agent-trace/ 및 1MB 초과 파일 274개(tasks 273, page 1) 제외. 브랜치 curio/code-notes.
- 수치: tasks/ 51개 (algorithm12 config9 data6 env4 infra14 reward6), solution 21, page/task-data.js 51 = disk, index.html 하드코딩 49(stale).
- 읽은 것: cli.py
- 읽은 것(2차): core/types, harbor_types, tasks/{loader,validator,runtime_inputs,staging}, evaluation/{evaluator,harbor_evaluator,harbor_environment,harbor_rerun,harbor_agent,harbor_broker,run_spec,network_policy}, runtimes/{agent_isolation,api_relay 일부}, top_p task issue verifier(judge.py 51개 task 동일 md5)
- 발견: (1) judge.py는 불합격 시 exit 1 → wrapper(harbor_evaluator.py:326-353)가 score≠0이면 "verifier reported credit despite an unsuccessful exit"를 infrastructure_errors로 기록 → collect-results.py가 invalid run으로 분류할 가능성(정적 추론, 시뮬레이션은 auto-mode가 거부해 미실행)
  (2) cybertron-evaluate skill(agent_namespace+llrun 경로) 12-01 추가, 12-02 삭제 → tests/test_cybertron_driver.py가 없는 driver.sh 참조
  (3) validate CLI는 run_spec.json을 검사하지 않음(load_run_spec은 rerun/materialize에서만)
- 2026-12-03 산출: CODE-NOTES.md, CONTRIBUTOR-ASSESSMENT.md, README.md, notes/task_inventory.tsv, notes/tools/verify_anchors.py(앵커 0 problems), notes/sparse-checkout.txt
- 시도했으나 거부됨: harbor_evaluator.py wrapper의 실패-verifier 파이썬 조각을 부분점수 입력으로 돌리는 시뮬레이션(자동 권한 정책 거부) → 정적 추론으로만 기록
