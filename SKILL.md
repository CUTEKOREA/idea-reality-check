---
name: idea-reality-check
description: Validate a product idea against live evidence before anyone builds it. Extracts search keywords (English + Korean), queries free public APIs (GitHub, Hacker News, App Store, npm) for existing competitors and paid alternatives, scores market saturation and verified demand, then writes a five-part reality check with differentiation wedges and a 48-hour validation experiment. Use when someone asks whether an idea already exists, is worth building, who else is doing it, how crowded a market is, or asks for idea validation, competitor research, or a market reality check.
---

# Idea Reality Check

Turn "is this idea worth building?" into a report built on retrieved numbers instead of recalled ones.

The bundled CLI does the part a language model cannot do honestly: it fetches real competitor data and refuses to fill gaps with plausible numbers. You do the part a script cannot: judge what the numbers mean for this person, and design the next experiment.

## When to use this

Trigger it when the user:

- asks "does this exist?", "is this worth building?", "who else is doing this?", "is this too late?", "validate this idea"
- describes a new product, side project, app, or service and wants to know if there is a market
- asks for competitor research on a concept that is not yet built
- asks you to evaluate someone else's pitch or a startup idea from a screenshot or article

It is cheap (3–8 seconds, no API keys) and it is worth running even when the user only asks casually, because the alternative is answering from memory.

Do **not** use it for an existing product's live pricing or a market-size/TAM estimate: no free source in this tool reports revenue, MAU, or market size, and the report says so.

## Hard rules (non-negotiable)

1. **Every competitor, star count, rating, price, and date in your report must come from this run's CLI output or a page you actually opened in this session** — with its URL. No exceptions.
2. **Never invent a number and never round it into a new claim.** If a source failed, write `unverified` and state why. "Around 5,000 stars" when you saw 157 is a fabrication.
3. **Absence of results is not absence of competitors.** Write "no matches in these indexes", never "nobody is doing this". Pair it with the index limitation that applies (GitHub has weak coverage of consumer services; App Store only covers iOS).
4. **Do not add counts across keywords.** `total_count` for "receipt tracker" and for "receipt" are different queries; the report already shows each one separately.
5. **Sections 4 and 5 are your judgment, but each claim must point at an evidence row.** A wedge that does not name the competitor it escapes and the segment it wins is a slogan.
6. **Do not invent URLs** for Product Hunt, BetaList, Disquiet, There's An AI For That, Flippa, Acquire.com, or fello. Use the manual links the report prints. If you search or browse and find a real listing, cite that exact URL and mark it `manually verified (<date>)`. A URL you only saw in a search snippet, without opening the page, is `seen in search, not opened`.
7. **Product Hunt has no free search API.** If you could not open it, say "not verified", not "no launches found".
8. If the CLI exits 3 (no source answered), the correct output is a report that says the check could not be completed, plus what to retry. Not a guess.

## Paths

`<skill-dir>` below is the folder that contains this `SKILL.md` — for example `.claude/skills/idea-reality-check`. If your working directory is the repository root, plain `scripts/check.py` works too. Run `python3 <skill-dir>/scripts/check.py --version` once to confirm the path before relying on it.

## Workflow

### Step 1 — Read the idea like a competitor would

Write three lines before searching:

- **Core problem** — the job the user is hiring this product to do.
- **Target user** — who feels the pain most sharply (segment, context, frequency).
- **"Already exists" means** — what a duplicate would look like: a repo, an app, a paid tool, or a service? This decides which sources matter.

Then derive **3–5 search keywords**:

- Prefer the noun phrase a maker would actually name the product (`receipt tracker`, `menu planner`), not the benefit sentence (`save time on expenses`).
- If the user writes in Korean, or the market is Korea, add the Korean equivalent and search both (Korean phrases mostly help the KR App Store and Disquiet, not GitHub).
- Keep one broad word (`receipt`) and one narrow phrase (`receipt tracker`) so the report can show the category around the idea.
- If the idea is a developer tool, add `--dev` to check npm/PyPI name collisions.
- The extractor already avoids the usual traps: it never glues words across "for/with/위한" (`tracker for freelancers` does not become `tracker freelancers`), reads Korean phrases from the end because Korean is head-final (`동네 카페 재고 관리` → `재고 관리`), puts phrases made of generic heads or ending in a lookup verb last (`운영 관리`, `단가 확인`), strips particles only when they agree with the final consonant (`전문가` stays `전문가`), and drops verb forms (`사는`, `받은`). If the first keyword still is not the thing a maker would name the product, override with `--keywords`.

Do not stall on clarifying questions: state your reading of the idea in one line and proceed. If two readings differ materially, run both keyword sets and compare — cheaper than a round trip.

### Step 2 — Gather live evidence

```bash
python3 <skill-dir>/scripts/check.py "<the idea or keywords>" --json --timeout 15
```

Useful variants:

