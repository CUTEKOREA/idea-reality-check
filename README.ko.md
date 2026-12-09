![idea-reality-check — 만들기 전에, 누가 이미 만들었는지부터](assets/banner.jpg)

[![tests](https://github.com/CUTEKOREA/idea-reality-check/actions/workflows/test.yml/badge.svg)](https://github.com/CUTEKOREA/idea-reality-check/actions/workflows/test.yml) [![release](https://img.shields.io/github/v/release/CUTEKOREA/idea-reality-check)](https://github.com/CUTEKOREA/idea-reality-check/releases) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen) [![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

[English README](README.md) · **한국어**

**만들기 전에, 누가 이미 만들었는지부터.** 설치도 API 키도 필요 없습니다. 파이썬 명령 하나로 GitHub·Hacker News·App Store·npm에서 이미 있는 제품을 찾아 시장이 얼마나 붐비는지 점수로 보여 주고, 모든 숫자에 출처 URL을 붙입니다. 한국 아이디어는 `--lang ko`로 한국 App Store까지 봅니다.

**코딩 에이전트에서 쓰기** (Claude Code 예시, [Codex·Cursor는 아래](#에이전트-스킬로-설치)):

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git ~/.claude/skills/idea-reality-check
```

> *"대학생 중고 교재 거래 앱, 만들 만한지 idea-reality-check로 봐줘."*

### 실제 판정 세 가지

2026-12-08(UTC) 실행 결과를 손대지 않고 옮겼습니다.

| 아이디어 | 판정 | 포화도 | 실수요 신호 | 근거 |
|---|---|---|---|---|
| `대학생 중고 교재 거래` (`--lang ko`) | **BLUE OCEAN** | 9.6 | 22 | 기준 검색어 "교재 거래": GitHub 최고 저장소 ★1, 한국 App Store 관련 앱 최다 평가 1건. 비어 있지만 수요도 미검증. [보고서](examples/gallery/2026-12-08-used-textbooks-ko-blue-ocean.md) |
| `menu planner for couples` | **CROWDED** | 66.3 | 45 | "menu planner" 저장소 545개, ReciMe 평가 350,215건. "couples" 니치는 따로 표시. [보고서](examples/gallery/2026-12-08-menu-planner-crowded.md) |
| `habit tracker with streaks for students` | **RED OCEAN** | 100.0 | 95 | Habitica ★14,357, Finch 평가 783,820건, HN 342포인트 스토리. [보고서](examples/gallery/2026-12-08-habit-tracker-red-ocean.md) |

더 많은 예시(영어·한국어): [`examples/`](examples/README.md)

- **숫자를 지어내지 않음.** 응답하지 않은 출처는 0이 아니라 `unavailable` / `unverified`로 남습니다.
- **행마다 관련성을 판정.** "receipt tracker"를 찾았는데 위챗 읽음 확인 서비스(`read-receipt-tracker`)가 나오면 `무관`으로 표시하고 점수에서 뺍니다.
- **에이전트용.** `--json`은 안정된 출력 형식이고, [`SKILL.md`](SKILL.md)는 5부 구성 보고서(판정·경쟁자·수익화·차별화 3개·48시간 실험)를 쓰는 절차입니다.

## 빠른 시작

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git && cd idea-reality-check
python3 scripts/check.py "반려견 산책 기록 앱" --lang ko --pretty
```

<details>
<summary>다른 명령·옵션·한국어 검색어 요령</summary>

```bash
python3 scripts/check.py --keywords "사장님 매출,식당 관리" --lang ko --pretty            # 한국 App Store
python3 scripts/check.py --keywords "restaurant management,restaurant pos" --pretty   # 영어권 범주
python3 scripts/check.py "receipt tracker" --json --deadline 20 --cache-dir ~/.cache/idea-reality-check
```

- `--pretty` Markdown 보고서 · `--json` 기계용 · `--lang en|ko|both` 보고서 언어와 스토어 · `--keywords "a,b"` 검색어 직접 지정(최대 5개) · `--dev` npm/PyPI 이름 확인
- `--deadline 초` 전체 제한 시간. 넘으면 남은 요청을 보내지 않고 부분 결과를 냅니다.
- `--cache-dir 폴더` 15분 이내 성공 응답을 재사용(기본은 꺼짐).
- 진행 상황은 stderr로 나가므로 `--json` 출력은 깨지지 않습니다.

**한국어 아이디어는 검색어를 직접 주세요.** 판정과 App Store 검색은 첫 번째 검색어를 따릅니다. 한국어 문장에서 자동으로 뽑으면 너무 좁거나 넓은 구가 잡히기 쉽습니다. 1.1.0으로 `동네 분식집 운영 관리 앱`을 자동 실행하면 `BLUE OCEAN`이 나왔지만, 위 첫 명령은 국내 1위 캐시노트(평가 13,434건)를, 두 번째 명령은 `RED OCEAN`을 보여 줬습니다(2026-12-08 실행).

**GitHub 호출 한도.** 인증 없는 GitHub 검색은 분당 10회입니다. 403/429와 함께 65초 이내 초기화 시각이 오면 한 번 기다렸다 다시 시도하고, 그래도 막히면 GitHub 없이 보고서를 만들고 그 사실을 적습니다. 복구: 1분 뒤 `--cache-dir ~/.cache/idea-reality-check`를 붙여 다시 실행하거나(이미 받은 응답은 다시 가져오지 않음), `GITHUB_TOKEN`을 설정해 분당 30회로 늘리세요.

</details>

## 에이전트 스킬로 설치

저장소를 에이전트가 읽는 스킬 폴더에 복제하면 됩니다. 폴더 이름이 스킬 이름이 됩니다.

| 에이전트 | 프로젝트 | 개인 | 부르는 법 |
|---|---|---|---|
| Claude Code | `.claude/skills/idea-reality-check` | `~/.claude/skills/idea-reality-check` | 평소 말로 *"idea-reality-check로 봐줘"* |
| Codex | `.agents/skills/idea-reality-check` | `~/.agents/skills/idea-reality-check` | `$idea-reality-check` 또는 자동 선택 |
| Cursor | `.cursor/skills/idea-reality-check` | `~/.cursor/skills/idea-reality-check` | Agent 채팅에서 `/idea-reality-check` 또는 자동 선택 |

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git .agents/skills/idea-reality-check
python3 .agents/skills/idea-reality-check/scripts/check.py --version   # 확인: "idea-reality-check 1.2.4"
```

경로는 2026-12-09에 공식 문서로 확인했습니다: [Codex Agent Skills](https://developers.openai.com/codex/skills), [Cursor Agent Skills](https://cursor.com/docs/skills). 새 스킬이 안 보이면 에이전트를 다시 시작하세요.

### MCP 서버로 쓰기

`scripts/mcp_server.py`는 같은 점검을 MCP(stdio, 표준 라이브러리만)로 제공합니다. 도구는 `check_idea` 하나(`idea`, `keywords`, `lang`, `detail`, `timeout`, `limit`, `max_keywords`, `dev`, `deadline`)입니다. 기본 `structuredContent`는 요약본(판정·점수·경고·질의별 관련 상위 3행)이라 1만 토큰 넘던 응답이 수천 토큰으로 줄고, `detail: "full"`이면 `--json`과 같은 전체 보고서를 줍니다. 한국어 아이디어는 `lang`을 주지 않아도 한국 App Store를 찾습니다. 점검은 작업 스레드에서 하나씩 돌아 실행 중에도 `ping`과 취소(`notifications/cancelled`)에 답하고, `progressToken`을 준 요청에는 진행 알림(`notifications/progress`)을 보냅니다. 같은 세션에서는 응답을 15분 캐시합니다. `/path/to/idea-reality-check`는 복제한 위치로 바꾸세요.

Claude Code ([문서](https://code.claude.com/docs/en/mcp)):

```bash
claude mcp add --transport stdio idea-reality-check -- python3 /path/to/idea-reality-check/scripts/mcp_server.py
```

Cursor: 프로젝트의 `.cursor/mcp.json` 또는 `~/.cursor/mcp.json` ([문서](https://cursor.com/docs/mcp)):

```json
{
  "mcpServers": {
    "idea-reality-check": {
      "command": "python3",
      "args": ["/path/to/idea-reality-check/scripts/mcp_server.py"]
    }
  }
}
```

Codex: `~/.codex/config.toml` 또는 신뢰한 프로젝트의 `.codex/config.toml` ([문서](https://developers.openai.com/codex/mcp)):

```toml
[mcp_servers.idea-reality-check]
command = "python3"
args = ["/path/to/idea-reality-check/scripts/mcp_server.py"]
```

설정 형식은 2026-12-09에 각 공식 문서로 확인했습니다. 진행 표시는 stderr로만 나가고 stdout에는 프로토콜 메시지만 씁니다.

## 결과 읽는 법

| 항목 | 뜻 |
|---|---|
| 포화도 0–100 | 플레이어가 얼마나 많은가 (저장소 수·HN 스토리 수·관련 앱 수·스타 100+ 저장소·평가 1,000+ 앱) |
| 실수요 신호 0–100 | 가장 앞선 제품이 어디까지 갔나 (최고 스타·최근 푸시 비율·HN 반응·최다 평가·유료 앱) |
| 판정 | `BLUE OCEAN` → `FILLING UP` → `CROWDED` → `RED OCEAN`, 확인 불가면 `UNKNOWN` |
| 관련성 | 행마다 직접·인접·무관·미확인. 무관은 표에만 남고 점수에서 빠집니다 |
| 측정된 가중치·신뢰도 | 응답하지 않았거나 잴 수 없는 신호(예: 유료 앱 0개 → 구독 앱 때문에 측정 불가)가 많을수록 낮아집니다 |

아이디어에 검색에 들어가지 않은 단어가 있으면(예: "for couples") 머리말에 실제로 판정한 범위를 따로 적고, 그 단어를 언급한 결과가 없으면 니치 판정을 보류합니다. `--pretty` 끝에는 판정별 다음 한 걸음이 한 줄 붙습니다.

Product Hunt·디스콰이엇·BetaList·TAAFT·Flippa·Acquire.com·fello는 무료 검색 API가 없어 점수에 넣지 않고, 검색어(`site:` 검색)와 기록할 항목만 줍니다.

## 한계

공개된 흔적을 재는 도구이지, 아이디어가 좋은지나 매출·시장 규모를 재지 않습니다. 0건은 「없다」가 아니라 「이 색인에서 검색되지 않았다」입니다. 관련성은 단어 겹침 규칙이라 중국어·러시아어 설명은 읽지 못하고 `미확인`으로 둡니다. App Store는 iOS만 봅니다.

라이선스: MIT
