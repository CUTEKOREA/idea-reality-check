# Changelog

## Unreleased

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