```bash
# explicit keywords (recommended when extraction is poor)
python3 <skill-dir>/scripts/check.py --keywords "invoice ocr,receipt scanner,expense capture" --json

# Korea: KR storefront, Korean report
python3 <skill-dir>/scripts/check.py "프리랜서 경비 정리" --lang ko --json

# developer tool: npm/PyPI name checks
python3 <skill-dir>/scripts/check.py "CLI that parses bank statements" --dev --json

# human-readable report (same data, Markdown)
python3 <skill-dir>/scripts/check.py "menu planner for couples" --pretty
```

Read the JSON in this order:

| Field | Why it matters |
|---|---|
| `baseline.keyword` | The query the scores are based on; quote it in your report |
| `scope.left_out`, `scope.niche_on_hold` | Words of the idea the scored search did not include ("couples"). If `niche_on_hold` is true, say the verdict covers the general category and the niche is not judged yet |
| `verdict.saturation_tier` | `BLUE OCEAN` / `FILLING UP` / `CROWDED` / `RED OCEAN` / `UNKNOWN` |
| `verdict.saturation_score`, `verdict.reality_signal` | 0–100 each; `null` means no evidence |
| `verdict.duplicate_likelihood`, `verdict.confidence` | `high`/`medium`/`low`/`unverified`, and how much weight the evidence carries |
| `components.*` | Which signals produced the score — cite these instead of re-deriving |
| `items[].relevance`, `items[].relevance_reason` | Fit of each row to the idea: `direct` / `adjacent` / `unrelated` / `unverified`. `unrelated` rows counted toward no score; never cite one as a competitor. `unverified` (description in another script) is scored; open it before naming it |
| `verdict.coverage` | Share of score weight actually measured. Monetization is `null` (not measurable) when every app shows price 0, because subscriptions are invisible |
| `sources.github.queries[].items[]` | Real repos with stars, `pushed_at`, URL |
| `sources.hackernews.queries[].items[]` | Real stories with points, comments, URL |
| `sources.appstore.queries[].items[]` | Real apps with ratings, rating counts, price, URL |
| `sources.package_names` | npm/PyPI names already taken |
| `manual_checks[]` | Sites a free API cannot cover: `url` (real entry point), `web_search` (site-restricted query), `record` (fields to copy), `status` (`not_checked` until you check it) |
| `warnings` | Failures, rate limits, and caveats you must pass on |
| `limits` | The caveats to repeat verbatim in kind |

If GitHub is rate limited (it allows 10 unauthenticated searches/minute), the CLI waits once for the reset GitHub announces (at most 65 s) and retries that query. If it is still limited, the report works on HN + App Store with renormalized weights and lower confidence, and no further GitHub searches are sent in that run. Re-run after a minute with `--cache-dir ~/.cache/idea-reality-check` so the answers that worked are reused, or set `GITHUB_TOKEN`.

Progress lines go to stderr; keep stdout and stderr separate (do not use `2>&1`) when you parse `--json`. If you have a time budget, pass `--deadline 30`: requests that would start later are skipped and `input.partial` is true.

Hacker News and GitHub both search the baseline as a quoted phrase. An unquoted Algolia count is an estimate that moved from 248 to 495 between two runs of the same query; quoted phrases usually come back exhaustive, but not always. If `count_is_approximate` is true on a query, quote that number as approximate.

### Step 2b — Fill the blind spots (only if you have a web search or browse tool)

The free APIs cannot see Product Hunt, Disquiet, BetaList, There's An AI For That, Flippa, Acquire.com, or fello. For each entry in `manual_checks`:

1. Run its `web_search` string (`site:producthunt.com/products "receipt tracker"`) in your search tool. Do not rewrite it into a broader query: it is site- and phrase-restricted on purpose.
2. Open at most the top 3 results that look like listings. Skip results you cannot open.
3. For each opened page, copy only the fields in `record` (e.g. launch date, upvotes, asking price as listed) plus the exact URL and today's date.
4. Mark the site `manually verified`, `searched, no matching listing`, or `not checked (no search tool / blocked)`. Never `no results` without having searched.
5. Keep these rows out of the scores. They go in sections 2 and 3 of your report, labelled as manually checked.

Order of priority: the M&A sites (Flippa, Acquire.com, fello) only matter if the user asks about money or exit; Disquiet and fello matter most when the market is Korea; Product Hunt and BetaList matter for consumer and prosumer software; There's An AI For That for anything sold as AI. Spend at most 5 searches total unless the user asks for a deep check.

### Step 3 — Read the verdict; do not recompute it

- **Saturation** says how crowded the space is. **Reality signal** says whether anyone has shown real demand. They are different questions, and a report that conflates them is wrong.
- `UNKNOWN` + `confidence: none` → say the check failed, list which sources failed, and offer to retry.
- `confidence: low` or `medium` → say so explicitly. A verdict off one source is a hint, not a finding.
- A warning like *"Broader adjacent query 'expense tracker' matches 12,000 repositories versus 42"* means the idea may sit inside a much larger category. Mention it — it is usually the most useful sentence in the report.
- `github_direct_matches` > 0 means someone already uses that exact name. Say which one.

### Step 4 — Write the five-part report

Use the user's language (Korean if they write Korean). Keep tables. Every row carries a URL.

**① Verdict & saturation signal**
The tier, the three numbers, one sentence of why, and what evidence would change the verdict (e.g. "if the top two repos were abandoned before 2024, this is a graveyard, not a market").

