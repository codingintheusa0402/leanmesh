# LeanMesh

Claude Code 세션이 비싸지기 전에 새 세션으로 인계하고, 새 세션이 퀴즈를 통과했을 때만 전환합니다. 하드 토큰 상한, 모델 라우팅, 스크립트 게이트도 제공합니다.

English: [README.md](README.md) · 웹사이트: <https://codingintheusa0402.github.io/leanmesh/>

모듈 24개짜리 테스트 작업에서, 스스로 리프레시한 LeanMesh 세션은 기본 Claude Code와 점수가 같았고(검사 104개 중 104개 통과)
읽은 캐시 토큰이 38~39% 적었습니다. 비용은 줄지 않았습니다. 리프레시한 실행 3회는 $2.35, $2.67, $3.45였고 기본 실행 2회는
$2.62와 $3.14였습니다. 실행 6회 기준으로 절감은 확인되지 않았습니다([LONG.md](docs/benchmarks/LONG.md)).

**LeanMesh의 원본인 비공개 환경에서 측정한**(LeanMesh 자체로 측정한 것이 아닙니다) 세션 리프레시 189건에서, 컨텍스트가
300K 토큰을 넘던 세션은 중앙값 401,095 토큰에서 164,802 토큰으로 돌아왔습니다(−59%). 이는 컨텍스트 크기이며 비용이
아닙니다. 처리 토큰 기준으로는 중앙값 8.2턴 만에 리프레시 분량을 회수했습니다([history/README.md](docs/benchmarks/history/README.md)).
짧은 단일 작업에서는 절감 효과가 거의 없습니다. 기본 Claude Code보다 처리 토큰은 7.3% 적었지만 비용은 3.7% 높았습니다
([summary.md](docs/benchmarks/summary.md)).

![터미널 녹화: 원본 비공개 환경의 세션 리프레시 189건의 리프레시 전후 컨텍스트 중앙값, 그리고 토큰 상한에서 중단되는 롤 호출](docs/assets/hero.gif)

*왼쪽: 공개된 CSV로 `refresh_bars.py`를 실행해 세션 리프레시 189건의 컨텍스트 크기 중앙값을 그린 화면(LeanMesh가 아니라 원본 비공개 환경에서 측정, 비용이 아닌 컨텍스트 크기). 오른쪽: 오프라인 `log-triage` 예제(스텁 `claude` 사용)에서 롤 호출이 토큰 상한에 걸려 exit code 3으로 중단되는 화면.*

## 자동 리프레시

프로젝트별로 직접 켭니다. tmux 안에서만 동작합니다.

```sh
leanmesh auto on      # 끄기: leanmesh auto off
leanmesh auto status  # 여기서 켜져 있는지와 적용 중인 상한
```

`session_context_cap`을 넘긴 상태로 턴이 끝나면 기존 세션이 핸드오프를 쓰고, 새 tmux 창에서 새 세션이 시작되어
그 내용에 대한 퀴즈를 풉니다. 통과한 경우에만 화면이 새 세션으로 넘어갑니다. 기존 세션은 닫지 않습니다.

- 턴 도중, 입력창에 보내지 않은 글이 있을 때, 백그라운드 작업이나 예약된 깨우기가 있을 때는 동작하지 않습니다.
- 신뢰·권한 질문에 대신 답하지 않습니다. 어느 단계가 그 질문에서 멈추면 포기하고 알려 줍니다.
- 실패하면 기존 세션을 그대로 씁니다. 30분 뒤에야 다시 시도하고, 3번 실패하면 멈춥니다.
- `auto on`은 `.claude/settings.local.json`에 Stop 훅과 권한 규칙 하나(`.leanmesh/handoffs/` 아래 편집)를 추가하며,
  `auto off`와 `uninstall`이 제거합니다.
- 리프레시한 실행 3회를 측정했습니다([LONG.md](docs/benchmarks/LONG.md)). 점수는 같았고 읽은 캐시 토큰은 38~39% 적었지만,
  비용은 낮아지지 않았습니다(기본 실행 2회 $2.62, $3.14 대비 $2.35, $2.67, $3.45).
