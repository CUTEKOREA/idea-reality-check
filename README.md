![idea-reality-check — Before you build it, see who already did.](assets/banner.jpg)

[![tests](https://github.com/CUTEKOREA/idea-reality-check/actions/workflows/test.yml/badge.svg)](https://github.com/CUTEKOREA/idea-reality-check/actions/workflows/test.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen) [![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

**English** · [한국어 안내](README.ko.md)

**Before you build it, see who already did.** One command searches GitHub, Hacker News, the App Store, and npm for your idea, scores how crowded the space is, and prints every competitor with the URL it came from.

[![CLI output for "AI receipt tracker for freelancers": RED OCEAN, reality signal 52/100, saturation 75.9/100; 901 GitHub repos, 4 Hacker News stories, 18 App Store apps with the top one at 282,828 ratings](assets/demo.png)](examples/sample-report.md)

<sub>Real run, 2026-12-08. Click for the full evidence report.</sub>

- **No install, no keys.** Python 3.9+ standard library only. Clone and run.
- **No invented numbers.** A source that fails is reported as `unavailable` / `unverified`, never as 0.
- **Made for agents.** `--json` is a stable interface; [`SKILL.md`](SKILL.md) tells Claude Code, Codex, or any agent how to turn it into a five-part reality check.

---

## Quick start

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git
cd idea-reality-check

python3 scripts/check.py "menu planner for couples" --pretty          # full Markdown report
python3 scripts/check.py "프리랜서 경비 정리" --lang ko --pretty         # KR App Store, Korean report
python3 scripts/check.py --keywords "invoice ocr,receipt scanner" --json   # for agents and pipelines
python3 scripts/check.py "CLI that parses bank statements" --dev --pretty  # + npm/PyPI name check
```

> **Korean ideas: pass 2–3 keywords yourself.** The verdict and the App Store search follow the first (baseline) keyword, and automatic extraction from a Korean sentence often lands on a phrase that is too narrow or too broad. Lead with the phrase the category is sold under, and check the English category in a second run:
>
> ```bash
> python3 scripts/check.py --keywords "사장님 매출,식당 관리" --lang ko --pretty            # KR storefront
> python3 scripts/check.py --keywords "restaurant management,restaurant pos" --pretty   # English category
> ```
>
> For `동네 분식집 운영 관리 앱`, the automatic run says `BLUE OCEAN` (baseline `분식집 운영`, almost no matches). The first command finds the KR category leader, 캐시노트 with 13,434 ratings; the second says `RED OCEAN`. Same idea, different market once the keywords name it. The agent workflow in [`SKILL.md`](SKILL.md) does this re-run for you.

| Flag | What it does |
|---|---|
| *(none)* | Short terminal summary |
| `--pretty` | Full evidence report in Markdown |
| `--json` | Same data, machine-readable |
| `--lang en\|ko\|both` | Report language and App Store storefront (US, KR, or both) |
| `--keywords "a,b"` | Your own search phrases (up to 5) instead of automatic extraction |
| `--dev` / `--no-dev` | Force or skip npm/PyPI checks |
| `--limit N` · `--max-keywords N` · `--timeout S` | Results per source (1–20, default 5) · extracted queries (1–5, default 3) · per-request seconds (default 10) |

Exit codes: `0` report produced · `2` bad input or flags · `3` no source answered (report still printed, verdict `UNKNOWN`).

Optional: `GITHUB_TOKEN` raises GitHub search from 10 to 30 requests per minute.

---

## What it checks

| Question | Source | What you get |
|---|---|---|
| Does this already exist? | GitHub Search API | Repository count, top repos by stars, last push date, direct name matches |
| Do people talk about it? | Hacker News (Algolia) | Quoted-phrase story count, points, comments, dates, links |
| Is there an app for it? | Apple iTunes Search API | Apps, ratings, rating counts, price, App Store links |
| Is the name taken? | npm registry + PyPI | Whether `your-idea` is free as a package name (dev tools) |
| Is anyone paying? | iTunes prices | Paid-upfront apps in the category |
| Product Hunt, BetaList, Disquiet, There's An AI For That, Flippa, Acquire.com, fello? | — | No free API. The report prints an entry link, a ready `site:` web search, and the fields to record, for an agent or you to check by hand |

---

## The verdict

Three numbers, all computed from counts printed in the same report:

- **Saturation (0–100)**: how crowded the space is. Inputs: repository breadth, top-repo stars, HN story volume, App Store presence and traction.
- **Reality signal (0–100)**: how much demand has been *shown*. Inputs: repo traction and recent pushes, HN engagement, app rating volume, paid apps.
- **Duplicate likelihood**: `low` / `medium` / `high` / `unverified`, from saturation, top-repo stars, and direct name matches.

Tiers: `BLUE OCEAN` (< 30) → `FILLING UP` (30–54) → `CROWDED` (55–74) → `RED OCEAN` (≥ 75).

High saturation with a low reality signal is the worst case: many attempts, no traction. A blue ocean with a near-zero reality signal is not an opportunity yet. It is an unproven market, and the report says so.

When a source fails (rate limit, timeout, blocked, malformed answer), its weight is spread over the sources that did answer, confidence drops, and the failure is listed. When nothing answers, the verdict is `UNKNOWN`.

---

## Sample output

Real run, trimmed. Full files: [`examples/sample-report.md`](examples/sample-report.md) (Markdown), [`examples/sample-output.json`](examples/sample-output.json) (the same run as JSON), [`examples/sample-report.ko.md`](examples/sample-report.ko.md) (a Korean idea with `--lang ko`).

```markdown
# Idea Reality Check: AI receipt tracker for freelancers

**Verdict - RED OCEAN**  (reality signal 52/100 · saturation 75.9/100 · duplicate likelihood: high · confidence: high)

_Baseline query: "receipt tracker" · 3 queries · generated 2026-12-08T14:37:43Z_

_Sources answered: GitHub, Hacker News, App Store · failed: none_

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

## 4. Pivot / wedge angles
> This section is intentionally left to the agent: fill it from sections 1-3, never from imagination.
```

Sections 4 and 5 (wedges and a 48-hour experiment) are deliberately blank in the CLI output. They are judgment calls: the tool supplies the evidence, and an agent or you writes the strategy from it.

---

## Use it as an agent skill

`SKILL.md` follows the Agent Skills format (`name` + `description` frontmatter) and holds the full workflow: how to read the JSON, the hard rules against invented numbers, how to check the sites a free API cannot reach with a web search tool, and the five-part report template.

**Claude Code**

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git ~/.claude/skills/idea-reality-check   # personal
git clone https://github.com/CUTEKOREA/idea-reality-check.git .claude/skills/idea-reality-check     # per project
```

Then: *"Is this idea worth building? Use idea-reality-check."*

**Codex / other repo-based agents**: clone it into the repo and point `AGENTS.md` at it:

```markdown
## Idea validation
Before proposing or greenlighting a product idea, run:
`python3 .claude/skills/idea-reality-check/scripts/check.py "<idea>" --json`
and base the answer on that JSON. Never invent competitors, star counts, or prices.
```

**Any other agent**: copy the folder into its skills directory and let it read `SKILL.md`. Anything that can run `python3` and read Markdown can use it. A prompt-only agent can paste the *Hard rules* section of `SKILL.md`; it loses the verified numbers but keeps the discipline.

---

## How it works

1. **Extract** up to 5 candidate keywords (3 are queried by default). Two-word phrases come first, single words last. Phrases only join words that were next to each other: `receipt tracker for freelancers` gives `receipt tracker`, never `tracker freelancers`. Category labels (`AI`, `B2B`, `SaaS`, `app`) are dropped.
2. **Korean**: particles are stripped only when they agree with the final consonant (`프리랜서를` → `프리랜서`, but `전문가` stays `전문가`); verb forms are dropped or reduced to their noun (`사는` → dropped, `비교하는` → `비교`), while nouns that only look like particles survive (`매크로`, `신뢰도`, `접근권한`); inside one run of words, phrases are read from the end because Korean is head-final (`동네 카페 재고 관리` → `재고 관리` first), and phrases made only of generic heads or ending in a lookup verb go last (`동네 분식집 운영 관리` → `분식집 운영`, `시장 경매 단가 확인` → `경매 단가`); a Latin term before a Korean noun stays a phrase (`PDF 요약`).
3. **Query** free public APIs: GitHub and Hacker News with the phrase in quotes (Algolia then usually reports an exhaustive count; if it still flags an estimate, the report says so), iTunes, and npm/PyPI when the idea looks technical. After GitHub's first rate-limited answer, no more GitHub requests are sent in that run.
4. **Pick a baseline**: the first phrase that returned GitHub matches (Korean phrases keep extraction order, because GitHub barely indexes Korean). A much broader adjacent query is raised as a warning, never silently substituted.
5. **Score** with fixed, documented weights (`SATURATION_WEIGHTS` / `REALITY_WEIGHTS` in `scripts/check.py`). Same counts → same score.
6. **Report** in Markdown or JSON, with per-source URLs, failures, confidence, and limits. Error bodies are trimmed to the API's first sentence, with account IDs, request IDs, and IP addresses removed before they reach the report.

---

## Why not just ask an LLM?

| | Generic LLM brainstorm | idea-reality-check |
|---|---|---|
| Competitors | Recalled from training data, often stale or invented | Live API results with clickable URLs |
| Star counts, ratings, prices | Plausible numbers, unverifiable | Retrieved numbers, or `unavailable` |
| "Is it crowded?" | Vibes | Deterministic score from published counts |
| Failure | Confident answer anyway | States the failure, lowers confidence, keeps going |
| Repeatability | Different every run | Same evidence → same verdict |
| Korean market | Usually skipped | `--lang ko` (KR storefront, Korean report, Korean-aware keywords) |

The tool cannot tell you whether your idea is *good*. It tells you what already exists and what people pay for, so you can decide with facts instead of a hallucinated market map.

---

## Limits (read these before quoting a number)

- **A zero is not an empty market.** Physical products, services, agencies, and B2B workflows are largely invisible to these APIs.
- **Search counts are not market size.** `total_count`, `resultCount`, and `nbHits` count index matches. None of them is revenue, MAU, or TAM.
- **Paid apps ≠ monetization.** Freemium apps with subscriptions report price 0. The iTunes API exposes no subscription data.
- **GitHub search is fuzzy.** A quoted phrase narrows it, but "tracker" still matches email trackers and BitTorrent trackers.
- **Korean phrases are thin on GitHub and HN.** Add an English pair with `--keywords` for the open-source view.
- **Product Hunt, BetaList, Disquiet, There's An AI For That, Flippa, Acquire.com, and fello have no free search API.** They are listed as manual checks and never scored.
- **Rate limits are real.** GitHub allows 10 unauthenticated searches per minute. Set `GITHUB_TOKEN` for 30.

---

## Tests and evals

```bash
python3 -m unittest discover -s tests -v   # 88 offline unit tests, network mocked
python3 evals/run_evals.py                 # 14 real ideas: keyword extraction (offline, deterministic)
python3 evals/run_evals.py --live          # same 12 against the live APIs: baseline + tier band
```

The unit tests mock every HTTP call (403/429 rate limits including GitHub's secondary and abuse limits, 404, 5xx retries, timeouts, truncated bodies, invalid JSON, 200 responses missing their result list or per-app price and rating fields) and cover scoring boundaries, Korean particle and verb handling, both report languages, CLI exit codes, and Python 3.9 syntax.

[`evals/cases.json`](evals/cases.json) holds 14 real ideas: English and Korean, consumer, developer tool, B2B, red ocean and niche. Each case fixes the first keyword, phrases that must appear, phrases that must not (glued across a gap or a mangled particle), and the tiers a sane reading allows. The offline half also runs inside the unit suite. `--live` paces itself under GitHub's limit when `GITHUB_TOKEN` is not set.

Live smoke test:

```bash
python3 scripts/check.py "AI receipt tracker" --pretty
```

See [CHANGELOG.md](CHANGELOG.md) for what changed between versions.

---

## License

MIT — see [LICENSE](LICENSE).
