# 아이디어 실현성 점검: 대학생 중고 교재 거래

**판정 - 블루오션 (BLUE OCEAN)**  (실수요 신호 22/100 · 포화도 9.6/100 · 중복 가능성: 낮음 · 신뢰도: 보통)

_기준 검색어: "교재 거래" · 검색어 3개 · 생성 2026-12-08T23:37:51Z_

> 실제로 판정한 범위: "교재 거래". 점수에 쓴 검색에 들어가지 않은 아이디어의 단어: "대학생", "중고". 가져온 결과 중 6건이 "대학생", "중고"을(를) 언급합니다(관련성 열 참고).

_응답한 출처: GitHub, Hacker News, App Store · 실패: 없음_

## 1. 판정과 포화 신호

"교재 거래"(으)로 공개된 직접 경쟁 제품이 거의 없습니다. 열린 공간일 수 있지만, 경쟁자가 없다는 것은 수요가 아직 증명되지 않았다는 뜻이기도 합니다. 실수요 신호도 낮습니다(경쟁 부재 + 반응 부재 = 미검증 시장일 가능성).

**핵심 근거**

- 스타 최다 저장소: [pknu-wap/Y-NOT-Project](https://github.com/pknu-wap/Y-NOT-Project) - ★ 1, 최근 푸시 2024-06-07, 관련성 직접 - "부경대생을 위한 중고 교재 거래 플랫폼 앱 개발"
- 평가 최다 앱 (KR): [동네북 - 동네 중고책 거래](https://apps.apple.com/kr/app/%EB%8F%99%EB%84%A4%EB%B6%81-%EB%8F%99%EB%84%A4-%EC%A4%91%EA%B3%A0%EC%B1%85-%EA%B1%B0%EB%9E%98/id6820444356?uo=4) - 평가 1건, 평점 5.00, 무료, 관련성 인접 - "동네북은 중고 책과 캐릭터 카드를 사고파는 앱이에요. ■ 바코드로 간편하게 등록 책 뒷면 바코드를 찍으면 제목, 저자, 표지가 자동으로 채워져…"

**포화도 9.6/100 - 공간이 얼마나 붐비는가** (측정된 가중치 100%)

| 신호 | 값 | 점수 | 가중치 | 근거 |
|---|---|---|---|---|
| GitHub 폭 | 3개 저장소 | 0.16 | 0.22 | 기준 검색구의 GitHub total_count |
| GitHub 자리 잡은 저장소 | 스타 100+ 저장소 0개 | 0.00 | 0.14 | 반환 저장소 중 무관·보관 제외, 스타 100개 이상 (3개 = 만점) |
| Hacker News 언급량 | 0건 스토리 | 0.00 | 0.14 | 기준 검색구(따옴표)의 Algolia nbHits |
| App Store 존재 | 관련 앱 3개 | 0.30 | 0.20 | 반환된 앱 중 무관이 아닌 앱 (10개 = 만점) |
| App Store 자리 잡은 앱 | 평가 1,000+ 앱 0개 | 0.00 | 0.30 | 관련 앱 중 userRatingCount 1,000건 이상 (5개 = 만점) |

**실수요 신호 22/100 - 수요가 얼마나 증명됐는가** (측정된 가중치 82%)

| 신호 | 값 | 점수 | 가중치 | 근거 |
|---|---|---|---|---|
| GitHub 견인력 | 1 스타 (최고 저장소) | 0.07 | 0.22 | 최다 스타 저장소의 stargazers_count |
| GitHub 최근 활동 | 최근 365일 내 푸시 67% | 0.67 | 0.22 | 반환된 저장소들의 pushed_at |
| Hacker News 관여도 | 0 포인트+댓글 (최고 스토리) | 0.00 | 0.18 | 최고 관여 스토리의 points + num_comments |
| App Store 견인력 | 1건 평가 (최고 앱) | 0.07 | 0.20 | 최다 평가 앱의 userRatingCount |
| 수익화 근거 | 유료 앱 0개 - 측정 불가(무료+구독 앱도 가격 0으로 표시) · 가중치는 다른 신호로 재분배 | n/a | 0.18 | 반환된 앱 중 iTunes price > 0 |

직접 이름 일치: 0 (GitHub, 교재 거래)

## 2. 기존 경쟁 제품과 오픈소스 대안

_관련성은 아이디어와의 단어 겹침 규칙입니다. 직접 = 검색어의 모든 단어를 담음, 인접 = 아이디어의 다른 단어를 공유, 미확인 = 규칙이 읽을 수 없는 문자로 된 설명(점수에는 포함), 무관 = 목록에는 보이지만 모든 점수와 핵심 근거에서 제외._

- App Store: 반환된 4건 중 1건은 무관으로 판정해 점수에서 뺐습니다

### GitHub - 3개 저장소 일치 "교재 거래"
| 저장소 | 스타 | 최근 푸시 | 관련성 | 무엇을 하는가 |
|---|---|---|---|---|
| [pknu-wap/Y-NOT-Project](https://github.com/pknu-wap/Y-NOT-Project) | 1 | 2024-06-07 | 직접 | 부경대생을 위한 중고 교재 거래 플랫폼 앱 개발 |
| [HSW-03/campus-books](https://github.com/HSW-03/campus-books) | 0 | 2026-12-01 | 직접 | 캠퍼스 중고 교재 거래 플랫폼 |
| [samu9nai/hongbookstore](https://github.com/samu9nai/hongbookstore) | 0 | 2026-10-29 | 직접 | 홍익대 중고 교재 거래 플랫폼 홍책방의 개인 고도화 프로젝트 (원본: HongikBookStore/HongBookStore) |

_source: `https://api.github.com/search/repositories?q=%22%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98%22+in%3Aname%2Cdescription+archived%3Afalse&sort=stars&order=desc&per_page=5` · [이 검색 열기](https://github.com/search?q=%22%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98%22+in%3Aname%2Cdescription+archived%3Afalse&type=repositories&s=stars&o=desc)_

### Hacker News - 0건의 스토리 일치 "교재 거래"
_일치하는 기록이 없습니다._

_source: `https://hn.algolia.com/api/v1/search?query=%22%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98%22&tags=story&hitsPerPage=20` · [이 검색 열기](https://hn.algolia.com/?query=%22%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98%22&type=story&sort=byPopularity&dateRange=all)_

### App Store (KR) - 4개 앱 "교재 거래"
| 앱 | 평점 | 평가 수 | 가격 | 관련성 |
|---|---|---|---|---|
| [동네북 - 동네 중고책 거래](https://apps.apple.com/kr/app/%EB%8F%99%EB%84%A4%EB%B6%81-%EB%8F%99%EB%84%A4-%EC%A4%91%EA%B3%A0%EC%B1%85-%EA%B1%B0%EB%9E%98/id6820444356?uo=4) | 5.00 | 1 | 무료 | 인접 |
| [koket(코켓)](https://apps.apple.com/kr/app/koket-%EC%BD%94%EC%BC%93/id6806538651?uo=4) | 0.00 | 0 | 무료 | 직접 |
| [HelloPDF - PDF 스캐너](https://apps.apple.com/kr/app/hellopdf-pdf-%EC%8A%A4%EC%BA%90%EB%84%88/id1508862361?uo=4) | 0.00 | 0 | 무료 | 무관 |
| [Kschool](https://apps.apple.com/kr/app/kschool/id6809401839?uo=4) | 0.00 | 0 | 무료 | 인접 |

_source: `https://itunes.apple.com/search?term=%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98&entity=software&limit=20&country=kr` · [이 검색 열기](https://itunes.apple.com/search?term=%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98&entity=software&limit=20&country=kr)_

### 함께 시도한 검색어(점수에는 쓰지 않음 · 참고용)

| 검색어 | GitHub 저장소 | HN 스토리 |
|---|---|---|
| 중고 교재 | 5 | 0 |
| 대학생 중고 | 2 | 0 |

### 무료 API로 볼 수 없는 곳 - 직접 확인

| 어디서 | 무엇을 볼까 | 웹 검색어(검색 도구에 그대로 붙여 넣기) |
|---|---|---|
| [Product Hunt](https://www.producthunt.com/) | 같은 약속을 내건 런칭과 투표·댓글 반응 | `site:producthunt.com/products "교재 거래"` |
| [Disquiet (KR maker community)](https://disquiet.io/products?q=%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98) | 한국 메이커가 이미 만들었는지, 반응은 어땠는지 | `site:disquiet.io "교재 거래"` |
| [BetaList](https://betalist.com/) | 초기 단계 유사 제품 | `site:betalist.com/startups "교재 거래"` |
| [There's An AI For That](https://theresanaiforthat.com/) | AI 래퍼 제품이 이미 있는지 | `site:theresanaiforthat.com/ai "교재 거래"` |

## 3. M&A·수익화 현실

**이번 실행에서 확인된 근거**

- App Store: 앱 4개, 유료 0개(가격 > 0), 최다 평가 1건
  가격 0이 '아무도 돈을 안 낸다'는 뜻은 아닙니다. 인앱 구독은 이 API에 보이지 않으므로 유료 앱 0개는 '수익화 없음'이 아니라 '측정 불가'로 표시합니다.
- GitHub: 저장소 3개, 최고 저장소 스타 1개 (GitHub에는 가격 데이터가 없음)

**이번 실행에서 확인 안 됨(무료 API 없음) - 비어 있다고 단정하지 말 것**

- Product Hunt: 사용 불가 - Product Hunt에는 무료·키 없는 검색 API가 없습니다(토큰 필요). 수동 링크와 자체 웹 검색으로 확인하고, 찾은 내용은 직접 확인한 것으로 표시하세요.

| 어디서 | 무엇을 볼까 | 웹 검색어(검색 도구에 그대로 붙여 넣기) |
|---|---|---|
| [Flippa](https://flippa.com/search?query=%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98) | 유사 제품의 실제 매물 호가·매출 배수 | `site:flippa.com "교재 거래"` |
| [Acquire.com](https://acquire.com/marketplaces-for-sale/?q=%EA%B5%90%EC%9E%AC+%EA%B1%B0%EB%9E%98) | SaaS 매물의 ARR 배수 | `site:acquire.com "교재 거래"` |
| [fello (KR micro-M&A)](https://www.fello.io/) | 한국 소규모 서비스 매물과 인수 수요 | `site:fello.io "교재 거래"` |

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
- GitHub은 한국어 텍스트를 거의 색인하지 않아 "교재 거래"의 GitHub 수치로는 오픈소스 경쟁을 판단하기 어렵습니다. GitHub 관점은 영어 --keywords로 다시 실행해 보세요.

---

**다음 한 걸음:** 만들기 전에 이 문제를 겪는 사람 다섯 명을 찾아 지금 어떻게 해결하는지 물어보세요. 경쟁자가 없다는 것만으로는 수요가 증명되지 않습니다.

_SKILL.md를 설치한 에이전트(Claude Code·Codex·Cursor)에 이 보고서를 붙이면 이 근거로 4·5절을 채웁니다._