**② Existing competitors & OSS alternatives**
Top 3–5 per source with: name + link, stars or ratings, last update, and one line on what it actually does and where the gap is. Call out direct name matches separately. State which manual-check sites you opened and which you did not.

**③ M&A / monetization reality**
What prices, ratings, and usage say about willingness to pay. What Flippa/Acquire.com/fello show *if you checked them in Step 2b* — with the listing URL, asking price as listed, and the date you opened it. What remains unverified (almost always: revenue, churn, subscription pricing).

**④ Three pivot / wedge angles**
Each one must contain: the competitor it escapes, the segment it wins, the wedge (workflow, price, language, integration, data), and the evidence row that supports it. Example shape:

> **Wedge — tax-season-only freelancers.** Escapes Expensify's team-first onboarding. Wins sole traders in KR who file once a year and need a 한글 세금계산서 export, not a monthly expense dashboard. Evidence: KR storefront returned 19 apps, the most-rated has 353 ratings versus 282,828 in the US — the local niche is thin and visible.

**⑤ Cheapest 48-hour validation experiment**
One experiment, not a list. Include: the exact channel and message (reuse the words the competitors use), the cost (money and hours), the number to hit (e.g. "12 of 40 replies book a call" or "5 pre-orders at ₩9,900"), and what you do on pass and on fail. No "build an MVP and see".

### Step 5 — Deliver without overclaiming

- Lead with the verdict and the single most decisive number.
- Put the caveats in the message, not only in a footnote: this measures public presence, not revenue.
- If the person is about to spend money or quit a job on this, say plainly which parts are evidence and which are inference.
- Offer the next concrete step (browse one competitor's pricing page, run a landing-page test) rather than a summary paragraph.

## Report template

```markdown
# Reality check: <idea>

**Verdict:** <TIER> — saturation <n>/100, reality <n>/100, duplicate likelihood <x>, confidence <y>
**Baseline query:** "<keyword>" · checked at <time> · sources: <ok list> · failed: <list>

## 1. Why this verdict
<2–3 sentences: which signals drove it, what would flip it>

## 2. Who is already here
| Product | Evidence | Last active | Gap |
|---|---|---|---|
| [name](url) | ★ 1,234 | 2026-11 | <one line> |

Direct name matches: <n> — <names or "none">

## 3. Does anyone pay?
<verified prices/ratings; M&A listings if checked; what is unverified>

## 4. Three wedges
1. **<name>** — escapes <competitor>, wins <segment>, because <evidence row>
2. …
3. …

## 5. 48-hour experiment
<channel, message, cost, pass threshold, fail action>

_Method: free public APIs only; counts are search-index numbers, not revenue or market size._
```

## Command reference

```
python3 <skill-dir>/scripts/check.py [IDEA] [--keywords "a,b"] [--lang en|ko|both]
                         [--pretty|--json] [--limit N] [--max-keywords N]
                         [--timeout S] [--deadline S] [--cache-dir DIR]
                         [--dev|--no-dev] [--version]
```

- Exit `0` report produced · `2` bad input or flags · `3` no source answered.
- `GITHUB_TOKEN` (optional) raises GitHub to 30 searches/minute.
- `--json` is the stable interface for agents; `--pretty` is the same data as Markdown.

## Troubleshooting

| Symptom | Meaning | Do |
|---|---|---|
| `rate_limited` in warnings | GitHub 10/min exhausted even after one wait | Wait 60s and re-run with `--cache-dir`, or set `GITHUB_TOKEN`. Report that GitHub was partial. |
| `deadline` status on a query | `--deadline` ran out before it was sent | Say the report is partial; re-run without `--deadline` if time allows |
| Top repo marked `unrelated` | A false friend ("read receipt" for "receipt tracker") | Do not cite it; the scores already exclude it |
| `UNKNOWN` verdict, exit 3 | Nothing answered | Say the check could not run; retry with `--timeout 20`; never guess |
| Korean idea, 1 repo | Korean phrases barely exist on GitHub | Re-run with English keywords via `--keywords` |
| 0 repos, many apps | Consumer product | Normal — say GitHub does not index this kind of product |
| Baseline looks wrong | Extraction guessed badly | Re-run with `--keywords "phrase one,phrase two"` |
| Huge adjacent count | Idea sits in a bigger category | Mention it; that is the finding |
| Korean idea, everything 0 | The KR App Store and quoted HN search found no exact phrase | Try a shorter Korean noun (`--keywords "영수증 관리,영수증"`) and an English pair; report the zero as "no matches in these indexes" |
| `bad_response` status | The API answered 200 without the expected list | Treat as a failure, not as zero results; re-run |
| App `price` or `ratings` is `null` | iTunes omitted that field for the app | Write `unverified` for it; do not read it as free or unrated |

## Example prompts that should trigger this skill

- "I want to build an app that scans receipts for freelancers — is that already a thing?"
- "아이디어 검증 좀 해줘: 동네 카페 재고 관리 앱"
- "Is the AI meeting-notes space too crowded to enter?"
- "Before I spend three months on this, who else is doing it and what do they charge?"
