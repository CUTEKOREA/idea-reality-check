# Changelog

## 1.2.4 — 2026-12-09

### Fixed (scoring)
- Tools for games are kept: "Scorekeeper for Board Games" ("game" after "for") is not read as a game, and an exact match is dropped only when its App Store genre is a game. This reverts part of 1.2.3, so a non-game-genre game whose description matches the query exactly ("Super Panda Cafe- Cooking Game") is kept again.
- A curly apostrophe ("Board Games’ Scorekeeper") and a dot between digits ("Game 7.0 Stats") no longer split an app name.

## 1.2.3 — 2026-12-09

### Fixed (scoring)
- An app whose name ends in "game" is dropped as a game even when it matches the query exactly; "Game Plan Daily Planner" stays because "game" there modifies "plan".
- App names split on any symbol except "&" and "'", so "Inventory Game. Cafe", "Inventory Game! Cafe" and names with emoji are read per part.
- "game" may be followed by a game-store tail or a number and still name a game: "Cafe Game Simulator", "Cooking Games for Kids", "Cafe Game 2".

## 1.2.2 — 2026-12-09

### Fixed (scoring)
- An App Store app counts as a game by its name only when a part of the name ends in "game" ("Cafe- Cooking Game"). "Game Plan Planner", where "game" modifies the head word, is no longer dropped as a game when it only partly matches the query.

## 1.2.1 — 2026-12-09

Fixes found by an adversarial review of the last three 1.2.0 scoring fixes. Scores change only for the inputs below; "menu planner", "receipt tracker", "habit tracker", "to-do list app for students", "cafe inventory" and the Korean expense checks keep their 1.2.0 verdicts (live, 2026-12-09).

### Fixed
- Korean comparison phrases: a phrase is a modifier of the baseline only when it comes before it in the same noun chain of the idea. 1.2.0 compared raw text positions, so "동네 카페 재고를 관리하는 앱" (particle and verb form) compared "동네 카페" again and raised the Naver Cafe warning (715,204 ratings; confidence low, now medium), and "영수증 관리 또는 경비 정리" dropped "영수증 관리", an alternative joined by 또는.
- An app with "game" in its name is no longer dropped when it names every word of the searched phrase ("Game Plan Daily Planner" for "daily planner"). Apps in the Games genre are still dropped for non-game ideas.
- Head words are read after particle stripping and stemming: "trackers" is a function word like "tracker", and "카페의 재고" reads like "카페 재고".

### Tests
- 155 unit tests; each of the three new regression tests fails on 1.2.0.

## 1.2.0 — 2026-12-09

Scores for the same idea differ from 1.1.0: rows judged unrelated no longer count, saturation and the reality signal no longer share inputs, and 0 paid apps no longer counts as zero monetization. Re-scoring the 1.1.0 sample data for "AI receipt tracker for freelancers" moves it from `RED OCEAN` (75.9, reality 52) to `CROWDED` (72.5, reality 59).

### Added
- **Fit label per row.** Every GitHub, Hacker News and App Store row is tagged `direct` / `adjacent` / `unrelated` / `unverified` by a fixed word-overlap rule (`classify_relevance`), with a reason. Unrelated rows stay in `--json` and the tables but leave every score and Key evidence. A short list of false friends (`read receipt`, `torrent tracker`, …) catches rows like the WeChat `read-receipt-tracker` that topped the 1.1.0 sample. Descriptions in a script the rules cannot read are `unverified` and still scored. App rows now carry the store description.
- **Key evidence** quotes the first 80 characters of each row's description and its fit.
- **Judged scope.** When the idea has words the scored search did not include ("couples" in "menu planner for couples"), the header names the scope actually judged and puts the niche call on hold unless a retrieved row mentions those words (`report.scope`).
- **Progress on stderr** for every request, so `--json` on stdout stays parseable.
- `--deadline S`: total time budget; requests that would start later are marked `deadline` and the report says it is partial (`input.partial`).
- `--cache-dir DIR`: reuse successful answers younger than 15 minutes (off by default).
- Each source links its real search page (`search_url`: GitHub, HN Algolia, npm; the iTunes API answer for the App Store).
- `--pretty` ends with one next step per tier and a note that an agent with SKILL.md fills sections 4 and 5.
- **MCP server** `scripts/mcp_server.py` (stdio, standard library only): tool `check_idea` returns the `--json` report as `structuredContent` plus the text summary. Setup for Claude Code, Cursor and Codex in the README.
- `verdict.coverage`: share of each score's weight that was measured; confidence cannot be `high` below 75%.
- `prepare_inputs()`: input handling shared by the CLI and the MCP server.
- MCP `detail` argument: `summary` (default; top 3 relevant rows per query plus the row behind each quoted maximum of stars, ratings and points: 12 KB instead of 47 KB for "menu planner for couples") or `full` (identical to `--json`). Manual checks keep their `record` fields. The text fallback now lists the top App Store and Hacker News rows and no longer ends with CLI flags.
- MCP server runs checks on a worker thread: `ping` and `notifications/cancelled` are answered during a run (cancel works while queued, between requests, and during the GitHub rate-limit wait), and `params._meta.progressToken` gets `notifications/progress`. Answers are cached for 15 minutes per session. JSON-RPC batches are accepted (MCP 2025-03-26).
- MCP: a Korean idea or keyword defaults to `lang: ko`.

