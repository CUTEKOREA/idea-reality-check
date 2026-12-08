![idea-reality-check — 만들기 전에, 누가 이미 만들었는지부터](assets/banner.jpg)

[English README](README.md) · **한국어**

**만들기 전에, 누가 이미 만들었는지부터.** 아이디어 한 줄을 넣으면 GitHub·Hacker News·App Store·npm/PyPI에서 이미 있는 제품을 찾아, 시장이 얼마나 붐비는지 점수로 보여 줍니다. 모든 숫자에는 출처 URL이 붙습니다.

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git
cd idea-reality-check
python3 scripts/check.py --keywords "사장님 매출,식당 관리" --lang ko --pretty
```

- **설치·API 키 없음.** Python 3.9 이상 표준 라이브러리만 씁니다.
- **숫자를 지어내지 않음.** 응답하지 않은 출처는 0이 아니라 `unavailable` / `unverified`로 남습니다.
- **에이전트용.** `--json`은 안정된 출력 형식이고, [`SKILL.md`](SKILL.md)는 Claude Code·Codex가 5부 구성 보고서(판정·경쟁자·수익화·차별화 3개·48시간 실험)를 쓰는 절차입니다.

## 한국어 아이디어는 검색어를 직접 주세요

판정과 App Store 검색은 **첫 번째 검색어**를 따릅니다. 한국어 문장에서 자동으로 뽑으면 너무 좁거나(`분식집 운영` → 결과 없음 → `BLUE OCEAN`) 너무 넓은 구가 잡히기 쉽습니다. 제품이 실제로 분류될 이름을 앞에 두고, 영어 범주는 따로 한 번 더 돌리세요.

```bash
python3 scripts/check.py --keywords "사장님 매출,식당 관리" --lang ko --pretty            # 한국 App Store
python3 scripts/check.py --keywords "restaurant management,restaurant pos" --pretty   # 영어권 범주
```

`동네 분식집 운영 관리 앱`을 자동으로 돌리면 `BLUE OCEAN`이 나오지만, 위 첫 명령은 국내 1위 캐시노트(평가 13,434건)를, 두 번째 명령은 `RED OCEAN`을 보여 줍니다(2026-12-08 실행).

## 결과 읽는 법

| 항목 | 뜻 |
|---|---|
| 포화도 0–100 | 그 공간이 얼마나 붐비는가 (저장소 수·스타·HN 언급·앱 수·평가 수) |
| 실수요 신호 0–100 | 실제 수요가 증명됐는가 (최근 활동·HN 반응·평가 수·유료 앱) |
| 판정 | `BLUE OCEAN` → `FILLING UP` → `CROWDED` → `RED OCEAN`, 확인 불가면 `UNKNOWN` |
| 신뢰도 | 응답한 출처가 적거나 근거가 얇으면 낮아집니다. low면 판정을 그대로 믿지 마세요 |

Product Hunt·디스콰이엇·BetaList·TAAFT·Flippa·Acquire.com·fello는 무료 검색 API가 없어 점수에 넣지 않고, 검색어(`site:` 검색)와 기록할 항목만 줍니다.

## 한계

공개된 흔적을 재는 도구이지, 아이디어가 좋은지나 매출·시장 규모를 재지 않습니다. 0건은 「없다」가 아니라 「이 색인에서 검색되지 않았다」입니다. App Store는 iOS만 봅니다.

예시 보고서: [`examples/sample-report.ko.md`](examples/sample-report.ko.md) · 라이선스: MIT
