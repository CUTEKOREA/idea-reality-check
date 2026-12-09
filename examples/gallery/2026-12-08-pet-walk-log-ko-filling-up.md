# 아이디어 실현성 점검: 반려견 산책 기록 앱

**판정 - 경쟁 시작 (FILLING UP)**  (실수요 신호 32/100 · 포화도 52.3/100 · 중복 가능성: 중간 · 신뢰도: 높음)

_기준 검색어: "산책 기록" · 검색어 3개 · 생성 2026-12-08T23:38:26Z_

> 실제로 판정한 범위: "산책 기록". 점수에 쓴 검색에 들어가지 않은 아이디어의 단어: "반려견". 가져온 결과 중 6건이 "반려견"을(를) 언급합니다(관련성 열 참고).

_응답한 출처: GitHub, Hacker News, App Store · 실패: 없음_

## 1. 판정과 포화 신호

"산책 기록" 수요를 이미 다루는 실제 제품이 몇 개 있습니다. 시장의 모양은 보이므로 차별점을 구체적으로 만들어야 합니다.

**핵심 근거**

- 스타 최다 저장소: [jinnnii/my-pet-walk-app](https://github.com/jinnnii/my-pet-walk-app) - ★ 1, 최근 푸시 2022-05-28, 관련성 직접 - "반려동물 산책 기록 어플"
- 평가 최다 앱 (KR): [만보기 어플 – 만보 걷기 앱 및 걸음수 측정기](https://apps.apple.com/kr/app/%EB%A7%8C%EB%B3%B4%EA%B8%B0-%EC%96%B4%ED%94%8C-%EB%A7%8C%EB%B3%B4-%EA%B1%B7%EA%B8%B0-%EC%95%B1-%EB%B0%8F-%EA%B1%B8%EC%9D%8C%EC%88%98-%EC%B8%A1%EC%A0%95%EA%B8%B0/id1027151285?uo=4) - 평가 22,008건, 평점 4.81, 무료, 관련성 인접 - "【간단한 조작성】【무료로 사용할 수 있는】 만보계 앱을 원하시는 분에게 안성맞춤! 「만보기」는 당신이 걸은 걸음수를 기록하고 도보와 소비칼로리…"

**포화도 52.3/100 - 공간이 얼마나 붐비는가** (측정된 가중치 100%)

| 신호 | 값 | 점수 | 가중치 | 근거 |
|---|---|---|---|---|
| GitHub 폭 | 24개 저장소 | 0.38 | 0.22 | 기준 검색구의 GitHub total_count |
| GitHub 자리 잡은 저장소 | 스타 100+ 저장소 0개 | 0.00 | 0.14 | 반환 저장소 중 무관·보관 제외, 스타 100개 이상 (3개 = 만점) |
| Hacker News 언급량 | 0건 스토리 | 0.00 | 0.14 | 기준 검색구(따옴표)의 Algolia nbHits |
| App Store 존재 | 관련 앱 19개 | 1.00 | 0.20 | 반환된 앱 중 무관이 아닌 앱 (10개 = 만점) |
| App Store 자리 잡은 앱 | 평가 1,000+ 앱 4개 | 0.80 | 0.30 | 관련 앱 중 userRatingCount 1,000건 이상 (5개 = 만점) |

**실수요 신호 32/100 - 수요가 얼마나 증명됐는가** (측정된 가중치 82%)

| 신호 | 값 | 점수 | 가중치 | 근거 |
|---|---|---|---|---|
| GitHub 견인력 | 1 스타 (최고 저장소) | 0.07 | 0.22 | 최다 스타 저장소의 stargazers_count |
| GitHub 최근 활동 | 최근 365일 내 푸시 20% | 0.20 | 0.22 | 반환된 저장소들의 pushed_at |
| Hacker News 관여도 | 0 포인트+댓글 (최고 스토리) | 0.00 | 0.18 | 최고 관여 스토리의 points + num_comments |
| App Store 견인력 | 22,008건 평가 (최고 앱) | 1.00 | 0.20 | 최다 평가 앱의 userRatingCount |
| 수익화 근거 | 유료 앱 0개 - 측정 불가(무료+구독 앱도 가격 0으로 표시) · 가중치는 다른 신호로 재분배 | n/a | 0.18 | 반환된 앱 중 iTunes price > 0 |

직접 이름 일치: 0 (GitHub, 산책 기록)

## 2. 기존 경쟁 제품과 오픈소스 대안

_관련성은 아이디어와의 단어 겹침 규칙입니다. 직접 = 검색어의 모든 단어를 담음, 인접 = 아이디어의 다른 단어를 공유, 미확인 = 규칙이 읽을 수 없는 문자로 된 설명(점수에는 포함), 무관 = 목록에는 보이지만 모든 점수와 핵심 근거에서 제외._

- App Store: 반환된 20건 중 1건은 무관으로 판정해 점수에서 뺐습니다

### GitHub - 24개 저장소 일치 "산책 기록"
| 저장소 | 스타 | 최근 푸시 | 관련성 | 무엇을 하는가 |
|---|---|---|---|---|
| [jinnnii/my-pet-walk-app](https://github.com/jinnnii/my-pet-walk-app) | 1 | 2022-05-28 | 직접 | 반려동물 산책 기록 어플 |
| [ssafy-10th-a808-team/walky-talky](https://github.com/ssafy-10th-a808-team/walky-talky) | 1 | 2024-02-18 | 직접 | 산책 기록 공유 소모임 서비스 |
| [haneulKimaa/RunningCourse](https://github.com/haneulKimaa/RunningCourse) | 1 | 2021-08-21 | 직접 | iOS-:running: 산책하자! (경로 표시, 산책 기록) |
| [gyungmin-hub/daengdaeng-log](https://github.com/gyungmin-hub/daengdaeng-log) | 1 | 2026-06-14 | 직접 | 반려견 산책 기록 앱 - React Native (Expo) |
| [ahyeonbaek/petple_front](https://github.com/ahyeonbaek/petple_front) | 1 | 2025-06-27 | 직접 | 실시간 채팅부터 산책 기록, 정보 공유 게시판등 반려인을 위한 올인원 커뮤니티 웹사이트 |

_source: `https://api.github.com/search/repositories?q=%22%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D%22+in%3Aname%2Cdescription+archived%3Afalse&sort=stars&order=desc&per_page=5` · [이 검색 열기](https://github.com/search?q=%22%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D%22+in%3Aname%2Cdescription+archived%3Afalse&type=repositories&s=stars&o=desc)_

### Hacker News - 0건의 스토리 일치 "산책 기록"
_일치하는 기록이 없습니다._

_source: `https://hn.algolia.com/api/v1/search?query=%22%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D%22&tags=story&hitsPerPage=20` · [이 검색 열기](https://hn.algolia.com/?query=%22%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D%22&type=story&sort=byPopularity&dateRange=all)_

### App Store (KR) - 20개 앱 "산책 기록"
| 앱 | 평점 | 평가 수 | 가격 | 관련성 |
|---|---|---|---|---|
| [런닝, 조깅, 걷기 및 만보기 - Goals 어플](https://apps.apple.com/kr/app/%EB%9F%B0%EB%8B%9D-%EC%A1%B0%EA%B9%85-%EA%B1%B7%EA%B8%B0-%EB%B0%8F-%EB%A7%8C%EB%B3%B4%EA%B8%B0-goals-%EC%96%B4%ED%94%8C/id1136617388?uo=4) | 4.74 | 2,334 | 무료 | 무관 |
| [산책온](https://apps.apple.com/kr/app/%EC%82%B0%EC%B1%85%EC%98%A8/id6819214079?uo=4) | 0.00 | 0 | 무료 | 직접 |
| [피리부는 강아지](https://apps.apple.com/kr/app/%ED%94%BC%EB%A6%AC%EB%B6%80%EB%8A%94-%EA%B0%95%EC%95%84%EC%A7%80/id1545347740?uo=4) | 4.70 | 1,273 | 무료 | 직접 |
| [발자취 - 세상에 나를 남기다](https://apps.apple.com/kr/app/%EB%B0%9C%EC%9E%90%EC%B7%A8-%EC%84%B8%EC%83%81%EC%97%90-%EB%82%98%EB%A5%BC-%EB%82%A8%EA%B8%B0%EB%8B%A4/id6792431474?uo=4) | 4.60 | 92 | 무료 | 인접 |
| [포랜드 - 강아지 산책 영토 게임](https://apps.apple.com/kr/app/%ED%8F%AC%EB%9E%9C%EB%93%9C-%EA%B0%95%EC%95%84%EC%A7%80-%EC%82%B0%EC%B1%85-%EC%98%81%ED%86%A0-%EA%B2%8C%EC%9E%84/id6792218554?uo=4) | 4.81 | 170 | 무료 | 직접 |
| [산:책](https://apps.apple.com/kr/app/%EC%82%B0-%EC%B1%85/id6757592161?uo=4) | 0.00 | 0 | 무료 | 직접 |
| [습관 루틴 기록 DotHabit 갓생·스트릭·목표 달성](https://apps.apple.com/kr/app/%EC%8A%B5%EA%B4%80-%EB%A3%A8%ED%8B%B4-%EA%B8%B0%EB%A1%9D-dothabit-%EA%B0%93%EC%83%9D-%EC%8A%A4%ED%8A%B8%EB%A6%AD-%EB%AA%A9%ED%91%9C-%EB%8B%AC%EC%84%B1/id1439938837?uo=4) | 4.77 | 2,449 | 무료 | 인접 |
| [킁킁 - 강아지 산책 기록](https://apps.apple.com/kr/app/%ED%82%81%ED%82%81-%EA%B0%95%EC%95%84%EC%A7%80-%EC%82%B0%EC%B1%85-%EA%B8%B0%EB%A1%9D/id6765545839?uo=4) | 5.00 | 2 | 무료 | 직접 |

_source: `https://itunes.apple.com/search?term=%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D&entity=software&limit=20&country=kr` · [이 검색 열기](https://itunes.apple.com/search?term=%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D&entity=software&limit=20&country=kr)_

### 함께 시도한 검색어(점수에는 쓰지 않음 · 참고용)

| 검색어 | GitHub 저장소 | HN 스토리 |
|---|---|---|
| 반려견 산책 | 38 | 0 |
| 반려견 | 266 | 0 |

### 무료 API로 볼 수 없는 곳 - 직접 확인

| 어디서 | 무엇을 볼까 | 웹 검색어(검색 도구에 그대로 붙여 넣기) |
|---|---|---|
| [Product Hunt](https://www.producthunt.com/) | 같은 약속을 내건 런칭과 투표·댓글 반응 | `site:producthunt.com/products "산책 기록"` |
| [Disquiet (KR maker community)](https://disquiet.io/products?q=%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D) | 한국 메이커가 이미 만들었는지, 반응은 어땠는지 | `site:disquiet.io "산책 기록"` |
| [BetaList](https://betalist.com/) | 초기 단계 유사 제품 | `site:betalist.com/startups "산책 기록"` |
| [There's An AI For That](https://theresanaiforthat.com/) | AI 래퍼 제품이 이미 있는지 | `site:theresanaiforthat.com/ai "산책 기록"` |

## 3. M&A·수익화 현실

**이번 실행에서 확인된 근거**

- App Store: 앱 20개, 유료 0개(가격 > 0), 최다 평가 22,008건
  가격 0이 '아무도 돈을 안 낸다'는 뜻은 아닙니다. 인앱 구독은 이 API에 보이지 않으므로 유료 앱 0개는 '수익화 없음'이 아니라 '측정 불가'로 표시합니다.
- GitHub: 저장소 24개, 최고 저장소 스타 1개 (GitHub에는 가격 데이터가 없음)

**이번 실행에서 확인 안 됨(무료 API 없음) - 비어 있다고 단정하지 말 것**

- Product Hunt: 사용 불가 - Product Hunt에는 무료·키 없는 검색 API가 없습니다(토큰 필요). 수동 링크와 자체 웹 검색으로 확인하고, 찾은 내용은 직접 확인한 것으로 표시하세요.

| 어디서 | 무엇을 볼까 | 웹 검색어(검색 도구에 그대로 붙여 넣기) |
|---|---|---|
| [Flippa](https://flippa.com/search?query=%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D) | 유사 제품의 실제 매물 호가·매출 배수 | `site:flippa.com "산책 기록"` |
| [Acquire.com](https://acquire.com/marketplaces-for-sale/?q=%EC%82%B0%EC%B1%85+%EA%B8%B0%EB%A1%9D) | SaaS 매물의 ARR 배수 | `site:acquire.com "산책 기록"` |
| [fello (KR micro-M&A)](https://www.fello.io/) | 한국 소규모 서비스 매물과 인수 수요 | `site:fello.io "산책 기록"` |

## 4. 피벗·차별화 각도

> 이 절은 의도적으로 에이전트 몫으로 남겨 둡니다. 1~3절의 근거로만 채우고 상상으로 채우지 마세요.

1. 
2. 
3. 

_전략은 CLI가 만들지 않습니다. 위 근거에서 차별화 각도 3개를 도출하세요. 각 각도는 '어떤 경쟁자를 피하는지'와 '어떤 사용자층을 얻는지'를 반드시 명시해야 합니다._

## 5. 48시간 최저비용 검증 실험

> 이 절은 의도적으로 에이전트 몫으로 남겨 둡니다. 1~3절의 근거로만 채우고 상상으로 채우지 마세요.

_위 단어와 채널을 그대로 써서 48시간·10만원 이내로 실행할 실험 하나를 설계하고, 시작 전에 성공/실패 기준을 숫자로 적으세요._

---

### 방법과 한계

- 무료·키 불필요 공개 API만 사용합니다: GitHub 검색, Hacker News(Algolia), iTunes Search API, npm 레지스트리. 스크래핑은 하지 않습니다.
- 0은 '시장 없음'이 아니라 '이 색인에서 이 검색어로 아무것도 안 나옴'입니다. 실물 제품·서비스·B2B 워크플로는 여기에 잘 안 잡힙니다.
- resultCount·total_count는 검색 색인의 수치이며 매출·사용자 수·시장 규모가 아닙니다. 이번 실행에서 매출·MAU·가격 페이지를 알려주는 무료 출처는 없습니다.
- 점수는 이 보고서에 표시된 수치로만 계산되는 결정론적 함수입니다. --limit·--keywords를 바꾸면 점수도 바뀌며, 성공 예측이 아닙니다.
- 인앱 구독이 있는 무료 앱은 iTunes API에서 가격 0으로 나오므로 '유료 앱' 수는 선불 가격만 감지합니다. 가격이 0보다 큰 앱이 하나도 없으면 수익화는 '측정 불가(null)'로 두고, 그 가중치는 다른 실수요 신호로 옮기며, 점수표 옆 측정 가중치 비율이 내려갑니다.
- 무료 공개 API가 없는 곳(Product Hunt, BetaList, Disquiet, Flippa, Acquire.com, fello)은 수동 확인 목록으로만 제공하며 점수에 넣지 않았습니다.
- 반환된 각 행에는 고정된 단어 겹침 규칙으로 관련성(직접·인접·무관·미확인)을 붙입니다. 내용을 읽고 판단한 것이 아닙니다. 무관 행은 --json과 표에는 남지만 어떤 점수에도 들어가지 않으며, 색인 총계(total_count, nbHits)는 이 방식으로 거를 수 없습니다.

### 참고

- GitHub total_count는 한 검색구에 대한 색인 추정치이며 제품 전수 조사가 아닙니다.
- iTunes resultCount는 --limit에서 잘립니다. 시장 규모가 아니라 앱 존재 신호로만 보세요.
- Hacker News nbHits는 제품 수가 아니라 따옴표로 묶은 검색구가 들어간 스토리 수입니다.
- Hacker News 최근성은 전체 결과가 아니라 반환된 관련도 상위 항목 기준입니다.

---

**다음 한 걸음:** 위 상위 세 행을 열어 각자 놓친 점을 적고, 그중 빈틈 하나를 골라 시험하세요.

_SKILL.md를 설치한 에이전트(Claude Code·Codex·Cursor)에 이 보고서를 붙이면 이 근거로 4·5절을 채웁니다._
