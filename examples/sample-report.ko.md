# 아이디어 실현성 점검: 프리랜서를 위한 영수증 관리 앱

**판정 - 경쟁 시작 (FILLING UP)**  (실수요 신호 27/100 · 포화도 51.5/100 · 중복 가능성: 중간 · 신뢰도: 높음)

_기준 검색어: "영수증 관리" · 검색어 3개 · 생성 2026-12-08T14:37:52Z_

_응답한 출처: GitHub, Hacker News, App Store · 실패: 없음_

## 1. 판정과 포화 신호

"영수증 관리" 수요를 이미 다루는 실제 제품이 몇 개 있습니다. 시장의 모양은 보이므로 차별점을 구체적으로 만들어야 합니다.

**핵심 근거**

- 스타 최다 저장소: [keewon/all_your_receipt](https://github.com/keewon/all_your_receipt) - ★ 2, 최근 푸시 2013-01-31
- 평가 최다 앱 (KR): [편한가계부](https://apps.apple.com/kr/app/%ED%8E%B8%ED%95%9C%EA%B0%80%EA%B3%84%EB%B6%80/id560481810?uo=4) - 87,941 평가 수, 평점 4.81, 무료

**포화도 51.5/100 - 공간이 얼마나 붐비는가**

| 신호 | 값 | 점수 | 가중치 | 근거 |
|---|---|---|---|---|
| GitHub 폭 | 20개 저장소 | 0.36 | 0.26 | 기준 검색구의 GitHub total_count |
| GitHub 깊이 | 2 스타 (최고 저장소) | 0.11 | 0.20 | 최다 스타 저장소의 stargazers_count |
| Hacker News 언급량 | 0건 스토리 | 0.00 | 0.14 | 기준 검색구(따옴표)의 Algolia nbHits |
| App Store 존재 | 20개 앱 | 1.00 | 0.16 | iTunes resultCount (--limit에서 잘림) |
| App Store 견인력 | 87,941건 평가 (최고 앱) | 1.00 | 0.24 | 최다 평가 앱의 userRatingCount |

**실수요 신호 27/100 - 수요가 얼마나 증명됐는가**

| 신호 | 값 | 점수 | 가중치 | 근거 |
|---|---|---|---|---|
| GitHub 견인력 | 2 스타 (최고 저장소) | 0.11 | 0.22 | 최다 스타 저장소의 stargazers_count |
| GitHub 최근 활동 | 최근 365일 내 푸시 20% | 0.20 | 0.22 | 반환된 저장소들의 pushed_at |
| Hacker News 관여도 | 0 포인트+댓글 (최고 스토리) | 0.00 | 0.18 | 최고 관여 스토리의 points + num_comments |
| App Store 견인력 | 87,941건 평가 (최고 앱) | 1.00 | 0.20 | 최다 평가 앱의 userRatingCount |
| 수익화 근거 | 유료 앱 0개 | 0.00 | 0.18 | 반환된 앱 중 iTunes price > 0 |

직접 이름 일치: 0 (GitHub, 영수증 관리)

## 2. 기존 경쟁 제품과 오픈소스 대안

### GitHub - 20개 저장소 일치 "영수증 관리"
| 저장소 | 스타 | 최근 푸시 | 무엇을 하는가 |
|---|---|---|---|
| [keewon/all_your_receipt](https://github.com/keewon/all_your_receipt) | 2 | 2013-01-31 | 회사 제출용 영수증 관리 사이트 |
| [kookmin-sw/capstone-2022-03](https://github.com/kookmin-sw/capstone-2022-03) | 1 | 2024-07-10 | 여기모영 : 회비 + 영수증 관리 어플리케이션 |
| [Junseung0526/java-settlement-app-backend](https://github.com/Junseung0526/java-settlement-app-backend) | 1 | 2025-12-10 | 이 프로젝트는 복잡한 정산 시나리오를 처리할 수 있는 N빵(더치페이) 백엔드 서버입니다. 그룹 관리, 정산 생성, 영수증 관리 및 고급 정산 계산 기능을 제공합니다. |
| [jamesman0425/yuniapp](https://github.com/jamesman0425/yuniapp) | 0 | 2025-10-07 | 영수증 관리 |
| [89Explorer/ReceiptMind](https://github.com/89Explorer/ReceiptMind) | 0 | 2025-07-08 | 영수증 관리 어플 |

_source: `https://api.github.com/search/repositories?q=%22%EC%98%81%EC%88%98%EC%A6%9D+%EA%B4%80%EB%A6%AC%22+in%3Aname%2Cdescription&sort=stars&order=desc&per_page=5`_

### Hacker News - 0건의 스토리 일치 "영수증 관리"
_일치하는 기록이 없습니다._

_source: `https://hn.algolia.com/api/v1/search?query=%22%EC%98%81%EC%88%98%EC%A6%9D+%EA%B4%80%EB%A6%AC%22&tags=story&hitsPerPage=20`_

### App Store (KR) - 20개 앱 "영수증 관리"
| 앱 | 평점 | 평가 수 | 가격 |
|---|---|---|---|
| [Recitto - 레시또](https://apps.apple.com/kr/app/recitto-%EB%A0%88%EC%8B%9C%EB%98%90/id6754004408?uo=4) | 5.00 | 3 | 무료 |
| [희나꼬 지출기입장](https://apps.apple.com/kr/app/%ED%9D%AC%EB%82%98%EA%BC%AC-%EC%A7%80%EC%B6%9C%EA%B8%B0%EC%9E%85%EC%9E%A5/id564479269?uo=4) | 4.29 | 14,245 | 무료 |
| [ReceiptOrg: 영수증 관리 앱](https://apps.apple.com/kr/app/receiptorg-%EC%98%81%EC%88%98%EC%A6%9D-%EA%B4%80%EB%A6%AC-%EC%95%B1/id6755210478?uo=4) | 0.00 | 0 | 무료 |
| [영수증 관리 - ReceiptScan](https://apps.apple.com/kr/app/%EC%98%81%EC%88%98%EC%A6%9D-%EA%B4%80%EB%A6%AC-receiptscan/id6760920378?uo=4) | 0.00 | 0 | 무료 |
| [인보이스 견적서 만들기 - 송장 영수증 관리](https://apps.apple.com/kr/app/%EC%9D%B8%EB%B3%B4%EC%9D%B4%EC%8A%A4-%EA%B2%AC%EC%A0%81%EC%84%9C-%EB%A7%8C%EB%93%A4%EA%B8%B0-%EC%86%A1%EC%9E%A5-%EC%98%81%EC%88%98%EC%A6%9D-%EA%B4%80%EB%A6%AC/id6742453082?uo=4) | 0.00 | 0 | 무료 |
| [가계부 - 예산 및 재무 관리자](https://apps.apple.com/kr/app/%EA%B0%80%EA%B3%84%EB%B6%80-%EC%98%88%EC%82%B0-%EB%B0%8F-%EC%9E%AC%EB%AC%B4-%EA%B4%80%EB%A6%AC%EC%9E%90/id1320730220?uo=4) | 4.78 | 11,732 | 무료 |
| [고위드 - 한도 높은 법인 카드·지출관리 서비스](https://apps.apple.com/kr/app/%EA%B3%A0%EC%9C%84%EB%93%9C-%ED%95%9C%EB%8F%84-%EB%86%92%EC%9D%80-%EB%B2%95%EC%9D%B8-%EC%B9%B4%EB%93%9C-%EC%A7%80%EC%B6%9C%EA%B4%80%EB%A6%AC-%EC%84%9C%EB%B9%84%EC%8A%A4/id1531811924?uo=4) | 3.98 | 43 | 무료 |
| [트라비포켓 - 여행 가계부, 여행 경비 관리](https://apps.apple.com/kr/app/%ED%8A%B8%EB%9D%BC%EB%B9%84%ED%8F%AC%EC%BC%93-%EC%97%AC%ED%96%89-%EA%B0%80%EA%B3%84%EB%B6%80-%EC%97%AC%ED%96%89-%EA%B2%BD%EB%B9%84-%EA%B4%80%EB%A6%AC/id673659438?uo=4) | 4.24 | 1,852 | 무료 |

_source: `https://itunes.apple.com/search?term=%EC%98%81%EC%88%98%EC%A6%9D+%EA%B4%80%EB%A6%AC&entity=software&limit=20&country=kr`_

### 함께 시도한 검색어(점수에는 쓰지 않음 · 참고용)

| 검색어 | GitHub 저장소 | HN 스토리 |
|---|---|---|
| 프리랜서 | 140 | 0 |
| 영수증 | 444 | 0 |

### 무료 API로 볼 수 없는 곳 - 직접 확인

| 어디서 | 무엇을 볼까 | 웹 검색어(검색 도구에 그대로 붙여 넣기) |
|---|---|---|
| [Product Hunt](https://www.producthunt.com/) | 같은 약속을 내건 런칭과 투표·댓글 반응 | `site:producthunt.com/products "영수증 관리"` |
| [Disquiet (KR maker community)](https://disquiet.io/products?q=%EC%98%81%EC%88%98%EC%A6%9D+%EA%B4%80%EB%A6%AC) | 한국 메이커가 이미 만들었는지, 반응은 어땠는지 | `site:disquiet.io "영수증 관리"` |
| [BetaList](https://betalist.com/) | 초기 단계 유사 제품 | `site:betalist.com/startups "영수증 관리"` |
| [There's An AI For That](https://theresanaiforthat.com/) | AI 래퍼 제품이 이미 있는지 | `site:theresanaiforthat.com/ai "영수증 관리"` |

## 3. M&A·수익화 현실

**이번 실행에서 확인된 근거**

- App Store: 앱 20개, 유료 0개(가격 > 0), 최다 평가 87,941건
- GitHub: 저장소 20개, 최고 저장소 스타 2개 (GitHub에는 가격 데이터가 없음)

**이번 실행에서 확인 안 됨(무료 API 없음) - 비어 있다고 단정하지 말 것**

- Product Hunt: 사용 불가 - Product Hunt에는 무료·키 없는 검색 API가 없습니다(토큰 필요). 수동 링크와 자체 웹 검색으로 확인하고, 찾은 내용은 직접 확인한 것으로 표시하세요.

| 어디서 | 무엇을 볼까 | 웹 검색어(검색 도구에 그대로 붙여 넣기) |
|---|---|---|
| [Flippa](https://flippa.com/search?query=%EC%98%81%EC%88%98%EC%A6%9D+%EA%B4%80%EB%A6%AC) | 유사 제품의 실제 매물 호가·매출 배수 | `site:flippa.com "영수증 관리"` |
| [Acquire.com](https://acquire.com/marketplaces-for-sale/?q=%EC%98%81%EC%88%98%EC%A6%9D+%EA%B4%80%EB%A6%AC) | SaaS 매물의 ARR 배수 | `site:acquire.com "영수증 관리"` |
| [fello (KR micro-M&A)](https://www.fello.io/) | 한국 소규모 서비스 매물과 인수 수요 | `site:fello.io "영수증 관리"` |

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
- 인앱 구독이 있는 무료 앱은 iTunes API에서 가격 0으로 나옵니다. '유료 앱' 수는 선불 가격만 감지하며 구독 매출은 알 수 없습니다.
- 무료 공개 API가 없는 곳(Product Hunt, BetaList, Disquiet, Flippa, Acquire.com, fello)은 수동 확인 목록으로만 제공하며 점수에 넣지 않았습니다.

### 참고

- GitHub total_count는 한 검색구에 대한 색인 추정치이며 제품 전수 조사가 아닙니다.
- iTunes resultCount는 --limit에서 잘립니다. 시장 규모가 아니라 앱 존재 신호로만 보세요.
- Hacker News nbHits는 제품 수가 아니라 따옴표로 묶은 검색구가 들어간 스토리 수입니다.
- Hacker News 최근성은 전체 결과가 아니라 반환된 관련도 상위 항목 기준입니다.