- 앞선 실행 1회에서는 퀴즈가 리프레시를 막았습니다. 채점 오류였고, 핸드오프가 사실 하나를 빠뜨리던 문제와 함께 1.1.1에서
  고쳤습니다([원인 설명](docs/benchmarks/quiz-diagnosis/README.md)). 이제 오답 판정은 `quiz_review_model`이 한 번 더
  확인하며, 핸드오프 옆의 `quiz.json`에서 질문, 답, 채점을 볼 수 있습니다.
- 상한은 새 세션이 이미 차지하는 크기보다 충분히 높게 설정하십시오. 새 세션이 첫 턴 직후 이미 상한을 넘으면 다시
  리프레시하지 않고, 상한을 올리라고 알려 줍니다.
- tmux 밖에서는 아무것도 하지 않으며, 턴이 상한을 넘긴 채 처음 끝날 때 세션마다 한 번 그 사실을 알려 줍니다. `auto on`을 실행할 때 이미 열려 있던
  세션은 다시 시작해야 훅이 적용됩니다.
- 설정 키: `auto_backoff_minutes`(30), `auto_max_failures`(3), `auto_step_timeout`(핸드오프, 로딩, 퀴즈 각 단계에
  600초), `auto_claude_args`(새 `claude`에 넘길 추가 인자). 새 세션은 기존 세션의 모델과 권한 모드를 그대로 씁니다.

## 데이터가 말하는 것

- **리프레시는 큰 컨텍스트에서만 이득입니다.** 원본 비공개 환경(LeanMesh 자체가 아님)의 세션 리프레시 189건에서, 300K 토큰을 넘던 세션의 컨텍스트는
  중앙값 401,095에서 164,802 토큰으로 줄었고(−59%, 비용이 아닌 크기), 처리 토큰 기준 중앙값 8.2턴 만에 리프레시 분량을 회수했습니다. 200K~300K
  구간의 손익분기 중앙값은 19.9턴이었습니다. 100K 미만에서는 리프레시 7건 중 7건이 컨텍스트를 오히려 키웠습니다
  ([history/README.md](docs/benchmarks/history/README.md)).
- **긴 세션, LeanMesh가 리프레시: 컨텍스트는 작아지고 점수는 같았지만 비용은 낮아지지 않았습니다.** 리프레시한 실행 3회는
  $2.35, $2.67, $3.45였고 기본 실행 2회는 $2.62, $3.14였습니다. 읽은 캐시 토큰은 38~39% 적었습니다. 토큰이 거의 같은
  기본 실행 2회의 비용도 20% 차이 납니다([LONG.md](docs/benchmarks/LONG.md)).
- **짧은 작업: 얻을 것이 거의 없습니다.** 작은 벤치마크 작업 5개(같은 모델, 같은 프롬프트, 20회 실행)에서 LeanMesh는
  기본 Claude Code보다 처리 토큰이 7.3% 적었지만 비용은 3.7% 더 들었고, 5개 중 2개 작업은 손해였습니다
  ([summary.md](docs/benchmarks/summary.md)).
- **실제 사용 기록, 사용자 1명: 결과는 엇갈리고 인과관계도 아닙니다.** 응답당 컨텍스트는 30%, 프롬프트당 전체 토큰은
  20% 줄었지만, 프롬프트당 새(캐시되지 않은) 토큰은 38% 늘었습니다([before_after.md](docs/benchmarks/history/before_after.md)).
  같은 기간에 작업량이 크게 늘었고, 감소는 첫 규칙이 적용되기 전부터 시작됐습니다.

길거나 여러 날 이어지는 세션, 동시에 여러 세션, 또는 하드 예산이 필요한 자동화를 운영한다면 설치하십시오.
주로 짧은 일회성 작업만 한다면 설치하지 마십시오. 그런 경우 기본 Claude Code가 이미 가볍습니다.

## 설치

명령 하나로 설치합니다(macOS 또는 Linux). 저장소를 클론하고, `leanmesh` 명령을 `~/.local/bin`에 링크한 뒤,
실행한 디렉터리에서 `leanmesh init --project`를 실행합니다.

```sh
curl -fsSL https://raw.githubusercontent.com/codingintheusa0402/leanmesh/main/install/install.sh | sh
```

설치 스크립트 옵션: `--user`(프로젝트 대신 `~/.claude`에 설치), `--no-init`, `--dry-run`, `--uninstall`.

Claude Code 플러그인으로 설치할 수도 있습니다(`leanmesh` 스킬이 추가됩니다. 명령과 `init`은 여전히 설치 스크립트로 받습니다).

