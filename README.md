![idea-reality-check — Before you build it, see who already did.](assets/banner.jpg)

[![tests](https://github.com/CUTEKOREA/idea-reality-check/actions/workflows/test.yml/badge.svg)](https://github.com/CUTEKOREA/idea-reality-check/actions/workflows/test.yml) [![release](https://img.shields.io/github/v/release/CUTEKOREA/idea-reality-check)](https://github.com/CUTEKOREA/idea-reality-check/releases) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen) [![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

**English** · [한국어 안내](README.ko.md)

**Before you build it, see who already did.** No install, no API keys: one Python command searches GitHub, Hacker News, the App Store, and npm for your idea, scores how crowded the space is, and prints every competitor with the URL it came from. Korean ideas are checked against the Korean App Store too (`--lang ko`).

**Use it from your coding agent** (Claude Code shown; [Codex and Cursor below](#install-as-an-agent-skill)):

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git ~/.claude/skills/idea-reality-check
```

> *"Is a habit tracker for students worth building? Use idea-reality-check."*

### Three real verdicts

Runs from 2026-12-08 (UTC), unedited. Click through for the full evidence.

| Idea | Verdict | Saturation | Reality signal | What decided it |
|---|---|---|---|---|
| `대학생 중고 교재 거래` (`--lang ko`) | **BLUE OCEAN** | 9.6 | 22 | Baseline "교재 거래": 1-star top repo, KR App Store's most-rated related app has 1 rating. Empty, and demand unproven. [Report](examples/gallery/2026-12-08-used-textbooks-ko-blue-ocean.md) |
| `menu planner for couples` | **CROWDED** | 66.3 | 45 | 545 GitHub repos for "menu planner"; ReciMe has 350,215 ratings. The "couples" niche is shown separately. [Report](examples/gallery/2026-12-08-menu-planner-crowded.md) |
| `habit tracker with streaks for students` | **RED OCEAN** | 100.0 | 95 | Habitica at 14,357 stars, Finch at 783,820 ratings, a 342-point HN story. [Report](examples/gallery/2026-12-08-habit-tracker-red-ocean.md) |

More in [`examples/`](examples/README.md), English and Korean.

- **No invented numbers.** A source that fails is reported as `unavailable` / `unverified`, never as 0.
- **Each row is checked for fit.** A repo called `read-receipt-tracker` that tracks WeChat read receipts is marked `unrelated` and kept out of the score for "receipt tracker".
- **Made for agents.** `--json` is a stable interface; [`SKILL.md`](SKILL.md) turns it into a five-part reality check.

---

## Quick start

```bash
git clone https://github.com/CUTEKOREA/idea-reality-check.git && cd idea-reality-check
python3 scripts/check.py "menu planner for couples" --pretty
```

<details>
<summary>More commands, flags, and Korean ideas</summary>

```bash
python3 scripts/check.py "프리랜서 경비 정리" --lang ko --pretty         # KR App Store, Korean report
python3 scripts/check.py --keywords "invoice ocr,receipt scanner" --json   # for agents and pipelines
python3 scripts/check.py "CLI that parses bank statements" --dev --pretty  # + npm/PyPI name check
python3 scripts/check.py "receipt tracker" --deadline 20 --cache-dir ~/.cache/idea-reality-check
```

| Flag | What it does |
|---|---|
| *(none)* | Short terminal summary |
| `--pretty` | Full evidence report in Markdown |
| `--json` | Same data, machine-readable |
| `--lang en\|ko\|both` | Report language and App Store storefront (US, KR, or both) |
| `--keywords "a,b"` | Your own search phrases (up to 5) instead of automatic extraction |
| `--dev` / `--no-dev` | Force or skip npm/PyPI checks |
| `--deadline S` | Total seconds for the run; later requests are skipped and the report says it is partial |
| `--cache-dir DIR` | Reuse successful answers younger than 15 minutes (off by default) |
| `--limit N` · `--max-keywords N` · `--timeout S` | Results per source (1–20, default 5) · extracted queries (1–5, default 3) · per-request seconds (default 10) |

Progress lines go to stderr, so `--json` on stdout stays parseable. Exit codes: `0` report produced · `2` bad input or flags · `3` no source answered (report still printed, verdict `UNKNOWN`).

**Korean ideas: pass 2–3 keywords yourself.** The verdict and the App Store search follow the first (baseline) keyword, and automatic extraction from a Korean sentence often lands on a phrase that is too narrow or too broad. Lead with the phrase the category is sold under, and check the English category in a second run:

```bash
python3 scripts/check.py --keywords "사장님 매출,식당 관리" --lang ko --pretty            # KR storefront
python3 scripts/check.py --keywords "restaurant management,restaurant pos" --pretty   # English category
```

For `동네 분식집 운영 관리 앱`, a 1.1.0 run on 2026-12-08 said `BLUE OCEAN` automatically (baseline `분식집 운영`), while the first command found the KR category leader 캐시노트 (13,434 ratings) and the second said `RED OCEAN`. Same idea, different market once the keywords name it.

**GitHub rate limit.** Unauthenticated GitHub search allows 10 requests per minute. When GitHub answers 403/429 with a reset time of at most 65 seconds, the run waits once and retries; if it is still limited, the report goes on without GitHub and says so. To recover: wait a minute and re-run with `--cache-dir ~/.cache/idea-reality-check` (answers that already worked are not fetched again), or set `GITHUB_TOKEN` for 30 requests per minute.

</details>

---

## Install as an agent skill

`SKILL.md` follows the Agent Skills format (`name` + `description` frontmatter) and holds the workflow: how to read the JSON, the rules against invented numbers, how to check the sites a free API cannot reach, and the five-part report template. Clone the repository into the folder your agent scans; the folder name becomes the skill name.

| Agent | Project install | Personal install | Invoke |
|---|---|---|---|
| Claude Code | `.claude/skills/idea-reality-check` | `~/.claude/skills/idea-reality-check` | ask in plain words, e.g. *"use idea-reality-check"* |
| Codex | `.agents/skills/idea-reality-check` | `~/.agents/skills/idea-reality-check` | `$idea-reality-check`, or let Codex pick it |
| Cursor | `.cursor/skills/idea-reality-check` | `~/.cursor/skills/idea-reality-check` | `/idea-reality-check` in Agent chat, or let Agent pick it |

```bash
# example: Codex, per project
git clone https://github.com/CUTEKOREA/idea-reality-check.git .agents/skills/idea-reality-check
python3 .agents/skills/idea-reality-check/scripts/check.py --version   # smoke test: prints "idea-reality-check 1.2.3"
```

Paths checked on 2026-12-09 against the official docs: [Codex Agent Skills](https://developers.openai.com/codex/skills) (repo `.agents/skills` from the working directory up to the repo root, user `$HOME/.agents/skills`, `$` to mention a skill) and [Cursor Agent Skills](https://cursor.com/docs/skills) (`.cursor/skills/`, `~/.cursor/skills/`, also `.agents/skills/`; `/` to invoke). Restart the agent if a new skill does not show up.

**Any other agent**: copy the folder into its skills directory, or point its instructions file at the CLI:

```markdown
## Idea validation
Before proposing or greenlighting a product idea, run:
`python3 <skill-dir>/scripts/check.py "<idea>" --json`
and base the answer on that JSON. Never invent competitors, star counts, or prices.
```

### As an MCP server

`scripts/mcp_server.py` serves the same check over MCP (stdio, standard library only). It exposes one tool, `check_idea` (`idea`, `keywords`, `lang`, `detail`, `timeout`, `limit`, `max_keywords`, `dev`, `deadline`). By default `structuredContent` is a summary: verdict, scores, warnings and the top 3 relevant rows per query, a few thousand tokens instead of 10,000+; `detail: "full"` returns the same report as `--json`. A Korean idea searches the KR App Store unless `lang` is given. Checks run one at a time on a worker thread, so `ping` and `notifications/cancelled` are answered during a run, and a request with a `progressToken` gets `notifications/progress`. Answers are cached for 15 minutes per session. Replace `/path/to/idea-reality-check` with where you cloned it.

**Claude Code** ([docs](https://code.claude.com/docs/en/mcp)):

```bash
claude mcp add --transport stdio idea-reality-check -- python3 /path/to/idea-reality-check/scripts/mcp_server.py
```

**Cursor**: `.cursor/mcp.json` in a project or `~/.cursor/mcp.json` ([docs](https://cursor.com/docs/mcp)):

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

**Codex**: `~/.codex/config.toml` or a trusted project's `.codex/config.toml` ([docs](https://developers.openai.com/codex/mcp)):

```toml
[mcp_servers.idea-reality-check]
command = "python3"
args = ["/path/to/idea-reality-check/scripts/mcp_server.py"]
```

Formats checked against each official page on 2026-12-09. The server speaks the `initialize` handshake of MCP revisions 2024-11-05 to 2025-11-25; progress goes to stderr, stdout carries protocol messages only.

---

## What it checks

| Question | Source | What you get |
|---|---|---|
| Does this already exist? | GitHub Search API | Repository count (archived repos left out), top repos by stars, last push date, direct name matches |
| Do people talk about it? | Hacker News (Algolia) | Quoted-phrase story count, points, comments, dates, links |
| Is there an app for it? | Apple iTunes Search API | Apps, ratings, rating counts, price, App Store links |
| Is the name taken? | npm registry + PyPI | Whether `your-idea` is free as a package name (dev tools) |
| Is anyone paying? | iTunes prices | Paid-upfront apps; 0 is reported as *not measurable*, because subscription apps also show price 0 |
| Product Hunt, BetaList, Disquiet, There's An AI For That, Flippa, Acquire.com, fello? | — | No free API. The report prints an entry link, a ready `site:` web search, and the fields to record |

Every returned row gets a **fit** label from a fixed word-overlap rule: `direct` (names every word of the query), `adjacent` (shares another word of the idea), `unverified` (description in a script the rules cannot read; still scored), `unrelated` (a false friend such as "read receipt", or no shared word; listed, never scored). The report links each source's real search page, so you can check the rows yourself.

---

## The verdict

Three numbers, all computed from counts printed in the same report:

- **Saturation (0–100)**: how many players there are. GitHub repository count, Hacker News story count, related apps returned, repos with 100+ stars, apps with 1,000+ ratings.
- **Reality signal (0–100)**: how far the strongest players got. Top-repo stars, share of repos pushed in the last year, top HN story engagement, the most-rated app's ratings, paid apps (when any exist).
- **Duplicate likelihood**: `low` / `medium` / `high` / `unverified`, from saturation, top-repo stars, and direct name matches.

No raw number feeds both scores. Tiers: `BLUE OCEAN` (< 30) → `FILLING UP` (30–54) → `CROWDED` (55–74) → `RED OCEAN` (≥ 75).

High saturation with a low reality signal is the worst case: many attempts, no traction. A blue ocean with a near-zero reality signal is not an opportunity yet. It is an unproven market, and the report says so.

When a source fails or a signal cannot be measured, its weight is spread over the rest, the "measured weight" next to each score table drops, confidence drops with it, and the gap is listed. When nothing answers, the verdict is `UNKNOWN`. When the idea has words the scored search did not include ("for couples"), the header names the scope that was actually judged and puts the niche call on hold until a row mentions it. `--pretty` ends with one next step for the tier.

---
## How it works

1. **Extract** up to 5 candidate keywords (3 are queried by default). Two-word phrases come first, single words last. Phrases only join words that were next to each other: `receipt tracker for freelancers` gives `receipt tracker`, never `tracker freelancers`. Category labels (`AI`, `B2B`, `SaaS`, `app`) are dropped.
2. **Korean**: particles are stripped only when they agree with the final consonant (`프리랜서를` → `프리랜서`, but `전문가` stays `전문가`); verb forms are dropped or reduced to their noun (`사는` → dropped, `비교하는` → `비교`), while nouns that only look like particles survive (`매크로`, `신뢰도`, `접근권한`); inside one run of words, phrases are read from the end because Korean is head-final (`동네 카페 재고 관리` → `재고 관리` first), and phrases made only of generic heads or ending in a lookup verb go last (`동네 분식집 운영 관리` → `분식집 운영`, `시장 경매 단가 확인` → `경매 단가`); a Latin term before a Korean noun stays a phrase (`PDF 요약`).
3. **Query** free public APIs: GitHub and Hacker News with the phrase in quotes (Algolia then usually reports an exhaustive count; if it still flags an estimate, the report says so), iTunes, and npm/PyPI when the idea looks technical. After GitHub's first rate-limited answer, no more GitHub requests are sent in that run.
4. **Pick a baseline**: the first phrase that returned GitHub matches (Korean phrases keep extraction order, because GitHub barely indexes Korean). A much broader adjacent query is raised as a warning, never silently substituted.
5. **Judge fit** of every returned row (`classify_relevance` in `scripts/check.py`) and leave unrelated rows out of the counts.
6. **Score** with fixed, documented weights (`SATURATION_WEIGHTS` / `REALITY_WEIGHTS`). Same counts → same score.
7. **Report** in Markdown or JSON, with per-source URLs, failures, confidence, and limits. Error bodies are trimmed to the API's first sentence, with account IDs, request IDs, and IP addresses removed before they reach the report.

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
- **Paid apps ≠ monetization.** Freemium apps with subscriptions report price 0, so 0 paid apps is reported as not measurable. The iTunes API exposes no subscription data.
- **Fit is a word rule, not reading.** It catches false friends it knows and rows that share no word with the idea; it cannot read Chinese or Russian descriptions (those are `unverified`).
- **GitHub search is fuzzy.** A quoted phrase narrows it, but "tracker" still matches email trackers and BitTorrent trackers.
- **Korean phrases are thin on GitHub and HN.** Add an English pair with `--keywords` for the open-source view.
- **Product Hunt, BetaList, Disquiet, There's An AI For That, Flippa, Acquire.com, and fello have no free search API.** They are listed as manual checks and never scored.
- **Rate limits are real.** GitHub allows 10 unauthenticated searches per minute. The run waits once for a short reset; otherwise re-run with `--cache-dir`, or set `GITHUB_TOKEN` for 30.

---

## Tests and evals

```bash
python3 -m unittest discover -s tests -v   # 125 offline unit tests, network mocked
python3 evals/run_evals.py                 # 22 real ideas + 10 fit rows (offline, deterministic)
python3 evals/run_evals.py --live          # the same 22 ideas against the live APIs: baseline + tier band
```

The unit tests mock every HTTP call (403/429 rate limits including GitHub's secondary and abuse limits, 404, 5xx retries, timeouts, truncated bodies, invalid JSON, 200 responses missing their result list or per-app price and rating fields) and cover the full pipeline from a fake `urlopen`, scores that land exactly on 75.0/74.9, 55.0/54.9 and 30.0/29.9, fit labels, rate-limit backoff, the cache, `--deadline`, MCP sessions with the server in a subprocess (summary and full results, input and envelope errors, batches, ping and cancel during a run, a non-UTF-8 locale), Korean particle and verb handling, both report languages, CLI exit codes, and Python 3.9 syntax.

[`evals/cases.json`](evals/cases.json) holds 22 real ideas: English and Korean, consumer, developer tool, B2B, red ocean and niche. Each case fixes the first keyword, phrases that must appear, phrases that must not (glued across a gap or a mangled particle), and the tiers a sane reading allows; `relevance_cases` pins the fit label of real returned rows (including the read-receipt false friend). The offline half also runs inside the unit suite. `--live` paces itself under GitHub's limit when `GITHUB_TOKEN` is not set.

Live smoke test:

```bash
python3 scripts/check.py "AI receipt tracker" --pretty
```

See [CHANGELOG.md](CHANGELOG.md) for what changed between versions.

---

## License

MIT — see [LICENSE](LICENSE).
