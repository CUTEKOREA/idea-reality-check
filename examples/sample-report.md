# Idea Reality Check: AI receipt tracker for freelancers

**Verdict - RED OCEAN**  (reality signal 52/100 · saturation 75.9/100 · duplicate likelihood: high · confidence: high)

_Baseline query: "receipt tracker" · 3 queries · generated 2026-12-08T14:37:43Z_

_Sources answered: GitHub, Hacker News, App Store · failed: none_

## 1. Verdict & saturation signal

"receipt tracker" is saturated: many active, well-trafficked products compete for the same need. A generic entrant has low odds - compete on a specific niche, price, or workflow.

**Key evidence**

- Most-starred repo: [gaigebeckmanChristinaJames/read-receipt-tracker](https://github.com/gaigebeckmanChristinaJames/read-receipt-tracker) - ★ 157, last push 2026-11-13
- Most-rated app (US): [Intuit QuickBooks for Business](https://apps.apple.com/us/app/intuit-quickbooks-for-business/id584606479?uo=4) - 282,828 ratings, rating 4.74, Free
- Most-engaged HN story: [Why hasn't anyone built a receipt tracker app to verify restaurant tips?](https://news.ycombinator.com/item?id=43462922) - 1 points, 10 comments, 2025-03-24

**Saturation 75.9/100 - how crowded the space is**

| Signal | Value | Score | Weight | Basis |
|---|---|---|---|---|
| GitHub breadth | 901 repos | 0.80 | 0.26 | GitHub total_count for the quoted baseline phrase |
| GitHub depth | 157 stars (top repo) | 0.51 | 0.20 | stargazers_count of the most-starred match |
| Hacker News volume | 4 stories | 0.35 | 0.14 | Algolia nbHits for the quoted baseline phrase |
| App Store presence | 18 apps returned | 1.00 | 0.16 | iTunes resultCount (capped by --limit) |
| App Store traction | 282,828 ratings (top app) | 1.00 | 0.24 | userRatingCount of the most-rated match |

**Reality signal 52/100 - how much demand is proven**

| Signal | Value | Score | Weight | Basis |
|---|---|---|---|---|
| GitHub traction | 157 stars (top repo) | 0.51 | 0.22 | stargazers_count of the most-starred match |
| GitHub momentum | 60% of top repos pushed in the last 365 days | 0.60 | 0.22 | pushed_at of the returned repositories |
| Hacker News engagement | 11 points+comments (top story) | 0.44 | 0.18 | points + num_comments of the most-engaged story |
| App Store traction | 282,828 ratings (top app) | 1.00 | 0.20 | userRatingCount of the most-rated match |
| Monetization evidence | 0 paid apps found | 0.00 | 0.18 | iTunes price > 0 among returned apps |

Direct name matches: 4 (GitHub, receipt tracker)

## 2. Existing competitors & OSS alternatives

### GitHub - 901 repositories matching "receipt tracker"
| Repository | Stars | Last push | What it does |
|---|---|---|---|
| [gaigebeckmanChristinaJames/read-receipt-tracker](https://github.com/gaigebeckmanChristinaJames/read-receipt-tracker) | 157 | 2026-11-13 | 轻量级消息已读追踪服务（Python + C++ 双实现），供 WeKit / WAuxiliary / WuYu / HChat 等第三方微信模块对接；支持 Termux / Linux / Docker / Render 私人部署，Apache-2.0 |
| [chasehuang/japan-receipt-tracker-stack](https://github.com/chasehuang/japan-receipt-tracker-stack) | 82 | 2026-03-28 | 用 AI 辨識日文收據的旅行記帳工具（技術架構） |
| [Alan01252/receiptstracker](https://github.com/Alan01252/receiptstracker) | 13 | 2012-07-27 | A receipt tracking application based on the Yii framework. |
| [micdm/receipt-tracker](https://github.com/micdm/receipt-tracker) | 8 | 2022-12-08 | Складываем в базу чеки из магазинов, чтобы собирать статистику по ценам. |
| [tdtgit/PersonalAccountant](https://github.com/tdtgit/PersonalAccountant) | 8 | 2026-10-14 | PersonalAccountant centralizes receipt tracking by forwarding transaction emails from multiple accounts to one platform. It extracts key details, sends real-ti… |

_source: `https://api.github.com/search/repositories?q=%22receipt+tracker%22+in%3Aname%2Cdescription&sort=stars&order=desc&per_page=5`_

### Hacker News - 4 stories matching "receipt tracker"
| Story | Points | Comments | Date |
|---|---|---|---|
| [Avows – HSA/FSA receipt tracker that runs in the browser](https://news.ycombinator.com/item?id=48113082) | 2 | 2 | 2026-05-12 |
| [Why hasn't anyone built a receipt tracker app to verify restaurant tips?](https://news.ycombinator.com/item?id=43462922) | 1 | 10 | 2025-03-24 |
| [AI Receipt Tracker – AI takes your receipt photos and PDFs and extracts details](https://news.ycombinator.com/item?id=40795920) | 1 | 0 | 2024-06-26 |
| [Show HN: OS Receipt reader with Subconscious agents and Reducto document parsing](https://news.ycombinator.com/item?id=46965619) | 1 | 0 | 2026-02-10 |

_source: `https://hn.algolia.com/api/v1/search?query=%22receipt+tracker%22&tags=story&hitsPerPage=20`_

### App Store (US) - 18 apps for "receipt tracker"
| App | Rating | Ratings | Price |
|---|---|---|---|
| [SimplyWise: Receipts, Expenses](https://apps.apple.com/us/app/simplywise-receipts-expenses/id1538521095?uo=4) | 4.85 | 38,880 | Free |
| [Expensify - Travel & Expense](https://apps.apple.com/us/app/expensify-travel-expense/id471713959?uo=4) | 4.63 | 158,854 | Free |
| [Receipt Scanner・Track Expenses](https://apps.apple.com/us/app/receipt-scanner-track-expenses/id1550270774?uo=4) | 4.62 | 3,861 | Free |
| [Smart Receipts: Expenses & Tax](https://apps.apple.com/us/app/smart-receipts-expenses-tax/id905698613?uo=4) | 4.76 | 12,884 | Free |
| [Receipt Tracker - Synceipt](https://apps.apple.com/us/app/receipt-tracker-synceipt/id6759006377?uo=4) | 5.00 | 1 | Free |
| [Traksy - Receipt Tracker](https://apps.apple.com/us/app/traksy-receipt-tracker/id6807452598?uo=4) | 0.00 | 0 | Free |
| [Foreceipt Receipt Tracker App](https://apps.apple.com/us/app/foreceipt-receipt-tracker-app/id721048897?uo=4) | 4.67 | 6,669 | Free |
| [QuickReceipts Smart Scanner](https://apps.apple.com/us/app/quickreceipts-smart-scanner/id1484095338?uo=4) | 4.81 | 1,806 | Free |

_source: `https://itunes.apple.com/search?term=receipt+tracker&entity=software&limit=20&country=us`_

### Other queries tried (not used for scoring; shown for transparency)

| Query | GitHub repos | HN stories |
|---|---|---|
| freelancers | 50,134 | 4,019 |
| tracker | 2,499,042 | 41,927 |

### Not covered by a free API - check by hand

| Where | What to look for | Web search (paste into your search tool) |
|---|---|---|
| [Product Hunt](https://www.producthunt.com/) | Launches with the same promise; votes and comments show appetite. | `site:producthunt.com/products "receipt tracker"` |
| [Disquiet (KR maker community)](https://disquiet.io/products?q=receipt+tracker) | Korean makers building the same thing, and how the community reacted. | `site:disquiet.io "receipt tracker"` |
| [BetaList](https://betalist.com/) | Early-stage products with the same positioning. | `site:betalist.com/startups "receipt tracker"` |
| [There's An AI For That](https://theresanaiforthat.com/) | Whether an AI wrapper already does this. | `site:theresanaiforthat.com/ai "receipt tracker"` |

## 3. M&A / monetization reality

**Verified in this run**

- App Store: 18 apps returned, 0 paid (price > 0), most-rated has 282,828 ratings
- GitHub: 901 repos, top repo 157 stars (GitHub exposes no pricing data)

**Not verified here (no free API) - do not assume it is empty**

- Product Hunt: unavailable - Product Hunt has no free, key-less search API; a token is required. Use the manual link and your own web search, and mark what you find as manually verified.

| Where | What to look for | Web search (paste into your search tool) |
|---|---|---|
| [Flippa](https://flippa.com/search?query=receipt+tracker) | Asking prices and revenue multiples for similar listings. | `site:flippa.com "receipt tracker"` |
| [Acquire.com](https://acquire.com/marketplaces-for-sale/?q=receipt+tracker) | SaaS listings and their ARR multiples. | `site:acquire.com "receipt tracker"` |
| [fello (KR micro-M&A)](https://www.fello.io/) | Korean micro-M&A listings and buyer demand. | `site:fello.io "receipt tracker"` |

## 4. Pivot / wedge angles

> This section is intentionally left to the agent: fill it from sections 1-3, never from imagination.

1. 
2. 
3. 

_The CLI does not invent strategy. Derive 3 wedges from the evidence above - each one must name the competitor it escapes and the user segment it wins._

## 5. Cheapest 48-hour validation experiment

> This section is intentionally left to the agent: fill it from sections 1-3, never from imagination.

_Design one experiment that can run in 48 hours for under $100, using the words and channels above; state the pass/fail threshold before starting._

---

### Method & limits

- Only free, key-less public APIs are used: GitHub search, Hacker News (Algolia), the iTunes Search API, and the npm registry. Nothing is scraped.
- A 0 does not mean "no market". It means this index returned nothing for this query; physical products, services, and B2B workflows are often invisible here.
- resultCount and total_count are search-index numbers, not revenue, users, or market size. No free source in this run reports revenue, MAU, or pricing pages.
- Scores are a deterministic function of the counts shown in this report. Change --limit or --keywords and the numbers change; nothing is a prediction of success.
- A free app with in-app subscriptions shows price 0 in the iTunes API: 'paid apps' detects upfront pricing only, never subscription revenue.
- Sources without a free public API (Product Hunt, BetaList, Disquiet, Flippa, Acquire.com, fello) are listed as manual checks and were NOT counted in the score.

### Notes

- GitHub total_count is a search-index estimate for one quoted phrase, not a census of products.
- iTunes resultCount is capped by --limit; treat it as presence of apps, not as market size.
- Hacker News nbHits counts stories that contain the quoted phrase, not products.
- Algolia flagged the Hacker News count for "freelancers", "tracker" as approximate (exhaustive nbHits=false), so that total can shift between runs.
- Hacker News recency is measured across the returned relevance hits, not the full result set.