```sh
claude plugin marketplace add https://github.com/codingintheusa0402/leanmesh
claude plugin install leanmesh@leanmesh
```

`leanmesh init --project`가 쓰는 내용입니다(먼저 `leanmesh init --project --dry-run`으로 확인할 수 있습니다).

- `CLAUDE.md`의 마커 사이에 토큰 다이어트 규칙 블록
- `.claude/agents/`에 워커 에이전트 3개(`worker-haiku`, `worker-sonnet`, `worker-opus`)
- `.claude/skills/leanmesh/`에 `leanmesh` 스킬
- `.leanmesh/config.json`에 시작용 설정
- 모든 변경을 기록하는 설치 매니페스트 `.leanmesh/install-manifest.json`

선택 사항: `--with-tmux-guard`, `--with-statusline`. `leanmesh uninstall`은 매니페스트에 기록된 내용을 정확히 되돌립니다.

요구 사항: Python 3.9+(표준 라이브러리만 사용)와 `claude` CLI. 설치 스크립트는 `git`도 필요합니다. 선택 사항: `tmux`(릴레이, 대화형 리프레시, `auto`),
`ffmpeg`와 `ffprobe`(미디어 게이트).

## 벤치마크

합성 작업 5개, 두 조건(기본 Claude Code 대 프로젝트 범위에 설치한 LeanMesh), 각 2회 실행, 같은 모델
(`claude-sonnet-5-5`), 헤드리스 모드. 값은 2회 실행의 평균입니다. 음수는 토큰이 적고, 비용이 낮고, 시간이 짧다는 뜻입니다.

| 작업 | 처리 토큰 | 비용 | 시간 | 결과 |
|---|---:|---:|---:|---|
| 로그 분류 | +3.7% | +6.5% | +3.9% | LOSS(손해) |
| 다중 파일 편집 | +4.1% | +6.7% | -4.2% | LOSS |
| 미디어 QA | -13.5% | -8.7% | -37.5% | WIN(이득) |
| 리서치 요약 | -29.9% | +20.8% | -37.6% | MIXED(엇갈림) |
| 5단계 긴 세션 | +2.3% | -5.5% | -14.0% | TIE(무승부) |
| **전체** | **-7.3%** | **+3.7%** | **-20.0%** | **손익분기** |

출처: [summary.md](docs/benchmarks/summary.md). "처리 토큰" = 입력 + 출력 + 캐시 쓰기 + 캐시 읽기. 캐시되지 않은
("새") 토큰은 전체적으로 13.9% 늘었습니다([summary.md](docs/benchmarks/summary.md)).

- 로그 분류와 다중 파일 편집: 규칙이 오버헤드를 더하고, 기본 Claude Code는 이미 파일 전체를 읽는 대신
  grep을 씁니다.
- 미디어 QA: 게이트 스크립트 하나가 직접 작성하던 `ffmpeg` 호출을 대신합니다.
- 리서치 요약: 토큰과 턴은 줄었지만 비용은 높았습니다. 2회 실행 중 1회에서 프리셋이 작업을
  `worker-sonnet` 서브에이전트에 넘겼고, 그쪽이 비용이 더 들었습니다.
- 긴 세션: 축소한 리프레시 상한이 한 번도 작동하지 않아, 이 작업은 규칙 오버헤드만 측정했습니다.

전체 보고서: [REPORT.md](docs/benchmarks/REPORT.md). 실행별 데이터: [results.csv](docs/benchmarks/results.csv).
원본 스트림: [docs/benchmarks/raw/](docs/benchmarks/raw/). 다시 실행하려면(로그인된 `claude` CLI가 필요하며, 실제 호출을 합니다):

```sh
cd docs/benchmarks/harness && python3 run.py --tasks t1,t2,t3,t4,t5 --arms default,leanmesh --runs 2 --model claude-sonnet-5-5 && python3 aggregate.py
```

## 실제 사용 기록

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/benchmarks/history/context_per_turn_dark.png">
  <img alt="사용자 1명의 주별 메인 세션 응답당 컨텍스트. 40주차부터 50주차까지 감소" src="docs/benchmarks/history/context_per_turn_light.png">
</picture>