### Fixed (scoring)
- Korean baselines: the other Korean phrases are also searched on the KR App Store (`sources.appstore.other_phrases`). When one finds an established app (1,000+ ratings) with 10x the baseline's most-rated related app, a leading warning names it and confidence drops to low; otherwise a Korean baseline is capped at medium, since GitHub and Hacker News barely index Korean. Explicit `--keywords` order is never changed. Live: "경비 정리" 334 ratings vs "영수증 관리" 14,245. A baseline with no related app counts as 0; unknown rating counts are not compared; a failed comparison search gets its own warning. Phrases that sit before the baseline in the idea modify it and are not compared ("동네 카페" in "동네 카페 재고 관리 앱" used to flag Naver Cafe, 715,204 ratings).
- App Store rows whose genre is Games are `unrelated` unless the idea or query mentions a game. An app with "game" in its name counts as a game too, whatever its genre ("Super Panda Cafe- Cooking Game"). "cafe inventory" went from CROWDED (65.4, confidence high, driven by Cafeland's 37,728 ratings) to FILLING UP (39.4, medium); 14 of 20 rows were games.
- A row that shares only the words modifying the phrase's head is `unrelated`: "La La Land Cafe" for "cafe inventory" is a cafe's own app, not an inventory tool. Function words (app, tracker, planner, management, 관리, 정리 ...) are not heads, so "Receipt Scanner" still fits "receipt tracker". Live "cafe inventory": FILLING UP 45.4 to BLUE OCEAN 19.4; "menu planner", "receipt tracker" and the Korean checks unchanged.

### Fixed (MCP server)
- A non-UTF-8 locale (Windows pipes use the code page, e.g. cp949) crashed the server on the first Korean line; stdin and stdout are now UTF-8.
- `timeout: 1e309` or `NaN` produced `Infinity`/`NaN` in the reply, which strict JSON parsers reject; non-finite numbers are input errors and replies are written with `allow_nan=False`.
- `null` arguments raised an internal error (`-32603`); they now mean "use the default". Ideas over 1,000 characters and keywords over 120 are refused; `timeout` is capped at 60 s and `deadline` at 600 s.
- MCP notes name arguments (`keywords`, `detail="full"`, `dev=true`), not CLI flags (only check.py's own flags are rewritten, so an idea like "a--b" and URLs keep their dashes); the iTunes cap warning says "20 apps per query" instead of "--limit".
- MCP summary keeps `components` (same top-level keys as the full report).
- The MCP server ignores a leading UTF-8 BOM (PowerShell pipes add one; Windows check).
- `cache_hits` and the cache warning count only the current check, not the whole MCP session.
- A `notifications/cancelled` whose `requestId` is not a string or integer is ignored (`true` used to cancel request `1`).
- Envelope errors: `{}`, ids that are not a string or integer, non-object `params`, `initialize` without `protocolVersion`, and non-object `arguments` get JSON-RPC errors instead of silence or a tool result. Error texts name arguments (`limit`), not CLI flags (`--limit`).
- The tool description promised 5-30 seconds; it now says up to about 2 minutes when a source times out or GitHub's rate limit needs a wait, and that `limit` applies to GitHub and npm rows.

### Changed
- **0 paid apps is not measurable**, not zero monetization: free apps with in-app subscriptions also report price 0. The monetization component is `null`, its weight moves to the other reality signals, and the limits section says so.
- **No raw number feeds both scores.** Saturation counts players: GitHub breadth, repos with 100+ stars, HN volume, related apps (out of 10, replacing iTunes `resultCount` out of 8, which almost every phrase filled), and apps with 1,000+ ratings. Top-repo stars and the most-rated app's ratings feed only the reality signal.
- **Archived repositories are left out** of GitHub searches (`archived:false`).
- **GitHub rate limit**: a 403/429 now carries the wait from `Retry-After` or `X-RateLimit-Reset`; if it is at most 65 s (and inside `--deadline`) the run waits once and retries that query. The warning names `--cache-dir` as the recovery path.
- Korean Key evidence reads naturally (`평가 14,245건`, `댓글 10개`).

### Tests and evals
- 152 unit tests (from 89): fit labels, scope, coverage, the full pipeline from a fake `urlopen` (unrelated rows, rate limit + timeout, everything down), scores that land exactly on 75.0/74.9, 55.0/54.9 and 30.0/29.9, backoff, cache, `--deadline`, and an MCP round trip with the server as a subprocess.
- `evals/cases.json`: 22 ideas (from 14) and 10 `relevance_cases` checked offline. The 8 new ideas passed `--live` on 2026-12-08.

### Docs
- README and README.ko.md: no-install line first, one-line agent install with a sample prompt, BLUE / CROWDED / RED examples from real runs, release badge, one quick-start command with the rest folded, install paths for Claude Code, Codex (`.agents/skills`, `$idea-reality-check`) and Cursor (`.cursor/skills`, `/idea-reality-check`) checked against their official docs, and GitHub rate-limit recovery.
- `examples/`: samples regenerated with 1.2.0 and a gallery of four more dated runs (English and Korean).
- README banner and repository preview redrawn (`assets/banner.jpg`, art made with Grok Imagine). `assets/social-preview.png` removed.

## 1.1.0 — 2026-12-08

Scores for the same idea can differ from 1.0.0: Hacker News now counts a quoted phrase, and keyword extraction picks different (better) phrases.

### Fixed
- Phrases were glued across stopwords and gaps (`tracker for freelancers` → `tracker freelancers`, `프리랜서를 위한 영수증` → `프리랜서 영수증`). Phrases now join only adjacent words.
- Korean multi-syllable particles were never stripped (`에서`, `에게`, `에게서`, `으로서`, `으로써`, `에서는` were one concatenated entry). `프리랜서에게서` now becomes `프리랜서`.
- Korean particles cut real nouns (`전문가` → `전문`, `고양이` → `고양`). Stripping now requires the particle to agree with the final consonant, plus a short exception list.
- Korean verb forms became keywords (`사는`, `받은`, `비교하`). They are dropped or reduced to the verbal noun (`비교하는` → `비교`). Nouns that only end like a particle or predicate are kept (`매크로`, `전자회로`, `신뢰도`, `예약기한`, `접근권한`, `수은`); the `도` particle is no longer stripped.
- Korean phrase order: Korean is head-final, so `동네 카페 재고 관리` now leads with `재고 관리`, not `동네 카페`. Order is reversed only inside one run of words: in `영수증 관리 앱, 프리랜서 직장인 대상` the first clause still leads. A Latin term before a Korean noun stays a phrase (`PDF 요약`). Phrases made only of generic heads (`운영 관리`) or ending in a lookup verb (`단가 확인`) go behind the specific ones.
- Hacker News counts drifted between runs (unquoted Algolia `nbHits` is an estimate: 248 vs 495 for the same query minutes apart). Multi-word keywords are now quoted, which in testing returned exhaustive counts; when Algolia still flags an estimate, the report says so. The HN volume reference is 100 stories for a quoted phrase and stays 300 for a single word.
- GitHub's secondary and abuse-detection limits (403 with remaining > 0) were reported as `forbidden`; they are now `rate_limited`.
- After a GitHub rate limit, the remaining GitHub queries were still sent. They are now skipped and marked, so the reset is not pushed back.
- An iTunes response without `resultCount` was recorded as 0 apps, and an app without `price` or `userRatingCount` as free with 0 ratings. A 200 response missing its result list is now `bad_response`; a missing count falls back to the number of rows actually returned; a missing price or rating count stays `null` (unverified).
- Rate-limit errors printed GitHub's raw body, including the account's user ID and a request ID. Error text is now trimmed to the API's first sentence with user/account IDs, request IDs, and IP addresses removed.
- "Set GITHUB_TOKEN" advice appeared even when a token was set.
- Truncated responses (`IncompleteRead`) escaped as an "unexpected provider error"; they are now `network_error`.
- `--max-keywords` help said the default was 4 (it is 3). The Korean summary misdescribed the baseline rule.

### Added
- `manual_checks[]` entries carry `web_search` (a site-restricted query such as `site:producthunt.com/products "receipt tracker"`), `record` (fields to copy from an opened page), and `status`. SKILL.md Step 2b describes how an agent with a web search tool fills these blind spots without counting them in the score.
- `--pretty`: sources-answered line, a three-line "Key evidence" block, and labelled saturation / reality tables.
- Warning when a Korean baseline barely registers on GitHub, with the English `--keywords` re-run to try.
- Category labels (`b2b`, `saas`, `smb`, `online`, `mobile`, `web`, `smart`, `busy`) are no longer search keywords.
- `--keywords` is capped at 5 phrases with a note on stderr.
- 429 with `Retry-After` ≤ 3 s is retried once.
- `evals/`: 14 real ideas (English and Korean, consumer, developer tool, B2B, red and niche markets) with offline extraction checks and a `--live` mode.
- 33 new unit tests (88 total).

### Docs
- README: demo image from a real run, badges, a Korean-keyword note, and a Korean guide (`README.ko.md`). `assets/social-preview.png` is the 1280×640 repository preview.

## 1.0.0

First release.