응답당 컨텍스트, 사용자 1명, 머신 1대. 관찰 데이터입니다. 아무것도 통제하지 않았고, 비교 기간 사이에 주당 프롬프트 수가
719에서 2,418로 늘었으며([before_after.md](docs/benchmarks/history/before_after.md)), 감소는 첫 규칙이 적용되기
전부터 시작됩니다. 인용하기 전에 [history/README.md](docs/benchmarks/history/README.md)의 주의 사항을 읽으십시오.

원본 비공개 환경(LeanMesh 아님)의 세션 리프레시, 리프레시 전 컨텍스트 크기별
([history/README.md](docs/benchmarks/history/README.md), 데이터: [refresh_events.csv](docs/benchmarks/history/refresh_events.csv)):

| 리프레시 전 컨텍스트 | 리프레시 수 | 이전 중앙값 | 이후 중앙값 | 작아지지 않음 | 손익분기 중앙값 |
|---|---:|---:|---:|---:|---:|
| 100K 미만 | 7 | 89,965 | 125,256 | 7건 중 7건 | 없음 |
| 100K–200K | 79 | 154,269 | 134,561 | 79건 중 35건 | 42.6턴 |
| 200K–300K | 32 | 241,224 | 168,992 | 32건 중 3건 | 19.9턴 |
| 300K 초과 | 71 | 401,095 | 164,802 | 71건 중 1건 | 8.2턴 |

리프레시 자체가 처리한 토큰은 중앙값 1,638,239였습니다([history/README.md](docs/benchmarks/history/README.md)).
야간 스케줄로 시작된 리프레시는 컨텍스트를 줄이지 못하는 경우가 많았습니다. 그래서 LeanMesh는 컨텍스트 상한을 기준으로
동작하며, 스케줄은 없습니다.

## 제공 기능

**토큰 도구**
- `leanmesh usage --days 7 --by day|session|model`은 Claude Code 트랜스크립트에서 토큰 합계를 읽습니다.
- `leanmesh watch budget`은 오늘의 토큰을 `day_budget_tokens`와 비교하고, 초과하면 exit 3으로 종료합니다.
  `leanmesh watch session --latest`는 세션 하나를 `session_context_cap`과 비교하고, 리프레시 요청을 쓰거나
  이름 붙은 tmux pane에 `/compact`를 보낼 수 있습니다. `watch log`와 `watch report`는 헤드리스 호출의 롤별 로그를 남깁니다.
- `leanmesh run-role <role> --in <files> --out <file>`은 롤의 모델, 토큰 상한, 타임아웃, 최대 턴 수, 도구 목록으로
  헤드리스 `claude -p` 호출을 한 번 합니다. 상한을 넘으면 호출을 중단합니다(exit 3).
- `leanmesh statusline`은 Claude Code의 `statusLine` 설정용으로 한 줄을 출력합니다. 세션 컨텍스트와 오늘의 토큰입니다.

**롤**
- 워커 서브에이전트 3개: `worker-haiku`(조회, 태깅, 로그 스캔), `worker-sonnet`(일상적인 다단계 작업),
  `worker-opus`(계획, 어려운 디버깅, 검증). 끝내지 못한 워커는 `ESCALATE: <reason>`으로 답하고,
  작업은 한 단계 위 티어로 올라갑니다. [roles/ROUTING.md](roles/ROUTING.md)를 참고하십시오.
- `roles/cards/`에 `run-role`용 롤 카드 4개: researcher, summarizer, reviewer, qa.
- [token/rules/TOKEN_DIET.md](token/rules/TOKEN_DIET.md)의 규칙 블록: 작은 메인 컨텍스트, 결정적인 단계는
  스크립트로, 티어별 라우팅, 가벼운 핸드오프, QA는 게이트가 판정.

**멀티 세션(mesh)**
- `leanmesh relay -t <pane> "text"`는 이름 붙은 tmux pane의 입력창이 비어 있을 때만 프롬프트를 입력합니다.
  누군가 그곳에 보내지 않은 초안이 있으면 거부합니다.
- `leanmesh cheatcard --handoff <HANDOFF.md>`는 규칙 파일과 핸드오프로 `CHEATCARD.md`를 만듭니다.
- `leanmesh refresh --latest --cap <N>`은 긴 세션을 새 세션으로 교체합니다. 이전 세션에 핸드오프를 요청하고,
  치트 카드와 부트스트랩 프롬프트를 만들고, (헤드리스 모드에서만) 전환 전에 새 세션에 확인 질문을 던집니다.
- `leanmesh auto on | off | status`는 턴이 상한을 넘긴 채 끝나면 tmux 안에서 이 교체를 스스로 수행합니다
  ([자동 리프레시](#자동-리프레시)).

**게이트**
- `leanmesh gate media <file>`: `ffprobe`/`ffmpeg`로 무음, 검은 프레임, 라우드니스, 피크, 길이를 검사합니다.
- `leanmesh gate files <spec.json>`: 선언형 파일 검사.
- `leanmesh gate publish --root <dir> --words <file>`: 트리에서 금지어와 시크릿 형태의 문자열을 찾습니다.
- `leanmesh gate all`: 설정의 `gates` 목록에 있는 모든 게이트를 실행합니다. 실행할 수 없는 게이트는 실패로 칩니다.

**가드**
- `leanmesh tmux-guard`: 공유 tmux 서버를 대상으로 한 `kill-server`, `kill-session`, `pkill tmux`,
  `killall tmux`를 거부하는 `PreToolUse` 훅.
- `leanmesh secretmask`: stdin에서 stdout으로 가는 토큰 형태의 문자열을 가립니다.

모든 설정 키는 [leanmesh.example.json](leanmesh.example.json)에 한 줄 주석과 함께 나와 있습니다. 뒤에 오는 것이
우선합니다: 내장 기본값, `~/.config/leanmesh/config.json`, 프로젝트의 `.leanmesh/config.json`, 그리고 환경 변수
`LEANMESH_<KEY>`(예: `LEANMESH_SESSION_CONTEXT_CAP=200000`).

## 동작 방식

```mermaid
flowchart LR
  S[Claude Code 세션] --> R[규칙과 라우팅]
  R --> W[워커 서브에이전트]
  R --> C[상한 있는 롤 호출]
  W --> G[스크립트 게이트]
  C --> G
  S -. 컨텍스트 상한 초과 .-> D[워치독]
  D --> F[리프레시: 핸드오프]
  F --> K[치트 카드]
  K --> N[새 세션]
```

- 규칙 블록은 메인 세션에 컨텍스트를 작게 유지하고 대량 작업은 더 저렴한 티어에 넘기라고 지시합니다.
- 상한 있는 롤 호출은 하드 토큰 상한을 걸고 헤드리스로 실행됩니다. 상한을 넘으면 프로세스를 중단합니다.
- 게이트는 스크립트입니다. 통과와 실패는 모델의 의견이 아니라 종료 코드가 결정합니다.
- 워치독은 트랜스크립트에서 컨텍스트를 측정합니다. 상한을 넘으면 리프레시 요청을 씁니다(또는 `/compact`를 보냅니다).
- `refresh`는 이전 세션에 핸드오프를 요청하고, 치트 카드를 만들고, 둘을 바탕으로 다음 세션을 시작합니다.

## 예제

모두 오프라인으로 실행됩니다(첫 번째 예제는 스텁 `claude`를 사용합니다).

- [examples/log-triage](examples/log-triage/README.md): 상한 있는 롤 호출 한 번, 이어서 상한이 너무 큰 호출을
  중단하는 모습(exit 3). `sh examples/log-triage/run.sh`
- [examples/media-qa](examples/media-qa/README.md): 깨끗한 클립(PASS)과 무음 구간이 있는 클립(FAIL)에 대한
  `gate media`. `ffmpeg`가 필요하며, 없으면 `SKIP`을 출력합니다. `sh examples/media-qa/run.sh`
- [examples/two-session-relay](examples/two-session-relay/README.md): 전용 tmux 소켓의 두 pane 사이에서
  `relay`. 보내지 않은 초안이 있어 거부되는 릴레이도 포함합니다. `sh examples/two-session-relay/run.sh`

## FAQ

**토큰이 절약되나요?**
짧은 작업에서는 아닙니다. 벤치마크는 전체적으로 손익분기이고, 5개 작업 중 2개에서 손해입니다. 이 도구가 의미 있는 경우는
긴 세션, 병렬 세션, 자동화용 예산입니다. [REPORT.md](docs/benchmarks/REPORT.md)를 참고하십시오.

**왜 스케줄이 아니라 상한에서 리프레시하나요?**
실제 데이터에서 작은 컨텍스트는 리프레시 후 오히려 커졌고, 스케줄 리프레시는 아무것도 줄이지 못하는 경우가 많았습니다.
리프레시가 분명히 이득이었던 것은 큰 컨텍스트에서뿐이었습니다.

**데이터를 어딘가로 보내나요?**
아니요. LeanMesh는 자체 네트워크 호출을 하지 않으며 텔레메트리도 없습니다. 이미 쓰고 있는 `claude` CLI를 실행할 뿐입니다.
설치 스크립트는 `git clone`을 한 번 실행합니다. 설정의 `alert_cmd`는 직접 지정한 명령만 실행합니다.

**상한은 호출을 어떻게 중단하나요?**
`run-role`은 호출이 스트리밍되는 동안 메시지별 토큰 사용량을 읽습니다. 처리 토큰이 `cap_tokens`를 넘으면 프로세스를
중단하고 exit 3으로 종료합니다. 중단 직전의 마지막 메시지 때문에 상한을 어느 정도 넘을 수 있습니다.

**다른 코딩 에이전트에서도 동작하나요?**
아니요. Claude Code 전용입니다.

**어떻게 제거하나요?**
프로젝트에서 `leanmesh uninstall`을 실행합니다(또는 `leanmesh uninstall --user`). `init`이 기록한 내용을 되돌립니다.
설치 스크립트의 `--uninstall` 옵션은 명령 링크도 제거합니다. `~/.leanmesh`의 클론은 남겨 두니 직접 삭제하십시오.

**Mesh for Claude Code와는 어떤 관계인가요?**
[Mesh for Claude Code](https://github.com/codingintheusa0402/mesh-for-claude-code)는 여러 세션을 실행하기 위한 별도의
선택형 데스크톱 앱입니다. LeanMesh는 명령줄 프리셋이며 그 앱이 필요하지 않습니다.

## 한계

- 측정하지 않음: 다른 토큰 절약 도구(context-mode, ruflo)는 이 하네스로 실행하지 않았습니다.
- 측정하지 않음: 입력이 매우 큰 작업.
- 긴 세션 결과는 합성 작업 하나에서 6회 실행한 것이며(기본 2회, LeanMesh 4회, 그중 3회가 리프레시), 기본 Claude Code는 한 번도 압축(compact)하지 않았습니다(컨텍스트 창 1,000,000 토큰). 측정하지 않음: auto-compact와의 비교, 더 긴 작업, 다른 모델.
- 측정하지 않음: 셀당 2회를 넘는 실행. 따라서 작은 차이는 재현되지 않을 수 있습니다.
- 실제 사용 기록과 리프레시 데이터는 사용자 1명의 환경에서 나왔습니다. 관찰 데이터입니다.
- 치트 카드를 사용한 실제 리프레시는 2건뿐입니다. 결론을 내리기에는 너무 적습니다.
- 성숙도: 규칙, 롤 에이전트, 세션 리프레시, 게이트 패턴은 몇 주간 매일 쓰던 비공개 환경에서 옮겨 왔습니다.
  토큰 워치독, 하드 상한 롤 러너, 치트 카드는 만든 지 며칠밖에 되지 않았습니다. 이번 릴리스를 위해 모두 독립 실행형
  코드로 다시 작성했습니다. 단위 테스트는 있지만 사용자는 적습니다.
- 플러그인은 Claude Code에서 동작합니다. claude.ai의 플러그인 디렉터리는 `bin/` 폴더가 있는 플러그인을 받지 않으며(검증기가 그렇게 알려 줍니다), LeanMesh에는 `bin/`이 있습니다.
- `leanmesh refresh`의 검증 단계는 헤드리스 모드에서만 실행됩니다. `leanmesh auto`는 새 세션을 tmux 창에서 퀴즈로 확인하며 tmux가 필요합니다.
- macOS와 Linux. Claude Code 전용.

## 기여, 보안, 라이선스

[CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md)(취약점
신고 방법), [CHANGELOG.md](CHANGELOG.md)를 참고하십시오. 라이선스: [MIT](LICENSE).

크레딧: Claude Code의 헤드리스 모드, 서브에이전트, 훅, 플러그인 시스템 위에 만들었습니다. 벤치마크 하네스, 원본 데이터,
차트 스크립트는 [docs/benchmarks/](docs/benchmarks/)에 있어 누구나 수치를 확인하거나 다시 산출할 수 있습니다.
