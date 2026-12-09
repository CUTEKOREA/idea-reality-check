#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""idea-reality-check - does this idea already exist, and is anyone paying for it?

A zero-dependency (Python 3.9+ standard library) command line tool that gathers
live, verifiable evidence from free public APIs and turns it into a market
reality check: competitors, open-source alternatives, saturation, demand
signals, and the places a free API cannot see (which you must check by hand).

Design rule: this tool never invents a competitor, a star count, a price, or a
URL. Every number in the output is either (a) retrieved from the endpoint named
next to it, or (b) reported as unavailable / unverified. When a source fails,
the report says so and lowers its own confidence instead of filling the gap.

Usage:
    python3 scripts/check.py "AI receipt tracker" --pretty
    python3 scripts/check.py --keywords "invoice OCR,receipt scanner" --json
    python3 scripts/check.py "menu planner for couples" --lang ko --pretty
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import math
import os
import re
import socket
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

__version__ = "1.2.3"

USER_AGENT = (
    "idea-reality-check/%s (+https://github.com/CUTEKOREA/idea-reality-check)" % __version__
)

GITHUB_ENDPOINT = "https://api.github.com/search/repositories"
HN_ENDPOINT = "https://hn.algolia.com/api/v1/search"
ITUNES_ENDPOINT = "https://itunes.apple.com/search"
NPM_SEARCH_ENDPOINT = "https://registry.npmjs.org/-/v1/search"
NPM_PACKAGE_ENDPOINT = "https://registry.npmjs.org/%s"
PYPI_ENDPOINT = "https://pypi.org/pypi/%s/json"

# GitHub's search limit resets every minute; one wait up to this long is worth it.
GITHUB_MAX_BACKOFF = 65.0
# Optional on-disk response cache (--cache-dir). Off unless a directory is given.
CACHE = {"dir": None, "ttl": 900, "hits": 0}

DEFAULT_TIMEOUT = 10.0
DEFAULT_LIMIT = 5
DEFAULT_MAX_KEYWORDS = 3
MAX_KEYWORDS_CAP = 5


# ---------------------------------------------------------------------------
# Text utilities: keyword extraction (English + Korean)
# ---------------------------------------------------------------------------

EN_STOPWORDS = set(
    """a an the and or but if then than that this these those for to of in on at by
    with from into over under about as is are was were be been being am i me my we
    our you your he she it its they them their do does did doing have has had
    having can could should would will just so not no yes very more most much many
    some any all each other such own same too also only via per up down out off
    again further once here there when where why how what which who whom whose app
    apps application tool tools platform service services website site system
    systems software product products startup startups idea ideas new better best
    easy simple quick fast cheap free build built make makes making using use used
    user users people help helps need needs want wants way ways thing things
    something someone anyone everyone like get got give take ai
    b2b b2c saas smb online mobile web smart busy""".split()
)

# Verbs that make a bad search phrase ("cli parses", "splits restaurant"):
# a phrase should name the thing, not the action.
GENERIC_VERBS = set(
    """parse parses parsing split splits splitting track tracks tracking manage manages
    managing help helps helping make makes making create creates creating find finds
    finding use uses using turn turns turning convert converts converting scan scans
    scanning plan plans planning organize organizes organizing clean cleans cleaning
    build builds building generate generates generating handle handles handling send
    sends sending read reads reading extract extracts extracting monitor monitors
    monitoring sync syncs syncing store stores storing share shares sharing solve
    solves solving automate automates automating replace replaces replacing""".split()
)

KO_STOPWORDS = set(
    """앱 어플 애플리케이션 서비스 서비스들 플랫폼 사이트 웹사이트 홈페이지 도구 툴
    프로그램 시스템 소프트웨어 제품 아이디어 스타트업 창업 사람 사람들 사용자 이용자
    고객 우리 저희 나는 제가 내가 너희 그리고 하지만 그런데 또한 정말 진짜 아주 너무
    매우 좀 잘 더 가장 위한 위해 하는 해주는 만들어 만드는 만들 있으면 있는 없는 수
    것 것들 때 등 및 통한 통해 대한 관한 기반 이용 사용 제공 지원 하나 위한지
    대상 전용 받은 작은 좋은 많은 같은 높은 낮은 넓은 젊은 다른 새로운 쉬운 간편한"""
    .split()
)

# Korean head nouns too broad to name a product on their own. A phrase made only
# of them ("운영 관리") or ending in a lookup verb ("단가 확인") goes behind the
# other Korean phrases, so "동네 분식집 운영 관리" leads with "분식집 운영" and
# "시장 경매 단가 확인" with "경매 단가". "재고 관리" is untouched: 재고 is specific.
KO_GENERIC_HEADS = set("관리 운영 업무 처리 정보 내역 현황".split())
KO_LOOKUP_HEADS = set("확인 조회 체크 검색".split())

# Korean particles, longest first so "에서" wins over "에". Each entry is
# (particle, required final consonant): True = only after a closed syllable
# (프리랜서"는" vs 직장인"은"), False = only after an open one, None = either.
# The batchim check keeps nouns such as 전문가, 번역가, 소아과 intact: "가" and
# "과" cannot be particles after those syllables.
KO_PARTICLE_RULES = sorted(
    [
        ("에게서", None), ("한테서", None), ("으로서", True), ("으로써", True),
        ("에서는", None), ("으로는", True), ("이라고", True), ("이라는", True),
        ("에서", None), ("에게", None), ("한테", None), ("부터", None), ("까지", None),
        ("보다", None), ("처럼", None), ("께서", None), ("으로", True), ("이랑", True),
        ("라고", False), ("라는", False), ("들을", None), ("들은", None), ("들이", None),
        ("들의", None), ("로서", False), ("로써", False), ("로", False), ("랑", False),
        ("와", False), ("과", True), ("은", True), ("는", False), ("이", True),
        ("가", False), ("을", True), ("를", False), ("의", None), ("에", None),
        ("만", None), ("께", None),
    ],
    key=lambda rule: len(rule[0]),
    reverse=True,
)
KO_PARTICLES = [particle for particle, _ in KO_PARTICLE_RULES]

# Common nouns whose last syllable looks like a particle (고양"이", 고속도"로").
KO_PARTICLE_EXCEPTIONS = set(
    """고양이 어린이 놀이터 종이컵 다이어트 고속도로 교차로 오솔길 아이돌 어르신
    반려동물 동물병원 쓰레기 장난감 운동화 노트북 스마트폰 수수료 보험료
    무제한 최소한 지하철 매크로""".split()
)
# Noun endings that look like 로/도 particles: 전자회로, 경로, 신뢰도, 만족도.
KO_PARTICLE_EXCEPTION_SUFFIXES = ("회로", "경로", "통로", "항로", "진로", "수로", "도로", "차로", "도")

# Predicate endings that turn a verbal noun into a verb (비교"하는", 관리"해주는").
# Stripping them recovers the noun a maker would name the product after.
KO_PREDICATE_SUFFIXES = sorted(
    """해주는 해드리는 시켜주는 하는 하기 하고 해서 하면 했던 되는 시키는""".split(),
    key=len,
    reverse=True,
)

# Two-syllable verb forms in front of a noun (사는, 받은, 먹는): not product names.
# "은" is left out: 수은 is a noun. Common 은-adjectives are in KO_STOPWORDS.
_KO_ADNOMINAL_RE = re.compile(r"^[\uac00-\ud7a3](는|던)$")

_HANGUL_RE = re.compile(r"^[\uac00-\ud7a3]+$")
_TOKEN_RE = re.compile(r"[0-9a-z\uac00-\ud7a3]+")


class InputError(ValueError):
    """Raised for input the tool cannot work with (empty idea, bad flags)."""


def is_korean(text: str) -> bool:
    return bool(re.search(r"[\uac00-\ud7a3]", text or ""))


def _has_batchim(syllable: str) -> bool:
    """True when a precomposed Hangul syllable ends in a final consonant."""
    code = ord(syllable) - 0xAC00
    return 0 <= code <= 11171 and code % 28 != 0


def _strip_particle(token: str) -> str:
    """Drop a trailing Korean particle when a real stem (>= 2 chars) remains.

    The particle has to agree with the stem's last syllable (이/가, 을/를, 은/는,
    과/와, 으로/로), so 전문가 and 소아과 are not cut down to 전문 and 소아.
    """
    if (
        not _HANGUL_RE.match(token)
        or len(token) < 3
        or token in KO_PARTICLE_EXCEPTIONS
        or token.endswith(KO_PARTICLE_EXCEPTION_SUFFIXES)
    ):
        return token
    for particle, needs_batchim in KO_PARTICLE_RULES:
        if not token.endswith(particle) or len(token) - len(particle) < 2:
            continue
        stem = token[: -len(particle)]
        closed = _has_batchim(stem[-1])
        if needs_batchim is True and not closed:
            continue
        if needs_batchim is False and closed and not (particle.startswith("로") and (ord(stem[-1]) - 0xAC00) % 28 == 8):
            continue  # 로/로서 also follow a final ㄹ (지하철"로")
        return stem
    return token


def _normalize_korean(token: str) -> str:
    """Reduce a Hangul token to the noun a product would be named after.

    Returns "" for tokens that are verb forms rather than nouns (사는, 받은).
    """
    if not _HANGUL_RE.match(token) or token in KO_PARTICLE_EXCEPTIONS:
        return token
    if _KO_ADNOMINAL_RE.match(token):
        return ""
    for suffix in KO_PREDICATE_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            return token[: -len(suffix)]
    return _strip_particle(token)


def _word_runs(text: str):
    """Split text into runs of adjacent content words.

    A stopword, verb, or punctuation mark ends a run, so a phrase is never
    glued together across a gap ("tracker for freelancers" must not become
    "tracker freelancers"; "프리랜서를 위한 영수증" must not become "프리랜서 영수증").
    """
    if not text:
        return []
    normalized = unicodedata.normalize("NFKC", text).lower()
    runs = []
    for chunk in re.split(r"[,.;:!?()\[\]{}/\\|\"'`~+*&=<>\n]+", normalized):
        current = []
        for raw in _TOKEN_RE.findall(chunk):
            token = _normalize_korean(raw)
            is_content = (
                token
                and token not in EN_STOPWORDS
                and token not in KO_STOPWORDS
                and len(token) >= 2
                and not token.isdigit()
            )
            if is_content:
                current.append(token)
            elif current:
                runs.append(current)
                current = []
        if current:
            runs.append(current)
    return runs


def tokenize(text: str):
    """Lowercase, normalize, and split into word tokens (Latin + Hangul)."""
    if not text:
        return []
    normalized = unicodedata.normalize("NFKC", text).lower()
    tokens = []
    for raw in _TOKEN_RE.findall(normalized):
        token = _normalize_korean(raw)
        if token and token not in tokens:
            tokens.append(token)
    return tokens


def extract_keywords(text: str, limit: int = DEFAULT_MAX_KEYWORDS):
    """Heuristic search keywords from one line of idea text.

    Two-word phrases come first (they behave like noun phrases in search), then
    single content words. Phrases only join words that were adjacent in the
    idea. English phrases keep their order ("receipt tracker for freelancers"
    leads with "receipt tracker"); Korean is head-final, so inside one run of
    words Korean phrases are read from the end ("동네 카페 재고 관리" leads with
    "재고 관리"), while an earlier run still comes before a later one. Korean
    phrases that are all generic heads or end in a lookup verb go last
    ("운영 관리", "단가 확인"). A pair
    with any Hangul ("pdf 요약") is treated as a Korean phrase. The
    tool later picks the baseline from real match counts, so a mediocre guess
    here is measurable, not fatal.
    """
    runs = _word_runs(text)
    content = []
    for run in runs:
        for token in run:
            if token not in content:
                content.append(token)
    if not content:
        content = [token for token in tokenize(text) if len(token) >= 2][:3]
    if not content:
        return []

    english, korean = [], []
    for run in runs:
        run_korean = []
        for left, right in zip(run, run[1:]):
            if left in GENERIC_VERBS or right in GENERIC_VERBS:
                continue
            if is_korean(left) or is_korean(right):
                run_korean.append(left + " " + right)  # "pdf 요약" reads like Korean
            else:
                english.append(left + " " + right)
        # Head-final inside a run; the first run (before a comma) still leads.
        korean.extend(reversed(run_korean))
    vague = KO_GENERIC_HEADS | KO_LOOKUP_HEADS
    weak = [
        phrase
        for phrase in korean
        if phrase.split()[1] in KO_LOOKUP_HEADS or all(word in vague for word in phrase.split())
    ]
    korean = [phrase for phrase in korean if phrase not in weak] + weak
    hangul_words = sum(1 for token in content if is_korean(token))
    korean_first = hangul_words * 2 >= len(content)
    candidates = korean + english if korean_first else english + korean

    singles = [
        token
        for token in content
        if token not in GENERIC_VERBS and (is_korean(token) or len(token) >= 3)
    ]
    singles.sort(key=lambda token: (len(token), token), reverse=True)
    candidates.extend(singles)

    unique = []
    seen = set()
    for candidate in candidates:
        key = candidate.lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique[: max(1, limit)]


def split_keywords(raw: str):
    """Split an explicit --keywords value on commas, pipes, semicolons, newlines."""
    parts = re.split(r"[,|;\n]+", raw or "")
    keywords = []
    seen = set()
    for part in parts:
        cleaned = " ".join(part.split()).strip()
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            keywords.append(cleaned)
    return keywords


def slugify(text: str) -> str:
    slug = re.sub(r"[^0-9a-z]+", "-", (text or "").lower().replace("_", "-"))
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug


# ---------------------------------------------------------------------------
# HTTP layer: one place for timeouts, rate limits, and honest failures
# ---------------------------------------------------------------------------


class FetchError(Exception):
    """A retrieval failure the report must surface instead of hiding."""

    def __init__(self, kind, message, http_status=None, retry_after=None, wait_seconds=None):
        Exception.__init__(self, message)
        self.kind = kind
        self.message = message
        self.http_status = http_status
        self.retry_after = retry_after
        # Seconds until the API says a retry can succeed (Retry-After or rate-limit reset).
        self.wait_seconds = wait_seconds


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _detail_suffix(detail: str) -> str:
    """A short, shareable reason from an error body.

    Prefers the API's own "message" field (even when the body was cut off),
    keeps its first sentence, and drops account and request identifiers that
    GitHub puts in rate-limit bodies, because reports get pasted into chats.
    """
    detail = " ".join((detail or "").split())
    if not detail:
        return ""
    match = re.search(r'"message"\s*:\s*"([^"]*)', detail)
    if match:
        detail = match.group(1)
    detail = re.split(r"(?<=[.!?])\s", detail, maxsplit=1)[0]
    detail = re.sub(r"\b(user|account|installation) ID \d+", r"this \1", detail, flags=re.I)
    detail = re.sub(r"request ID [0-9A-F:]+", "request ID (redacted)", detail, flags=re.I)
    detail = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "(address redacted)", detail)
    detail = re.sub(r"\b[0-9a-f]{1,4}(?::[0-9a-f]{0,4}){2,7}\b", "(address redacted)", detail, flags=re.I)
    return " - %s" % clip(detail, 160)


def _cache_path(url: str):
    if not CACHE["dir"]:
        return None
    return os.path.join(CACHE["dir"], hashlib.sha256(url.encode("utf-8")).hexdigest() + ".json")


def _cache_read(url: str):
    path = _cache_path(url)
    try:
        if path and time.time() - os.path.getmtime(path) <= CACHE["ttl"]:
            with open(path, encoding="utf-8") as handle:
                payload = json.load(handle)
            CACHE["hits"] += 1
            return payload
    except (OSError, ValueError):
        pass
    return None


def _cache_write(url: str, payload):
    path = _cache_path(url)
    if not path:
        return
    try:
        os.makedirs(CACHE["dir"], exist_ok=True)
        temp = path + ".tmp"
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
        os.replace(temp, path)
    except OSError:
        pass  # a cache that cannot be written must not fail the run


def http_get_json(url: str, timeout: float = DEFAULT_TIMEOUT, headers=None, retries: int = 1):
    """GET a URL and decode JSON, raising FetchError with a precise kind.

    With CACHE["dir"] set, a successful answer younger than CACHE["ttl"]
    seconds is served from disk instead of the network.
    """
    cached = _cache_read(url)
    if cached is not None:
        return cached
    request_headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/plain;q=0.5"}
    if headers:
        request_headers.update(headers)

    attempt = 0
    while True:
        request = urllib.request.Request(url, headers=request_headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(4 * 1024 * 1024)
                charset = response.headers.get_content_charset() or "utf-8"
                text = raw.decode(charset, "replace")
            try:
                payload = json.loads(text)
            except ValueError as exc:
                raise FetchError("bad_response", "endpoint returned non-JSON content (%s)" % exc)
            _cache_write(url, payload)
            return payload
        except urllib.error.HTTPError as exc:
            status = exc.code
            retry_after = None
            remaining = None
            if exc.headers is not None:
                retry_after = exc.headers.get("Retry-After")
                remaining = exc.headers.get("X-RateLimit-Remaining")
            try:
                detail = exc.read(400).decode("utf-8", "replace")
            except Exception:
                detail = ""
            # GitHub signals its primary limit with remaining=0 and its secondary
            # (abuse) limit with a 403 that says "rate limit" or "abuse", or sends Retry-After.
            body = detail.lower()
            secondary = status == 403 and (
                "rate limit" in body or "abuse" in body or bool(retry_after)
            )
            if status == 429 or (status == 403 and (remaining == "0" or secondary)):
                wait = _retry_seconds(retry_after)
                if status == 429 and wait is not None and wait <= 3 and attempt < retries:
                    attempt += 1
                    time.sleep(wait)
                    continue
                hint = ""
                reset = exc.headers.get("X-RateLimit-Reset") if exc.headers is not None else None
                if wait is None and reset and reset.isdigit():
                    wait = max(0.0, int(reset) - time.time())
                if retry_after:
                    hint = " (retry after %ss)" % retry_after
                elif remaining == "0" or secondary:
                    hint = " (rate limit exhausted; wait"
                    if reset and reset.isdigit():
                        hint += " until %s" % datetime.fromtimestamp(int(reset), timezone.utc).strftime("%H:%M:%SZ")
                    hint += ")"
                raise FetchError(
                    "rate_limited",
                    "HTTP %d rate limited%s%s" % (status, hint, _detail_suffix(detail)),
                    status,
                    retry_after,
                    wait,
                )
            if status == 403:
                raise FetchError(
                    "forbidden",
                    "HTTP 403 (blocked or requires credentials)%s" % _detail_suffix(detail),
                    status,
                )
            if status == 404:
                raise FetchError("not_found", "HTTP 404%s" % _detail_suffix(detail), status)
            if 500 <= status < 600 and attempt < retries:
                attempt += 1
                time.sleep(0.6 * attempt)
                continue
            kind = "server_error" if status >= 500 else "http_error"
            raise FetchError(kind, "HTTP %d%s" % (status, _detail_suffix(detail)), status)
        except socket.timeout:
            if attempt < retries:
                attempt += 1
                time.sleep(0.4 * attempt)
                continue
            raise FetchError("timeout", "request timed out after %.0fs" % timeout)
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", None)
            if isinstance(reason, socket.timeout):
                if attempt < retries:
                    attempt += 1
                    time.sleep(0.4 * attempt)
                    continue
                raise FetchError("timeout", "request timed out after %.0fs" % timeout)
            raise FetchError("network_error", "network error: %s" % (reason or exc))
        except (OSError, http.client.HTTPException) as exc:
            # OSError covers TLS and connection resets; HTTPException covers
            # truncated bodies (IncompleteRead) and dropped connections.
            raise FetchError("network_error", "network error: %s" % (exc.__class__.__name__ if not str(exc) else exc))


def _int_or_none(value):
    return int(value) if isinstance(value, (int, float)) else None


def _retry_seconds(value):
    """Retry-After as seconds, or None when absent or given as an HTTP date."""
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return None


def _require_list(payload, key, source):
    """A 200 response without the expected list is a broken answer, not an empty one."""
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise FetchError("bad_response", "%s response has no '%s' list" % (source, key))
    return payload[key]


# ---------------------------------------------------------------------------
# Providers. Each returns one query record with status + items + source URL.
# ---------------------------------------------------------------------------


def _query(source: str, keyword: str, url: str):
    return {
        "source": source,
        "keyword": keyword,
        "endpoint": url,
        "status": "pending",
        "http_status": None,
        "error": None,
        "total": None,
        "total_is_capped": False,
        "items": [],
        "retrieved_at": None,
        "note": None,
    }


def _mark_failure(query, exc: FetchError):
    query["status"] = exc.kind
    query["error"] = exc.message
    query["http_status"] = exc.http_status
    query["retrieved_at"] = _now_iso()
    if exc.wait_seconds is not None:
        query["retry_wait"] = round(exc.wait_seconds, 1)
    return query


def github_query(keyword: str, timeout: float = DEFAULT_TIMEOUT, per_page: int = DEFAULT_LIMIT, token=None):
    """GitHub repository search, phrase-narrowed to name/description.

    A multi-word keyword is quoted so "receipt tracker" does not match every
    repository that mentions receipt and tracker anywhere. Archived
    repositories are left out (archived:false): a read-only project is not a
    competitor in the market today.
    """
    phrase = keyword.replace('"', "").strip()
    if " " in phrase:
        search = '"%s" in:name,description archived:false' % phrase
    else:
        search = "%s in:name,description archived:false" % phrase
    params = urllib.parse.urlencode(
        {"q": search, "sort": "stars", "order": "desc", "per_page": per_page}
    )
    url = GITHUB_ENDPOINT + "?" + params
    query = _query("github", keyword, url)
    query["search_expression"] = search
    query["search_url"] = "https://github.com/search?" + urllib.parse.urlencode(
        {"q": search, "type": "repositories", "s": "stars", "o": "desc"}
    )
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer %s" % token
    try:
        payload = http_get_json(url, timeout=timeout, headers=headers)
        raw_items = _require_list(payload, "items", "GitHub")
    except FetchError as exc:
        return _mark_failure(query, exc)
    query["status"] = "ok"
    query["http_status"] = 200
    query["retrieved_at"] = _now_iso()
    total = payload.get("total_count")
    query["total"] = int(total) if isinstance(total, (int, float)) else None
    items = []
    for item in raw_items[:per_page]:
        items.append(
            {
                "name": item.get("full_name") or "",
                "url": item.get("html_url") or "",
                "stars": int(item.get("stargazers_count") or 0),
                "forks": int(item.get("forks_count") or 0),
                "pushed_at": item.get("pushed_at"),
                "created_at": item.get("created_at"),
                "description": clip(item.get("description") or "", 160),
                "language": item.get("language"),
                "archived": bool(item.get("archived")),
            }
        )
    query["items"] = items
    if payload.get("incomplete_results"):
        query["note"] = "GitHub flagged these results as incomplete (index timeout)."
    return query


def hn_query(keyword: str, timeout: float = DEFAULT_TIMEOUT, per_page: int = 20):
    """Hacker News story search via Algolia (free, no key).

    A multi-word keyword is quoted, as on GitHub: unquoted Algolia queries
    return an estimated nbHits (exhaustiveNbHits=false) that moved from 248 to
    495 between two runs of "receipt tracker", and match unrelated stories
    ("read-receipt trackers"). A quoted phrase usually returns an exhaustive
    count; when it does not, count_is_approximate stays true and a warning prints.
    """
    phrase = keyword.replace('"', "").strip()
    search = '"%s"' % phrase if " " in phrase else phrase
    params = urllib.parse.urlencode({"query": search, "tags": "story", "hitsPerPage": per_page})
    url = HN_ENDPOINT + "?" + params
    query = _query("hackernews", keyword, url)
    query["search_expression"] = search
    query["search_url"] = "https://hn.algolia.com/?" + urllib.parse.urlencode(
        {"query": search, "type": "story", "sort": "byPopularity", "dateRange": "all"}
    )
    try:
        payload = http_get_json(url, timeout=timeout)
        hits = _require_list(payload, "hits", "Hacker News")
    except FetchError as exc:
        return _mark_failure(query, exc)
    query["status"] = "ok"
    query["http_status"] = 200
    query["retrieved_at"] = _now_iso()
    total = payload.get("nbHits")
    query["total"] = int(total) if isinstance(total, (int, float)) else None
    # Algolia estimates nbHits on large result sets and the estimate moves
    # between runs; newer responses flag it in exhaustive.nbHits instead.
    exhaustive = payload.get("exhaustiveNbHits")
    if exhaustive is None and isinstance(payload.get("exhaustive"), dict):
        exhaustive = payload["exhaustive"].get("nbHits")
    query["count_is_approximate"] = exhaustive is False
    items = []
    for hit in hits[:per_page]:
        object_id = hit.get("objectID") or ""
        items.append(
            {
                "title": clip(hit.get("title") or "", 140),
                "points": int(hit.get("points") or 0),
                "comments": int(hit.get("num_comments") or 0),
                "created_at": hit.get("created_at"),
                "url": hit.get("url") or "https://news.ycombinator.com/item?id=%s" % object_id,
                "hn_url": "https://news.ycombinator.com/item?id=%s" % object_id,
                "author": hit.get("author"),
            }
        )
    query["items"] = items
    return query


def itunes_query(keyword: str, timeout: float = DEFAULT_TIMEOUT, country: str = "us", limit: int = 20):
    """Apple iTunes Search API (free, no key). resultCount is capped by `limit`."""
    params = urllib.parse.urlencode(
        {"term": keyword, "entity": "software", "limit": limit, "country": country}
    )
    url = ITUNES_ENDPOINT + "?" + params
    query = _query("itunes", keyword, url)
    query["country"] = country
    # The App Store has no public web search page; the API answer itself is the link.
    query["search_url"] = url
    try:
        payload = http_get_json(url, timeout=timeout)
        results = _require_list(payload, "results", "iTunes")
    except FetchError as exc:
        return _mark_failure(query, exc)
    query["status"] = "ok"
    query["http_status"] = 200
    query["retrieved_at"] = _now_iso()
    result_count = payload.get("resultCount")
    # resultCount missing: count what was actually returned, never assume 0.
    query["total"] = int(result_count) if isinstance(result_count, (int, float)) else len(results)
    query["total_is_capped"] = True
    items = []
    for item in results[:limit]:
        rating = item.get("averageUserRating")
        items.append(
            {
                "name": clip(item.get("trackName") or "", 120),
                "seller": clip(item.get("sellerName") or "", 80),
                "rating": round(float(rating), 2) if isinstance(rating, (int, float)) else None,
                # Missing fields stay None (unverified), never 0.
                "ratings": _int_or_none(item.get("userRatingCount")),
                "price": float(item["price"]) if isinstance(item.get("price"), (int, float)) else None,
                "price_text": item.get("formattedPrice") or "",
                "url": item.get("trackViewUrl") or "",
                "updated_at": item.get("currentVersionReleaseDate"),
                "genre": item.get("primaryGenreName"),
                "description": clip(item.get("description") or "", 300),
            }
        )
    query["items"] = items
    return query


def npm_search(keyword: str, timeout: float = DEFAULT_TIMEOUT, size: int = DEFAULT_LIMIT):
    """npm registry full-text search (free, no key)."""
    params = urllib.parse.urlencode({"text": keyword, "size": size})
    url = NPM_SEARCH_ENDPOINT + "?" + params
    query = _query("npm", keyword, url)
    query["search_url"] = "https://www.npmjs.com/search?" + urllib.parse.urlencode({"q": keyword})
    try:
        payload = http_get_json(url, timeout=timeout)
        objects = _require_list(payload, "objects", "npm")
    except FetchError as exc:
        return _mark_failure(query, exc)
    query["status"] = "ok"
    query["http_status"] = 200
    query["retrieved_at"] = _now_iso()
    total = payload.get("total")
    query["total"] = int(total) if isinstance(total, (int, float)) else None
    items = []
    for obj in objects[:size]:
        package = obj.get("package") or {}
        items.append(
            {
                "name": package.get("name") or "",
                "version": package.get("version") or "",
                "updated_at": package.get("date"),
                "description": clip(package.get("description") or "", 140),
                "url": (package.get("links") or {}).get("npm") or "",
            }
        )
    query["items"] = items
    return query


def _check_registry(url: str, registry: str, slug: str, timeout: float):
    entry = {"registry": registry, "slug": slug, "url": url, "status": "unknown", "error": None}
    try:
        http_get_json(url, timeout=timeout)
    except FetchError as exc:
        if exc.kind == "not_found":
            entry["status"] = "free"
        else:
            entry["status"] = "unknown"
            entry["error"] = exc.message
        return entry
    entry["status"] = "taken"
    return entry


def name_availability(keyword: str, timeout: float = DEFAULT_TIMEOUT):
    """Is the obvious package name already taken? (npm + PyPI exact lookup)"""
    slug = slugify(keyword)
    return {
        "keyword": keyword,
        "slug": slug,
        "npm": _check_registry(NPM_PACKAGE_ENDPOINT % urllib.parse.quote(slug), "npm", slug, timeout),
        "pypi": _check_registry(PYPI_ENDPOINT % urllib.parse.quote(slug), "pypi", slug, timeout),
    }


DEV_TOKENS = set(
    """api sdk cli npm pypi library framework agent llm mcp plugin extension webhook
    docker kubernetes database orm compiler linter devops git python javascript
    typescript rust golang server self-hosted open-source oss ide vscode terminal
    shell bash json yaml graphql rest bot automation cron scraper parser""".split()
)


def detect_dev_mode(idea: str, keywords):
    blob = " %s %s " % (idea or "", " ".join(keywords or []))
    blob = blob.lower()
    hits = []
    for token in sorted(DEV_TOKENS):
        if re.search(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])", blob):
            hits.append(token)
    if hits:
        return True, "developer-surface keywords found: %s" % ", ".join(hits)
    return False, "no developer-surface keywords found (use --dev to force a package check)"


# ---------------------------------------------------------------------------
# Small helpers for dates, names, formatting
# ---------------------------------------------------------------------------


def clip(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


def _parse_iso(value):
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _within_days(value, days: int, now) -> bool:
    stamp = _parse_iso(value)
    if stamp is None:
        return False
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return (now - stamp).days <= days


def _find_query(queries, keyword: str):
    for query in queries or []:
        if query.get("keyword") == keyword:
            return query
    return None


def _keyword_tokens(keyword: str):
    return [token for token in re.split(r"[^0-9a-z\uac00-\ud7a3]+", (keyword or "").lower()) if token]


def _name_matches(name: str, tokens) -> bool:
    if not tokens:
        return False
    flat = re.sub(r"[^0-9a-z\uac00-\ud7a3]+", " ", (name or "").lower())
    return all(token in flat for token in tokens)


# ---------------------------------------------------------------------------
# Relevance: is a returned row the same product or market as the idea?
# ---------------------------------------------------------------------------

RELEVANCE_LABELS = ("direct", "adjacent", "unrelated", "unverified")
RELEVANCE_RANK = {"direct": 3, "adjacent": 2, "unverified": 1, "unrelated": 0}

# Phrases that contain a common product word but name a different thing
# ("read receipt" is a chat feature, not a receipt for an expense). A row that
# carries one is "unrelated" unless the idea itself uses the phrase.
# shortcut: hand-kept list; add a pair when a live run shows a new false friend.
SENSE_TRAPS = (
    "read receipt",
    "torrent tracker",
    "bittorrent tracker",
    "issue tracker",
    "bug tracker",
    "gps tracker",
)

_STEM_SUFFIXES = ("ings", "ers", "ing", "ies", "es", "er", "ed", "s")


def _stem(token: str) -> str:
    """Crude English stem so tracker/tracking/trackers and receipt/receipts meet."""
    if not token or not token.isascii():
        return token
    for suffix in _STEM_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


def _relevance_text(text: str) -> str:
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    return unicodedata.normalize("NFKC", text).lower()


def _stem_hit(stem: str, stems, norm: str) -> bool:
    if not stem:
        return False
    if not stem.isascii():
        return stem in norm  # Hangul: particles attach, so match inside words
    for other in stems:
        if other == stem:
            return True
        if len(stem) >= 4 and len(other) >= 4 and (other.startswith(stem) or stem.startswith(other)):
            return True
    return False


def _foreign_script(text: str) -> bool:
    """True when most letters are neither Latin nor Hangul (rules cannot read it)."""
    latin = hangul = other = 0
    for char in text or "":
        if not char.isalpha():
            continue
        if char.isascii():
            latin += 1
        elif "\uac00" <= char <= "\ud7a3":
            hangul += 1
        else:
            other += 1
    return other > latin + hangul


def idea_terms(idea: str):
    """Content words of the whole idea, in order (stopwords and category labels dropped)."""
    terms = []
    for run in _word_runs(idea):
        for token in run:
            if token not in terms:
                terms.append(token)
    return terms


# Words that say what kind of software it is rather than what it handles: "menu planner"
# is about menus, "재고 관리" about stock. The handled noun is the phrase's real head.
FUNCTION_HEADS = KO_GENERIC_HEADS | set(
    "app apps tool tools system software platform service management manager tracker tracking "
    "planner scanner maker builder generator organizer log logger list assistant "
    "정리 기록 앱 알림 도우미".split()
)


_FUNCTION_STEMS = {_stem(word) for word in FUNCTION_HEADS}


def _phrase_modifiers(phrase: str):
    """(stems of the words before the head noun, the head) for a searched phrase.
    "cafe inventory" -> ({"cafe"}, "inventory"); "inventory management" -> (set(), "inventory").
    Words are particle-stripped (idea_terms) and compared as stems, so "trackers" and
    "카페의 재고" read like "tracker" and "카페 재고"."""
    core = [token for token in idea_terms(phrase) if _stem(token) not in _FUNCTION_STEMS]
    if len(core) < 2:
        return set(), core[0] if core else ""
    return {_stem(token) for token in core[:-1]}, core[-1]


def classify_relevance(name: str, text: str, phrase: str, idea: str):
    """Deterministic fit of one returned row: direct, adjacent, unrelated, unverified.

    direct     every word of the searched phrase appears in the row's name or text
    adjacent   the row shares at least one other word of the idea, and not only the
               words that modify the phrase's head ("cafe" in "cafe inventory")
    unrelated  a false-friend phrase (SENSE_TRAPS), or no shared word at all
    unverified the description is in a script the rules cannot read
    Returns (label, reason).
    """
    norm = _relevance_text("%s %s" % (name or "", text or ""))
    stems = [_stem(token) for token in _TOKEN_RE.findall(norm)]
    phrase_stems = [_stem(token) for token in _keyword_tokens(phrase)]
    idea_stems = [_stem(token) for token in idea_terms(idea)]
    idea_norm = " ".join(idea_stems + phrase_stems)
    for trap in SENSE_TRAPS:
        trap_stems = [_stem(word) for word in trap.split()]
        if not any(stem in phrase_stems for stem in trap_stems):
            continue
        joined = " ".join(stems)
        if " ".join(trap_stems) in joined and " ".join(trap_stems) not in idea_norm:
            return "unrelated", 'contains "%s", a different product' % trap
    if text and _foreign_script(text):
        return "unverified", "description is in a script these rules cannot read"
    if phrase_stems and all(_stem_hit(stem, stems, norm) for stem in phrase_stems):
        return "direct", "names every word of the searched phrase"
    shared = [stem for stem in idea_stems + phrase_stems if _stem_hit(stem, stems, norm)]
    modifiers, head = _phrase_modifiers(phrase)
    if shared and set(shared) <= modifiers:
        # "La La Land Cafe" for "cafe inventory": a cafe's own app, not an inventory tool.
        return "unrelated", 'shares only "%s", which says who it is for, not "%s"' % (", ".join(sorted(set(shared))), head)
    if shared:
        return "adjacent", "shares: %s" % ", ".join(sorted(set(shared)))
    return "unrelated", "shares no word with the idea"


def _row_text(source: str, item):
    """(name, text) a row is judged on: the repo name without its owner, a story title, an app."""
    if source == "github":
        return (item.get("name") or "").split("/")[-1], item.get("description") or ""
    if source == "hackernews":
        return item.get("title") or "", ""
    return item.get("name") or "", " ".join(
        part for part in (item.get("genre"), item.get("description")) if part
    )


GAME_GENRES = ("Games", "게임")
_GAME_WORDS = re.compile(r"\bgam(e|es|ing)\b|게임", re.IGNORECASE)
# Any symbol but "&" and apostrophes ends a name segment ("Games & Puzzles", "Papa’s Cafe" stay whole);
# a dot between digits is a version number ("Game 7.0 Stats").
_NAME_SEGMENTS = re.compile(r"(?<!\d)\.|\.(?!\d)|[^\w\s&'’.]+")
# Words that may follow "game" when the app is still a game: "Cafe Game Simulator", "Cooking Games for Kids 2".
_GAME_TAIL = {"sim", "simulator", "simulators", "tycoon", "for", "kids", "free", "online", "offline", "hd", "edition"}


def _named_game(name):
    """True when a part of the app name ends in "game": "Cafe- Cooking Game", not "Game Plan Planner".

    Noun phrases are head-final in English and Korean, so "game" leading a phrase is a modifier;
    only a short list of game-store tails and numbers may follow it.
    """
    for segment in _NAME_SEGMENTS.split(name or ""):
        words = re.findall(r"\w+", segment.lower())
        for i, word in enumerate(words):
            # "Scorekeeper for Board Games" is a tool for games; "Cooking Games for Kids" is a game.
            if (word in ("game", "games", "gaming") or word.endswith("게임")) and "for" not in words[:i]:
                if all(w in _GAME_TAIL or w.isdigit() for w in words[i + 1:]):
                    return True
    return False


def annotate_relevance(queries, idea: str):
    """Tag every returned row in place with relevance + reason; raw rows stay intact."""
    for query in queries or []:
        if query.get("status") != "ok":
            continue
        source = "itunes" if query.get("source") == "itunes" else query.get("source")
        about_games = bool(_GAME_WORDS.search("%s %s" % (idea or "", query.get("keyword") or "")))
        for item in query.get("items") or []:
            name, text = _row_text(source, item)
            label, reason = classify_relevance(name, text, query.get("keyword") or "", idea)
            # An exact match is dropped only by its App Store genre: a name like "Scorekeeper for
            # Board Games" can be a direct competitor of a non-game idea.
            named_game = label != "direct" and _named_game(item.get("name"))
            if source == "itunes" and not about_games and (item.get("genre") in GAME_GENRES or named_game):
                # "cafe inventory" returns cafe-management games with tens of thousands of ratings;
                # some file under Education or Entertainment but say "Game" in the name.
                item["relevance"] = "unrelated"
                item["relevance_reason"] = (
                    "a game (App Store genre %s); the idea is not a game" % item["genre"]
                    if item.get("genre") in GAME_GENRES
                    else 'a game ("game" in its name); the idea is not a game'
                )
                continue
            item["relevance"] = label
            item["relevance_reason"] = reason


def judged_scope(idea: str, primary: str, candidates, queries):
    """What the verdict actually covers, versus what the person asked about.

    Words of the idea that are not in the baseline query ("couples" in
    "menu planner for couples") were not part of the scored search. The niche
    is only judged when retrieved rows mention one of those words.
    """
    if not idea or idea == ", ".join(candidates):
        return {"judged": primary, "left_out": [], "niche_rows": None, "niche_on_hold": False}
    base = [_stem(token) for token in _keyword_tokens(primary)]
    left_out = [term for term in idea_terms(idea) if not _stem_hit(_stem(term), base, primary.lower())]
    rows = 0
    for query in queries:
        if query.get("status") != "ok" or query.get("keyword") != primary:
            continue
        source = "itunes" if query.get("source") == "itunes" else query.get("source")
        for item in _kept(query.get("items")):
            name, text = _row_text(source, item)
            norm = _relevance_text("%s %s" % (name, text))
            stems = [_stem(token) for token in _TOKEN_RE.findall(norm)]
            if any(_stem_hit(_stem(term), stems, norm) for term in left_out):
                rows += 1
    return {
        "judged": primary,
        "left_out": left_out,
        "niche_rows": rows if left_out else None,
        "niche_on_hold": bool(left_out) and rows == 0,
    }


def _kept(items):
    """Rows that may count toward a score: everything not judged unrelated."""
    return [item for item in items or [] if item.get("relevance") != "unrelated"]


def _best(items, key):
    """Strongest row, preferring verified fit over raw size."""
    kept = _kept(items)
    if not kept:
        return None
    return max(kept, key=lambda item: (RELEVANCE_RANK.get(item.get("relevance"), 1) >= 2, key(item)))


def _fmt_int(value) -> str:
    if value is None:
        return "n/a"
    try:
        return "{:,}".format(int(value))
    except (TypeError, ValueError):
        return str(value)


# ---------------------------------------------------------------------------
# Scoring: transparent, rule-based, and null when evidence is missing
# ---------------------------------------------------------------------------

# Saturation counts how many players there are; the reality signal measures how
# far the strongest one got. No raw number feeds both: top-repo stars and the
# most-rated app's ratings are reality inputs only, while saturation counts
# established players (repos with >= 100 stars, apps with >= 1,000 ratings).
ESTABLISHED_REPO_STARS = 100
ESTABLISHED_APP_RATINGS = 1000

SATURATION_WEIGHTS = {
    "GitHub breadth": 0.22,
    "GitHub established repos": 0.14,
    "Hacker News volume": 0.14,
    "App Store presence": 0.20,
    "App Store established apps": 0.30,
}

REALITY_WEIGHTS = {
    "GitHub traction": 0.22,
    "GitHub momentum": 0.22,
    "Hacker News engagement": 0.18,
    "App Store traction": 0.20,
    "Monetization evidence": 0.18,
}


def _ratio_log(value, reference: float):
    """Map a count onto 0..1 on a log scale, hitting 1.0 at `reference`."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return 0.0
    denominator = math.log10(1.0 + float(reference))
    if denominator <= 0:
        return 1.0
    return round(min(1.0, math.log10(1.0 + number) / denominator), 4)


def _weighted_score(components):
    total_weight = 0.0
    accumulated = 0.0
    used = []
    for component in components:
        if component["value"] is None:
            continue
        total_weight += component["weight"]
        accumulated += component["weight"] * component["value"]
        used.append(component["name"])
    if total_weight == 0:
        return None, used
    return round(100.0 * accumulated / total_weight, 1), used


def tier_for(saturation):
    if saturation is None:
        return "UNKNOWN"
    if saturation < 30:
        return "BLUE OCEAN"
    if saturation < 55:
        return "FILLING UP"
    if saturation < 75:
        return "CROWDED"
    return "RED OCEAN"


def duplicate_likelihood(saturation, facts):
    if saturation is None:
        return "unverified"
    stars = facts.get("github_top_stars") or 0
    direct = facts.get("github_direct_matches") or 0
    if saturation >= 70 or stars >= 5000 or direct >= 3:
        return "high"
    if saturation >= 40 or stars >= 500 or direct >= 1:
        return "medium"
    return "low"


def confidence_for(ok_sources, evidence_items, coverage=1.0):
    """coverage: the share of score weight that was actually measured (0..1)."""
    if ok_sources >= 3 and evidence_items >= 12 and coverage >= 0.75:
        return "high"
    if ok_sources >= 2 and evidence_items >= 5:
        return "medium"
    if ok_sources >= 1:
        return "low"
    return "none"


def score_facts(facts):
    """Turn raw counts into a saturation score, a reality signal, and a tier.

    Each component carries a raw number and a unit key, never a formatted
    sentence, so the same score can be rendered in any language.
    """
    sat_components = [
        _component(
            "GitHub breadth",
            SATURATION_WEIGHTS["GitHub breadth"],
            _ratio_log(facts.get("github_total"), 5000),
            facts.get("github_total"),
            "repos",
            "gh_total",
        ),
        _component(
            "GitHub established repos",
            SATURATION_WEIGHTS["GitHub established repos"],
            # Out of the returned rows (default 5), so 3 established repos is full.
            None if facts.get("github_established") is None else min(1.0, facts["github_established"] / 3.0),
            facts.get("github_established"),
            "repos_est",
            "gh_established",
        ),
        _component(
            "Hacker News volume",
            SATURATION_WEIGHTS["Hacker News volume"],
            # A quoted phrase saturates at 100 stories; a single word is a much
            # looser match, so it keeps the 1.0 reference of 300.
            _ratio_log(facts.get("hn_total"), 100 if " " in (facts.get("baseline_keyword") or "") else 300),
            facts.get("hn_total"),
            "stories",
            "hn_total",
        ),
        _component(
            "App Store presence",
            SATURATION_WEIGHTS["App Store presence"],
            # iTunes fills its 20 slots for almost any phrase, so the raw
            # resultCount saturated at 8; only rows not judged unrelated count, out of 10.
            None if facts.get("ios_relevant_apps") is None else min(1.0, facts["ios_relevant_apps"] / 10.0),
            facts.get("ios_relevant_apps"),
            "apps_rel",
            "ios_relevant",
        ),
        _component(
            "App Store established apps",
            SATURATION_WEIGHTS["App Store established apps"],
            None if facts.get("ios_established_apps") is None else min(1.0, facts["ios_established_apps"] / 5.0),
            facts.get("ios_established_apps"),
            "apps_est",
            "ios_established",
        ),
    ]

    reality_components = [
        _component(
            "GitHub traction",
            REALITY_WEIGHTS["GitHub traction"],
            _ratio_log(facts.get("github_top_stars"), 20000),
            facts.get("github_top_stars"),
            "stars",
            "gh_stars",
        ),
        _component(
            "GitHub momentum",
            REALITY_WEIGHTS["GitHub momentum"],
            facts.get("github_recent_ratio"),
            facts.get("github_recent_ratio"),
            "ratio",
            "gh_pushed",
        ),
        _component(
            "Hacker News engagement",
            REALITY_WEIGHTS["Hacker News engagement"],
            _ratio_log(facts.get("hn_max_engagement"), 300),
            facts.get("hn_max_engagement"),
            "points",
            "hn_engagement",
        ),
        _component(
            "App Store traction",
            REALITY_WEIGHTS["App Store traction"],
            _ratio_log(facts.get("ios_max_ratings"), 20000),
            facts.get("ios_max_ratings"),
            "ratings",
            "ios_ratings",
        ),
        _component(
            "Monetization evidence",
            REALITY_WEIGHTS["Monetization evidence"],
            # 0 paid apps is not "no monetization": free + in-app subscription apps
            # also report price 0, so only a positive count is evidence.
            1.0 if (facts.get("ios_paid_apps") or 0) > 0 else None,
            facts.get("ios_paid_apps"),
            "paid",
            "ios_paid",
        ),
    ]

    if facts.get("ios_paid_apps") == 0:
        reality_components[-1]["status"] = "unmeasurable"
    saturation, sat_used = _weighted_score(sat_components)
    reality, reality_used = _weighted_score(reality_components)
    coverage = {
        "saturation": _coverage(sat_components),
        "reality": _coverage(reality_components),
    }

    if saturation is not None:
        saturation = round(saturation, 1)
    if reality is not None:
        reality = int(round(reality))

    return {
        "saturation_tier": tier_for(saturation),
        "saturation_score": saturation,
        "reality_signal": reality,
        "duplicate_likelihood": duplicate_likelihood(saturation, facts),
        "confidence": confidence_for(
            len(facts.get("_ok_sources") or []),
            facts.get("_evidence_items") or 0,
            min(coverage["saturation"], coverage["reality"]),
        ),
        "coverage": coverage,
        "components": {"saturation": sat_components, "reality": reality_components},
        "components_used": {"saturation": sat_used, "reality": reality_used},
    }


def _coverage(components):
    """Share of the score's weight that had a measured value."""
    total = sum(component["weight"] for component in components)
    measured = sum(component["weight"] for component in components if component["value"] is not None)
    return round(measured / total, 3) if total else 0.0


def _component(name, weight, value, raw, unit, basis_key):
    return {
        "name": name,
        "weight": weight,
        "value": value,
        "raw": raw,
        "unit": unit,
        "basis_key": basis_key,
    }


def _pct(value) -> str:
    if value is None:
        return "n/a"
    return "%d%%" % int(round(float(value) * 100))


def verdict_sentence(tier, keyword, facts, lang="en"):
    """One honest sentence per tier, in the requested report language."""
    has_demand_meter = facts.get("reality_signal") is not None
    if lang == "ko":
        mapping = {
            "UNKNOWN": "무료 API에서 쓸 만한 자료를 하나도 받지 못해 판정할 수 없습니다. 실패한 출처와 대신 확인할 곳은 아래에 정리했습니다.",
            "BLUE OCEAN": '"%s"(으)로 공개된 직접 경쟁 제품이 거의 없습니다. 열린 공간일 수 있지만, 경쟁자가 없다는 것은 수요가 아직 증명되지 않았다는 뜻이기도 합니다.',
            "FILLING UP": '"%s" 수요를 이미 다루는 실제 제품이 몇 개 있습니다. 시장의 모양은 보이므로 차별점을 구체적으로 만들어야 합니다.',
            "CROWDED": '"%s" 영역은 이미 채워져 있습니다. 실제 사용 흔적이 있는 제품들이 자리 잡고 있어, 단순 복제가 아니라 뾰족한 차별화가 필요합니다.',
            "RED OCEAN": '"%s" 영역은 포화 상태입니다. 활발히 운영되는 제품이 다수이고 견인력도 큽니다. 일반적인 신규 진입은 성공 확률이 낮고, 특정 니치·가격·워크플로로 좁혀야 합니다.',
        }
    else:
        mapping = {
            "UNKNOWN": "No free source returned usable data, so no verdict is possible. The failed sources and the places to look by hand are listed below.",
            "BLUE OCEAN": 'Almost no public direct matches for "%s". That can be an open space - or demand that nobody has proven yet.',
            "FILLING UP": 'A handful of real products already serve the "%s" need. The market has a visible shape, so differentiation has to be concrete.',
            "CROWDED": '"%s" is already well populated: established products with real usage are in place. A plain clone loses; a sharp wedge is required.',
            "RED OCEAN": '"%s" is saturated: many active, well-trafficked products compete for the same need. A generic entrant has low odds - compete on a specific niche, price, or workflow.',
        }
    sentence = mapping.get(tier, mapping["UNKNOWN"])
    if tier == "BLUE OCEAN" and has_demand_meter and (facts.get("reality_signal") or 0) < 25:
        if lang == "ko":
            sentence += " 실수요 신호도 낮습니다(경쟁 부재 + 반응 부재 = 미검증 시장일 가능성)."
        else:
            sentence += " Demand evidence is also thin (no competitors + no engagement = an unproven market)."
    return sentence % keyword if "%s" in sentence else sentence


# ---------------------------------------------------------------------------
# Report assembly
# ---------------------------------------------------------------------------


STRONGER_PHRASE_FACTOR = 10


def _modifies(phrase, primary, idea):
    """True when `phrase` comes before `primary` in one noun chain of the idea.
    Runs split at stopwords, commas and 또는, and particles are already stripped, so
    "동네 카페 재고를 관리하는 앱" counts and "영수증 관리 또는 경비 정리" does not."""
    def at(run, words):
        return next((i for i in range(len(run) - len(words) + 1) if run[i:i + len(words)] == words), None)
    for run in _word_runs(idea or ""):
        start, base = at(run, phrase.split()), at(run, primary.split())
        if start is not None and base is not None and start < base:
            return True
    return False


def _max_related_ratings(queries):
    """Most ratings on a related app; 0 when the searches answered with no related app,
    None when nothing answered or the answer omitted rating counts (unknown is not 0)."""
    answered = [query for query in queries if query.get("status") == "ok"]
    if not answered:
        return None
    related = [item for query in answered for item in (query.get("items") or []) if item.get("relevance") != "unrelated"]
    known = [item["ratings"] for item in related if isinstance(item.get("ratings"), (int, float)) and not isinstance(item.get("ratings"), bool)]
    if known:
        return max(known)
    return None if related else 0


def stronger_app_phrase(primary, ios_queries, alternatives):
    """(phrase, its max ratings, baseline max ratings) when another phrase's App Store
    evidence dwarfs the baseline's: an established app (1,000+ ratings) and 10x the baseline."""
    base = _max_related_ratings([query for query in ios_queries if query.get("country") == "kr"])
    if base is None:
        return None
    best = None
    for query in alternatives:
        top = _max_related_ratings([query])
        if top and top >= ESTABLISHED_APP_RATINGS and top >= STRONGER_PHRASE_FACTOR * max(base, 1):
            if best is None or top > best[1]:
                best = (query.get("keyword"), top, base)
    return best


def _safe_call(func, keyword, *args, **kwargs):
    """Run a provider and never let an unexpected bug kill the whole report."""
    try:
        return func(keyword, *args, **kwargs)
    except FetchError as exc:
        return _mark_failure(_query(getattr(func, "__name__", "unknown"), keyword, ""), exc)
    except Exception as exc:  # defensive: a provider bug must not crash the CLI
        query = _query(getattr(func, "__name__", "unknown"), keyword, "")
        query["status"] = "error"
        query["error"] = "unexpected provider error: %s" % exc
        query["retrieved_at"] = _now_iso()
        return query


def _rollup(queries):
    if not queries:
        return "skipped"
    statuses = [query.get("status") for query in queries]
    if all(status == "ok" for status in statuses):
        return "ok"
    if any(status == "ok" for status in statuses):
        return "partial"
    return statuses[0] or "error"


def build_facts(primary, gh_queries, hn_queries, ios_queries, npm_queries, name_checks, now=None):
    """Flatten retrieved evidence into the raw counts the scorer needs."""
    now = now or datetime.now(timezone.utc)
    tokens = _keyword_tokens(primary)
    facts = {
        "baseline_keyword": primary,
        "github_total": None,
        "github_top_stars": None,
        "github_recent_ratio": None,
        "github_direct_matches": None,
        "github_returned": None,
        "github_excluded_unrelated": None,
        "github_established": None,
        "hn_total": None,
        "hn_max_engagement": None,
        "hn_recent_share": None,
        "hn_returned": None,
        "hn_excluded_unrelated": None,
        "ios_app_count": None,
        "ios_max_ratings": None,
        "ios_paid_apps": None,
        "ios_rated_apps": None,
        "ios_excluded_unrelated": None,
        "ios_returned": None,
        "ios_relevant_apps": None,
        "ios_established_apps": None,
        "npm_total": None,
        "package_names": [],
        "_ok_sources": [],
        "_evidence_items": 0,
    }

    github = _find_query(gh_queries, primary)
    if github and github.get("status") == "ok":
        returned = github.get("items") or []
        items = _kept(returned)
        facts["github_total"] = github.get("total")
        facts["github_returned"] = len(returned)
        facts["github_excluded_unrelated"] = len(returned) - len(items)
        facts["github_top_stars"] = max([item["stars"] for item in items], default=0)
        if items:
            fresh = [item for item in items if _within_days(item.get("pushed_at"), 365, now)]
            facts["github_recent_ratio"] = round(len(fresh) / float(len(items)), 3)
        else:
            # Nothing returned: 0. Everything returned was unrelated: not measured.
            facts["github_recent_ratio"] = None if returned else 0.0
        facts["github_established"] = sum(
            1 for item in items if not item.get("archived") and item["stars"] >= ESTABLISHED_REPO_STARS
        )
        facts["github_direct_matches"] = sum(
            1 for item in items if _name_matches((item.get("name") or "").split("/")[-1], tokens)
        )
        facts["_ok_sources"].append("github")
        facts["_evidence_items"] += len(items)

    hackernews = _find_query(hn_queries, primary)
    if hackernews and hackernews.get("status") == "ok":
        returned = hackernews.get("items") or []
        items = _kept(returned)
        facts["hn_total"] = hackernews.get("total")
        facts["hn_returned"] = len(returned)
        facts["hn_excluded_unrelated"] = len(returned) - len(items)
        facts["hn_max_engagement"] = max(
            [item["points"] + item["comments"] for item in items], default=0
        )
        if items:
            recent = [item for item in items if _within_days(item.get("created_at"), 730, now)]
            facts["hn_recent_share"] = round(len(recent) / float(len(items)), 3)
        else:
            facts["hn_recent_share"] = None if returned else 0.0
        facts["_ok_sources"].append("hackernews")
        facts["_evidence_items"] += len(items)

    ios_items = []
    ios_counts = []
    ios_ok = False
    for query in ios_queries or []:
        if query.get("status") == "ok":
            ios_ok = True
            ios_counts.append(query.get("total") or 0)
            ios_items.extend(query.get("items") or [])
    ios_returned = len(ios_items)
    ios_items = _kept(ios_items)
    if ios_ok:
        facts["ios_app_count"] = max(ios_counts) if ios_counts else 0
        ratings = [item["ratings"] for item in ios_items if item.get("ratings") is not None]
        prices = [item["price"] for item in ios_items if item.get("price") is not None]
        # No app carried the field at all: unverified, not zero.
        facts["ios_max_ratings"] = max(ratings) if ratings else (0 if not ios_items else None)
        facts["ios_excluded_unrelated"] = ios_returned - len(ios_items)
        facts["ios_relevant_apps"] = len(ios_items)
        facts["ios_established_apps"] = sum(1 for count in ratings if count >= ESTABLISHED_APP_RATINGS)
        facts["ios_returned"] = ios_returned
        facts["ios_paid_apps"] = sum(1 for price in prices if price > 0) if prices or not ios_items else None
        facts["ios_rated_apps"] = sum(1 for count in ratings if count > 0)
        facts["_ok_sources"].append("appstore")
        facts["_evidence_items"] += len(ios_items)

    npm = _find_query(npm_queries or [], primary)
    if npm and npm.get("status") == "ok":
        facts["npm_total"] = npm.get("total")
        facts["_ok_sources"].append("npm")
        facts["_evidence_items"] += len(npm.get("items") or [])

    for check in name_checks or []:
        facts["package_names"].append(
            {
                "slug": check.get("slug"),
                "npm": (check.get("npm") or {}).get("status"),
                "pypi": (check.get("pypi") or {}).get("status"),
            }
        )

    return facts


# Sites with no free, key-less search API. The URL is a real entry point
# (homepage or a search page that exists); `web_search` is a site-restricted
# query an agent can paste into its own web search tool; `record` lists what to
# copy down if a matching page is opened. Nothing here is fetched or scored.
MANUAL_SITES = [
    {
        "group": "competitors",
        "site": "Product Hunt",
        "url": "https://www.producthunt.com/",
        "domain": "producthunt.com/products",
        "what_en": "Launches with the same promise; votes and comments show appetite.",
        "what_ko": "같은 약속을 내건 런칭과 투표·댓글 반응",
        "record": ["product URL", "launch date", "upvotes", "comment count", "pricing line"],
    },
    {
        "group": "competitors",
        "site": "Disquiet (KR maker community)",
        "url": "https://disquiet.io/products?q={q}",
        "domain": "disquiet.io",
        "what_en": "Korean makers building the same thing, and how the community reacted.",
        "what_ko": "한국 메이커가 이미 만들었는지, 반응은 어땠는지",
        "record": ["product URL", "maker", "posted date", "upvotes/comments"],
    },
    {
        "group": "competitors",
        "site": "BetaList",
        "url": "https://betalist.com/",
        "domain": "betalist.com/startups",
        "what_en": "Early-stage products with the same positioning.",
        "what_ko": "초기 단계 유사 제품",
        "record": ["startup URL", "featured date", "one-line pitch"],
    },
    {
        "group": "competitors",
        "site": "There's An AI For That",
        "url": "https://theresanaiforthat.com/",
        "domain": "theresanaiforthat.com/ai",
        "what_en": "Whether an AI wrapper already does this.",
        "what_ko": "AI 래퍼 제품이 이미 있는지",
        "record": ["listing URL", "pricing model", "listed/updated date"],
    },
    {
        "group": "ma",
        "site": "Flippa",
        "url": "https://flippa.com/search?query={q}",
        "domain": "flippa.com",
        "what_en": "Asking prices and revenue multiples for similar listings.",
        "what_ko": "유사 제품의 실제 매물 호가·매출 배수",
        "record": ["listing URL", "asking price", "monthly revenue/profit as listed", "listing date"],
    },
    {
        "group": "ma",
        "site": "Acquire.com",
        "url": "https://acquire.com/marketplaces-for-sale/?q={q}",
        "domain": "acquire.com",
        "what_en": "SaaS listings and their ARR multiples.",
        "what_ko": "SaaS 매물의 ARR 배수",
        "record": ["listing URL", "asking price", "TTM revenue as listed", "listing date"],
    },
    {
        "group": "ma",
        "site": "fello (KR micro-M&A)",
        "url": "https://www.fello.io/",
        "domain": "fello.io",
        "what_en": "Korean micro-M&A listings and buyer demand.",
        "what_ko": "한국 소규모 서비스 매물과 인수 수요",
        "record": ["listing URL", "asking price (KRW)", "monthly revenue as listed", "listing date"],
    },
]


def manual_checks(keyword: str, lang: str = "en"):
    """Where a free API cannot go: real search entry points, no invented results."""
    quoted = urllib.parse.quote_plus(keyword)
    korean = lang == "ko"
    checks = []
    for site in MANUAL_SITES:
        checks.append(
            {
                "group": site["group"],
                "site": site["site"],
                "url": site["url"].replace("{q}", quoted),
                "query": keyword,
                "web_search": 'site:%s "%s"' % (site["domain"], keyword),
                "record": list(site["record"]),
                "status": "not_checked",
                "what": site["what_ko"] if korean else site["what_en"],
            }
        )
    return checks


def _t(ko_flag, en_text, ko_text):
    return ko_text if ko_flag else en_text


SOURCE_LABELS = {
    "github": "GitHub",
    "hackernews": "Hacker News",
    "appstore": "App Store",
    "npm": "npm",
    "package_names": "Package names",
}


def _short_error(message):
    """Prefer the API's own message over the raw HTTP body."""
    text = " ".join((message or "").split())
    match = re.search(r'"message"\s*:\s*"([^"]{1,200})"', text)
    if match:
        return _short_error(match.group(1))
    if len(text) <= 120:
        return text
    return text[:117].rstrip() + "..."


def _build_warnings(sources, facts, primary, candidates, dev_mode, lang="en", authenticated=False):
    """Every gap in the evidence is stated, quantified, and localized."""
    ko = lang == "ko"
    warnings = []

    for name, block in sources.items():
        if not isinstance(block, dict) or not block.get("queries"):
            continue
        label = SOURCE_LABELS.get(name, name)
        queries = block["queries"]
        failed = [query for query in queries if query.get("status") != "ok"]
        if failed:
            statuses = sorted({str(query.get("status")) for query in failed})
            reason = _short_error(failed[0].get("error") or "")
            if len(failed) == len(queries) and len(statuses) == 1:
                warnings.append(
                    _t(
                        ko,
                        "%s: all %d queries failed (%s) - %s"
                        % (label, len(queries), statuses[0], reason),
                        "%s: 검색 %d건이 모두 실패했습니다(%s) - %s"
                        % (label, len(queries), statuses[0], reason),
                    )
                )
            else:
                keywords = ", ".join('"%s"' % query.get("keyword") for query in failed)
                warnings.append(
                    _t(
                        ko,
                        "%s: %d of %d queries failed (%s) for %s - %s"
                        % (label, len(failed), len(queries), ", ".join(statuses), keywords, reason),
                        "%s: 검색 %d/%d건 실패(%s) - %s - %s"
                        % (label, len(failed), len(queries), ", ".join(statuses), keywords, reason),
                    )
                )
            if name == "github" and "rate_limited" in statuses:
                warnings.append(
                    _t(
                        ko,
                        "Authenticated GitHub search allows 30 requests per minute; wait for the reset and re-run."
                        if authenticated
                        else "Unauthenticated GitHub search allows 10 requests per minute: set GITHUB_TOKEN to raise it to 30, or wait a minute and re-run with --cache-dir so answers that already worked are not fetched again.",
                        "인증된 GitHub 검색은 분당 30회까지입니다. 초기화 시각 뒤에 다시 실행하세요."
                        if authenticated
                        else "인증 없는 GitHub 검색은 분당 10회까지입니다. GITHUB_TOKEN을 설정하면 30회로 늘어나고, 1분 뒤 --cache-dir를 붙여 다시 실행하면 이미 받은 응답은 다시 가져오지 않습니다.",
                    )
                )
        if _rollup(queries) == "partial":
            warnings.append(
                _t(
                    ko,
                    "%s returned partial data; its weight was renormalized over the sources that answered." % label,
                    "%s 데이터가 일부만 들어왔습니다. 응답한 출처들로 가중치를 다시 나눠 계산했습니다." % label,
                )
            )

    if facts.get("github_total") is not None:
        warnings.append(
            _t(
                ko,
                "GitHub total_count is a search-index estimate for one quoted phrase, not a census of products.",
                "GitHub total_count는 한 검색구에 대한 색인 추정치이며 제품 전수 조사가 아닙니다.",
            )
        )
    if facts.get("ios_app_count") is not None:
        warnings.append(
            _t(
                ko,
                "iTunes resultCount is capped at 20 apps per query; treat it as presence of apps, not as market size.",
                "iTunes resultCount는 질의당 20개에서 잘립니다. 시장 규모가 아니라 앱 존재 신호로만 보세요.",
            )
        )
    if facts.get("hn_total") is not None:
        warnings.append(
            _t(
                ko,
                "Hacker News nbHits counts stories that contain the quoted phrase, not products.",
                "Hacker News nbHits는 제품 수가 아니라 따옴표로 묶은 검색구가 들어간 스토리 수입니다.",
            )
        )
    approximate = [
        query.get("keyword")
        for query in sources.get("hackernews", {}).get("queries", [])
        if query.get("status") == "ok" and query.get("count_is_approximate")
    ]
    if approximate:
        quoted = ", ".join('"%s"' % keyword for keyword in approximate)
        warnings.append(
            _t(
                ko,
                "Algolia flagged the Hacker News count for %s as approximate (exhaustive nbHits=false), so that total can shift between runs." % quoted,
                "Algolia가 %s의 Hacker News 건수를 근사치로 표시했습니다(exhaustive nbHits=false). 그 총계는 실행할 때마다 달라질 수 있습니다." % quoted,
            )
        )
    if facts.get("hn_recent_share") is not None:
        warnings.append(
            _t(
                ko,
                "Hacker News recency is measured across the returned relevance hits, not the full result set.",
                "Hacker News 최근성은 전체 결과가 아니라 반환된 관련도 상위 항목 기준입니다.",
            )
        )

    # A synonym that matches far more repositories than the baseline is a hint
    # that the idea lives inside a bigger, more crowded category.
    totals = [
        (query.get("keyword"), query.get("total"))
        for query in sources.get("github", {}).get("queries", [])
        if query.get("status") == "ok"
        and query.get("total") is not None
        and " " in (query.get("keyword") or "")
    ]
    if totals and primary:
        baseline = dict(totals).get(primary) or 0
        broader = [(keyword, total) for keyword, total in totals if keyword != primary]
        if broader:
            top_keyword, top_total = max(broader, key=lambda pair: pair[1])
            if top_total >= max(50, baseline * 3):
                warnings.append(
                    _t(
                        ko,
                        'Broader adjacent query "%s" matches %s repositories versus %s for "%s" - check that you are not entering the larger category by accident.'
                        % (top_keyword, _fmt_int(top_total), _fmt_int(baseline), primary),
                        '인접 검색어 "%s"이(가) %s개 저장소로 "%s"의 %s개보다 훨씬 많습니다. 더 큰 카테고리로 잘못 들어가는 것은 아닌지 확인하세요.'
                        % (top_keyword, _fmt_int(top_total), primary, _fmt_int(baseline)),
                    )
                )

    if facts.get("github_total") is not None and (facts.get("github_total") or 0) == 0:
        warnings.append(
            _t(
                ko,
                "Zero GitHub matches: consumer or non-technical ideas often have no public repository. Treat this as weak evidence, not proof of an empty market.",
                "GitHub 일치 0건: 소비자용·비기술 아이디어는 공개 저장소가 없는 경우가 많습니다. '빈 시장'의 증거가 아닙니다.",
            )
        )
    if is_korean(primary) and (facts.get("github_total") or 0) < 5 and facts.get("github_total") is not None:
        warnings.append(
            _t(
                ko,
                'GitHub barely indexes Korean text, so "%s" says little about open-source competition. Re-run with English --keywords for the GitHub view.' % primary,
                'GitHub은 한국어 텍스트를 거의 색인하지 않아 "%s"의 GitHub 수치로는 오픈소스 경쟁을 판단하기 어렵습니다. GitHub 관점은 영어 --keywords로 다시 실행해 보세요.' % primary,
            )
        )
    if dev_mode and facts.get("package_names"):
        taken = [
            entry["slug"]
            for entry in facts["package_names"]
            if entry.get("npm") == "taken" or entry.get("pypi") == "taken"
        ]
        if taken:
            warnings.append(
                _t(
                    ko,
                    "Package name already taken: %s" % ", ".join(taken),
                    "패키지 이름이 이미 사용 중입니다: %s" % ", ".join(taken),
                )
            )

    if len(candidates) == 1:
        warnings.append(
            _t(
                ko,
                "Only one query was run; a single keyword can miss the category your idea really lives in.",
                "검색어를 하나만 실행했습니다. 키워드 하나로는 아이디어가 속한 카테고리를 놓칠 수 있습니다.",
            )
        )
    return warnings


METHOD_LIMITS_EN = [
    "Only free, key-less public APIs are used: GitHub search, Hacker News (Algolia), the iTunes Search API, and the npm registry. Nothing is scraped.",
    "A 0 does not mean \"no market\". It means this index returned nothing for this query; physical products, services, and B2B workflows are often invisible here.",
    "resultCount and total_count are search-index numbers, not revenue, users, or market size. No free source in this run reports revenue, MAU, or pricing pages.",
    "Scores are a deterministic function of the counts shown in this report. Change --limit or --keywords and the numbers change; nothing is a prediction of success.",
    "A free app with in-app subscriptions shows price 0 in the iTunes API, so 'paid apps' detects upfront pricing only. When no returned app has a price above 0, monetization is reported as not measurable (null), its weight moves to the other reality signals, and the coverage figure next to each score table drops.",
    "Sources without a free public API (Product Hunt, BetaList, Disquiet, Flippa, Acquire.com, fello) are listed as manual checks and were NOT counted in the score.",
    "Each returned row gets a fit label (direct / adjacent / unrelated / unverified) from a fixed word-overlap rule, not from reading it. Unrelated rows stay in --json and in the tables but count toward no score; index totals (total_count, nbHits) cannot be filtered this way.",
]

METHOD_LIMITS_KO = [
    "무료·키 불필요 공개 API만 사용합니다: GitHub 검색, Hacker News(Algolia), iTunes Search API, npm 레지스트리. 스크래핑은 하지 않습니다.",
    "0은 '시장 없음'이 아니라 '이 색인에서 이 검색어로 아무것도 안 나옴'입니다. 실물 제품·서비스·B2B 워크플로는 여기에 잘 안 잡힙니다.",
    "resultCount·total_count는 검색 색인의 수치이며 매출·사용자 수·시장 규모가 아닙니다. 이번 실행에서 매출·MAU·가격 페이지를 알려주는 무료 출처는 없습니다.",
    "점수는 이 보고서에 표시된 수치로만 계산되는 결정론적 함수입니다. --limit·--keywords를 바꾸면 점수도 바뀌며, 성공 예측이 아닙니다.",
    "인앱 구독이 있는 무료 앱은 iTunes API에서 가격 0으로 나오므로 '유료 앱' 수는 선불 가격만 감지합니다. 가격이 0보다 큰 앱이 하나도 없으면 수익화는 '측정 불가(null)'로 두고, 그 가중치는 다른 실수요 신호로 옮기며, 점수표 옆 측정 가중치 비율이 내려갑니다.",
    "무료 공개 API가 없는 곳(Product Hunt, BetaList, Disquiet, Flippa, Acquire.com, fello)은 수동 확인 목록으로만 제공하며 점수에 넣지 않았습니다.",
    "반환된 각 행에는 고정된 단어 겹침 규칙으로 관련성(직접·인접·무관·미확인)을 붙입니다. 내용을 읽고 판단한 것이 아닙니다. 무관 행은 --json과 표에는 남지만 어떤 점수에도 들어가지 않으며, 색인 총계(total_count, nbHits)는 이 방식으로 거를 수 없습니다.",
]


def build_report(
    idea: str,
    keywords,
    lang: str = "en",
    timeout: float = DEFAULT_TIMEOUT,
    limit: int = DEFAULT_LIMIT,
    dev=None,
    github_token=None,
    progress=None,
    deadline=None,
    sleep=None,
):
    """Gather evidence and assemble the full report dictionary.

    progress: optional callable(str) told about each request as it finishes
    (the CLI sends it to stderr, so --json stdout stays clean).
    deadline: optional total seconds for the whole run; requests that would
    start after it are not sent and are marked "deadline", and the report is
    built from whatever answered.
    sleep: optional callable(seconds) for the one GitHub rate-limit wait
    (the MCP server passes one that a cancellation can interrupt).
    """
    candidates = [keyword for keyword in keywords if keyword]
    if not candidates:
        raise InputError("no searchable keyword could be derived from the input")

    started = time.monotonic()
    say = progress or (lambda message: None)
    not_sent = []

    def remaining():
        return None if deadline is None else deadline - (time.monotonic() - started)

    def call(source, func, keyword, *args):
        left = remaining()
        if left is not None and left <= 0:
            query = _query(source, keyword, "")
            query["status"] = "deadline"
            query["error"] = "not sent: --deadline of %gs reached" % deadline
            query["retrieved_at"] = _now_iso()
            not_sent.append("%s \"%s\"" % (SOURCE_LABELS.get(source, source), keyword))
            say('%s "%s": skipped (deadline reached)' % (SOURCE_LABELS.get(source, source), keyword))
            return query
        budget = timeout if left is None else max(1.0, min(timeout, left))
        result = _safe_call(func, keyword, budget, *args)
        label = SOURCE_LABELS.get(source, source)
        if isinstance(result, dict) and "status" in result:
            if result.get("status") == "ok":
                say('%s "%s": ok, %d rows (%.1fs)' % (label, keyword, len(result.get("items") or []), time.monotonic() - started))
            else:
                say('%s "%s": %s (%.1fs)' % (label, keyword, result.get("status"), time.monotonic() - started))
        else:
            say('%s "%s": checked (%.1fs)' % (label, keyword, time.monotonic() - started))
        return result

    github_token = github_token if github_token is not None else os.environ.get("GITHUB_TOKEN")
    gh_queries = []
    backed_off = False
    for kw in candidates:
        if any(query.get("status") == "rate_limited" for query in gh_queries):
            # Every further call would fail the same way and push the reset back.
            skipped = _query("github", kw, "")
            skipped["status"] = "rate_limited"
            skipped["error"] = "not sent: GitHub rate limit already hit earlier in this run"
            skipped["retrieved_at"] = _now_iso()
            gh_queries.append(skipped)
            continue
        result = call("github", github_query, kw, limit, github_token)
        wait = result.get("retry_wait")
        left = remaining()
        if (
            result.get("status") == "rate_limited"
            and not backed_off
            and wait is not None
            and wait <= GITHUB_MAX_BACKOFF
            and (left is None or left > wait + 2)
        ):
            # One wait for the reset the API announced, then one retry; never a loop.
            backed_off = True
            say("GitHub rate limited; waiting %ds for the reset, then retrying once" % int(math.ceil(wait)))
            (sleep or time.sleep)(wait + 1)
            result = call("github", github_query, kw, limit, github_token)
            result["after_backoff"] = True
        gh_queries.append(result)

    def pick_baseline():
        """First multi-word query that actually returned matches.

        Word order carries the noun phrase ("invoice OCR", not "small shops"),
        so the first phrase wins unless it has no matches at all. Korean phrases
        are not judged by GitHub, which barely indexes Korean text: they keep
        their extraction order. A broader adjacent query is surfaced as a
        warning instead of silently taking over.
        """
        phrases = [
            query for query in gh_queries if " " in (query.get("keyword") or "")
        ]
        with_data = [
            query
            for query in phrases
            if is_korean(query.get("keyword"))
            or (query.get("status") == "ok" and (query.get("total") or 0) > 0)
        ]
        if with_data:
            return with_data[0]["keyword"]
        if phrases:
            return phrases[0]["keyword"]
        return candidates[0]

    primary = pick_baseline()
    hn_queries = [call("hackernews", hn_query, kw) for kw in candidates]

    countries = ["us"] if lang == "en" else (["kr"] if lang == "ko" else ["us", "kr"])
    ios_queries = [
        call("appstore", itunes_query, primary, country, max(20, limit)) for country in countries
    ]

    # GitHub barely indexes Korean, so for Korean phrases the KR App Store carries the verdict.
    # Search it for the other Korean phrases too, to say when one of them names a far bigger category.
    ios_alternatives = []
    if lang in ("ko", "both") and is_korean(primary):
        for kw in candidates:
            left = remaining()
            # Korean is head-final: a phrase that sits before the baseline in the idea modifies it
            # ("동네 카페" in "동네 카페 재고 관리"), so it is a niche of the idea, not another name for it.
            modifier = _modifies(kw, primary, idea)
            if kw != primary and not modifier and is_korean(kw) and " " in kw and (left is None or left > timeout):
                ios_alternatives.append(call("appstore", itunes_query, kw, "kr", 20))

    annotate_relevance(gh_queries + hn_queries + ios_queries + ios_alternatives, idea or " ".join(candidates))

    if dev is None:
        dev_mode, dev_reason = detect_dev_mode(idea, candidates)
    else:
        dev_mode = bool(dev)
        dev_reason = "forced by --dev/--no-dev"

    npm_queries = []
    name_checks = []
    if dev_mode:
        npm_queries = [call("npm", npm_search, primary, limit)]
        for keyword in candidates[:2]:
            if (remaining() or 1) > 0:
                name_checks.append(call("package_names", name_availability, keyword))
            else:
                not_sent.append('Package names "%s"' % keyword)

    facts = build_facts(primary, gh_queries, hn_queries, ios_queries, npm_queries, name_checks)
    verdict = score_facts(facts)
    stronger = stronger_app_phrase(primary, ios_queries, ios_alternatives)
    if is_korean(primary) and verdict["confidence"] in ("high", "medium"):
        # Two of the three sources barely index Korean; the call rests on one storefront.
        cap = "low" if stronger else "medium"
        if verdict["confidence"] == "high" or cap == "low":
            verdict["confidence"] = cap
    verdict["summary"] = verdict_sentence(verdict["saturation_tier"], primary, verdict, lang)

    sources = {
        "github": {"endpoint": GITHUB_ENDPOINT, "status": _rollup(gh_queries), "queries": gh_queries},
        "hackernews": {"endpoint": HN_ENDPOINT, "status": _rollup(hn_queries), "queries": hn_queries},
        "appstore": {"endpoint": ITUNES_ENDPOINT, "status": _rollup(ios_queries), "queries": ios_queries,
                     "other_phrases": ios_alternatives},
        "npm": {"endpoint": NPM_SEARCH_ENDPOINT, "status": _rollup(npm_queries), "queries": npm_queries},
        "package_names": name_checks,
        "product_hunt": {
            "status": "unavailable",
            "reason": (
                "Product Hunt에는 무료·키 없는 검색 API가 없습니다(토큰 필요). 수동 링크와 자체 웹 검색으로 확인하고, 찾은 내용은 직접 확인한 것으로 표시하세요."
                if lang == "ko"
                else "Product Hunt has no free, key-less search API; a token is required. Use the manual link and your own web search, and mark what you find as manually verified."
            ),
        },
    }

    scope = judged_scope(idea, primary, candidates, gh_queries + hn_queries + ios_queries)
    warnings = _build_warnings(sources, facts, primary, candidates, dev_mode, lang, bool(github_token))
    if CACHE["hits"]:
        warnings.insert(
            0,
            _t(
                lang == "ko",
                "%d answer(s) came from the --cache-dir cache and can be up to %d minutes old." % (CACHE["hits"], CACHE["ttl"] // 60),
                "응답 %d건은 --cache-dir 캐시에서 왔으며 최대 %d분 전 자료일 수 있습니다." % (CACHE["hits"], CACHE["ttl"] // 60),
            ),
        )
    if not_sent:
        warnings.insert(
            0,
            _t(
                lang == "ko",
                "Partial result: the --deadline of %gs was reached before %d request(s) were sent (%s). Their weight was spread over the sources that answered."
                % (deadline, len(not_sent), ", ".join(not_sent)),
                "부분 결과: --deadline %g초가 지나 요청 %d건을 보내지 않았습니다(%s). 그 가중치는 응답한 출처로 나눠 계산했습니다."
                % (deadline, len(not_sent), ", ".join(not_sent)),
            ),
        )
    failed_alternatives = [query for query in ios_alternatives if query.get("status") != "ok"]
    if failed_alternatives:
        warnings.insert(
            0,
            _t(
                lang == "ko",
                "The comparison App Store search for %s failed (%s), so whether another phrase names a bigger category was not fully checked."
                % (", ".join('"%s"' % q.get("keyword") for q in failed_alternatives), ", ".join(sorted({str(q.get("status")) for q in failed_alternatives}))),
                "비교용 App Store 검색 %s이(가) 실패해(%s) 다른 말이 더 큰 카테고리를 가리키는지 끝까지 확인하지 못했습니다."
                % (", ".join("「%s」" % q.get("keyword") for q in failed_alternatives), ", ".join(sorted({str(q.get("status")) for q in failed_alternatives}))),
            ),
        )
    if stronger:  # inserted last so it leads the notes
        keyword, best, base = stronger
        warnings.insert(
            0,
            _t(
                lang == "ko",
                '"%s" finds far stronger App Store evidence than the baseline "%s": its most-rated related app has %s ratings versus %s. '
                "If that phrase names the category better, re-run with it first in --keywords. Confidence is capped at low."
                % (keyword, primary, _fmt_int(best), _fmt_int(base)),
                "「%s」 검색이 기준 키워드 「%s」보다 App Store 근거가 훨씬 강합니다(관련 앱 최다 평가 %s건 대 %s건). "
                "그 말이 카테고리 이름에 더 가깝다면 --keywords 맨 앞에 두고 다시 돌리세요. 신뢰도는 낮음으로 제한했습니다."
                % (keyword, primary, _fmt_int(best), _fmt_int(base)),
            ),
        )
    verdict["sources_ok"] = list(facts.get("_ok_sources") or [])
    verdict["sources_failed"] = [
        name
        for name, block in sources.items()
        if isinstance(block, dict) and block.get("queries") and _rollup(block["queries"]) != "ok"
    ]

    report = {
        "tool": "idea-reality-check",
        "version": __version__,
        "generated_at": _now_iso(),
        "input": {
            "idea": idea,
            "lang": lang,
            "keywords": candidates,
            "dev_mode": dev_mode,
            "dev_reason": dev_reason,
            "timeout": timeout,
            "limit": limit,
            "deadline": deadline,
            "elapsed_seconds": round(time.monotonic() - started, 1),
            "cache_hits": CACHE["hits"],
            "partial": bool(not_sent),
        },
        "baseline": {
            "keyword": primary,
            "rule": "first multi-word query that returned GitHub matches (Korean phrases: first in extraction order)",
        },
        "scope": scope,
        "verdict": verdict,
        "components": verdict["components"],
        "facts": {key: value for key, value in facts.items() if not key.startswith("_")},
        "sources": sources,
        "manual_checks": manual_checks(primary, lang),
        "warnings": warnings,
        "limits": METHOD_LIMITS_KO if lang == "ko" else METHOD_LIMITS_EN,
    }
    return report


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

TIER_LABELS_KO = {
    "BLUE OCEAN": "블루오션",
    "FILLING UP": "경쟁 시작",
    "CROWDED": "경쟁 치열",
    "RED OCEAN": "레드오션",
    "UNKNOWN": "판정 불가",
}

DUP_LABELS_KO = {"low": "낮음", "medium": "중간", "high": "높음", "unverified": "미검증"}
CONF_LABELS_KO = {"high": "높음", "medium": "보통", "low": "낮음", "none": "없음"}

STRINGS = {
    "en": {
        "title": "Idea Reality Check",
        "verdict": "Verdict",
        "reality": "reality signal",
        "saturation": "saturation",
        "duplicate": "duplicate likelihood",
        "confidence": "confidence",
        "baseline": "Baseline query",
        "query_count": "%d queries",
        "generated": "generated",
        "sec1": "1. Verdict & saturation signal",
        "sec2": "2. Existing competitors & OSS alternatives",
        "sec3": "3. M&A / monetization reality",
        "sec4": "4. Pivot / wedge angles",
        "sec5": "5. Cheapest 48-hour validation experiment",
        "method": "Method & limits",
        "signal": "Signal",
        "value": "Value",
        "weight": "Weight",
        "basis": "Basis",
        "score": "Score",
        "repos": " repositories matching",
        "stories": " stories matching",
        "apps": " apps for",
        "npm_packages": " npm packages matching",
        "units": {
            "repos": "{n} repos",
            "stars": "{n} stars (top repo)",
            "stories": "{n} stories",
            "apps": "{n} apps returned",
            "ratings": "{n} ratings (top app)",
            "ratio": "{p}% of top repos pushed in the last 365 days",
            "points": "{n} points+comments (top story)",
            "paid": "{n} paid apps found",
            "repos_est": "{n} repos with 100+ stars",
            "apps_rel": "{n} related apps",
            "apps_est": "{n} apps with 1,000+ ratings",
        },
        "comp_names": {
            "GitHub breadth": "GitHub breadth",
            "GitHub established repos": "GitHub established repos",
            "Hacker News volume": "Hacker News volume",
            "App Store presence": "App Store presence",
            "App Store established apps": "App Store established apps",
            "App Store traction": "App Store traction",
            "GitHub traction": "GitHub traction",
            "GitHub momentum": "GitHub momentum",
            "Hacker News engagement": "Hacker News engagement",
            "Monetization evidence": "Monetization evidence",
        },
        "basis_text": {
            "gh_total": "GitHub total_count for the quoted baseline phrase",
            "gh_stars": "stargazers_count of the most-starred match",
            "hn_total": "Algolia nbHits for the quoted baseline phrase",
            "ios_count": "iTunes resultCount (capped by --limit)",
            "ios_ratings": "userRatingCount of the most-rated match",
            "gh_pushed": "pushed_at of the returned repositories",
            "hn_engagement": "points + num_comments of the most-engaged story",
            "ios_paid": "iTunes price > 0 among returned apps",
            "gh_established": "returned repos (not unrelated, not archived) with 100+ stars; 3 = full",
            "ios_relevant": "returned apps not judged unrelated; 10 = full",
            "ios_established": "related apps with 1,000+ userRatingCount; 5 = full",
        },
        "repo": "Repository",
        "stars": "Stars",
        "pushed": "Last push",
        "what": "What it does",
        "story": "Story",
        "points": "Points",
        "comments": "Comments",
        "date": "Date",
        "app": "App",
        "rating": "Rating",
        "ratings": "Ratings",
        "price": "Price",
        "link": "Link",
        "manual": "Not covered by a free API - check by hand",
        "where": "Where",
        "look": "What to look for",
        "verified": "Verified in this run",
        "ma_ios": "App Store: {count} apps returned, {paid} paid (price > 0), most-rated has {ratings} ratings",
        "ma_ios_none": "App Store prices: {status}",
        "ma_github": "GitHub: {repos} repos, top repo {stars} stars (GitHub exposes no pricing data)",
        "not_verified": "Not verified here (no free API) - do not assume it is empty",
        "no_results": "No matching records were returned.",
        "direct_matches": "Direct name matches among the returned results",
        "notes": "Notes",
        "direct_gap": "Direct name matches:",
        "pivot_note": "The CLI does not invent strategy. Derive 3 wedges from the evidence above - each one must name the competitor it escapes and the user segment it wins.",
        "experiment_note": "Design one experiment that can run in 48 hours for under $100, using the words and channels above; state the pass/fail threshold before starting.",
        "agent_handoff": "This section is intentionally left to the agent: fill it from sections 1-3, never from imagination.",
        "unavailable": "unavailable",
        "fail_reason": "reason",
        "rate_limited": "rate limited",
        "paid": "paid",
        "free": "free",
        "package_names": "Package name check (npm / PyPI)",
        "taken": "taken",
        "name_free": "free",
        "unknown": "unknown",
        "storefront": "store",
        "other_queries": "Other queries tried (not used for scoring; shown for transparency)",
        "keyword": "Query",
        "github": "GitHub repos",
        "hackernews": "HN stories",
        "sources_line": "Sources answered: {ok} · failed: {failed}",
        "none": "none",
        "key_evidence": "Key evidence",
        "top_repo": "Most-starred repo",
        "top_app": "Most-rated app",
        "top_story": "Most-engaged HN story",
        "sat_table": "Saturation {score} - how crowded the space is",
        "reality_table": "Reality signal {score} - how much demand is proven",
        "web_search": "Web search (paste into your search tool)",
        "unmeasurable": "{value} - not measurable (free + subscription apps also show price 0); weight moved to the other signals",
        "coverage": "measured weight {p}%",
        "ma_paid_note": "Price 0 does not mean nobody pays: in-app subscriptions are invisible to this API, so 0 paid apps is reported as not measurable, not as no monetization.",
        "scope": 'Judged scope: "{judged}". Words of the idea not in the scored search: {words}.',
        "scope_hold": "No retrieved row mentions {words}, so this verdict covers \"{judged}\" in general; the niche call is on hold until you search for it (e.g. --keywords).",
        "scope_rows": "{n} retrieved row(s) mention {words} (see the Fit column).",
        "n_ratings": "{n} ratings",
        "n_points": "{n} points",
        "n_comments": "{n} comments",
        "open_search": "open this search",
        "next_step": "Next step",
        "next": {
            "BLUE OCEAN": "Before building anything, find five people with this problem and ask how they handle it today. No competitors is not yet proof of demand.",
            "FILLING UP": "Open the top three rows above, write down what each one misses, and pick one gap to test.",
            "CROWDED": "Pick the one segment the leaders above serve worst and test only that wedge.",
            "RED OCEAN": "Do not build the general version. Name the niche, price, or workflow the leaders ignore and re-run with that phrase in --keywords.",
            "UNKNOWN": "Nothing here is a verdict yet: re-run in a minute, with GITHUB_TOKEN or --cache-dir.",
        },
        "agent_hint": "Give this report to an agent that has SKILL.md installed (Claude Code, Codex, Cursor) and it fills sections 4 and 5 from this evidence.",
        "fit": "Fit",
        "fit_labels": {"direct": "direct", "adjacent": "adjacent", "unrelated": "unrelated", "unverified": "unverified"},
        "fit_note": "Fit is a word-overlap rule against the idea: direct = names every word of the query, adjacent = shares another word of the idea, unverified = description in a script the rules cannot read (still scored), unrelated = listed here but left out of every score and of Key evidence.",
        "excluded": "{n} of {total} returned rows judged unrelated and left out of the score",
    },
    "ko": {
        "title": "아이디어 실현성 점검",
        "verdict": "판정",
        "reality": "실수요 신호",
        "saturation": "포화도",
        "duplicate": "중복 가능성",
        "confidence": "신뢰도",
        "baseline": "기준 검색어",
        "query_count": "검색어 %d개",
        "generated": "생성",
        "sec1": "1. 판정과 포화 신호",
        "sec2": "2. 기존 경쟁 제품과 오픈소스 대안",
        "sec3": "3. M&A·수익화 현실",
        "sec4": "4. 피벗·차별화 각도",
        "sec5": "5. 48시간 최저비용 검증 실험",
        "method": "방법과 한계",
        "signal": "신호",
        "value": "값",
        "weight": "가중치",
        "basis": "근거",
        "score": "점수",
        "repos": "개 저장소 일치",
        "stories": "건의 스토리 일치",
        "apps": "개 앱",
        "npm_packages": "개 npm 패키지 일치",
        "units": {
            "repos": "{n}개 저장소",
            "stars": "{n} 스타 (최고 저장소)",
            "stories": "{n}건 스토리",
            "apps": "{n}개 앱",
            "ratings": "{n}건 평가 (최고 앱)",
            "ratio": "최근 365일 내 푸시 {p}%",
            "points": "{n} 포인트+댓글 (최고 스토리)",
            "paid": "유료 앱 {n}개",
            "repos_est": "스타 100+ 저장소 {n}개",
            "apps_rel": "관련 앱 {n}개",
            "apps_est": "평가 1,000+ 앱 {n}개",
        },
        "comp_names": {
            "GitHub breadth": "GitHub 폭",
            "GitHub established repos": "GitHub 자리 잡은 저장소",
            "Hacker News volume": "Hacker News 언급량",
            "App Store presence": "App Store 존재",
            "App Store established apps": "App Store 자리 잡은 앱",
            "App Store traction": "App Store 견인력",
            "GitHub traction": "GitHub 견인력",
            "GitHub momentum": "GitHub 최근 활동",
            "Hacker News engagement": "Hacker News 관여도",
            "Monetization evidence": "수익화 근거",
        },
        "basis_text": {
            "gh_total": "기준 검색구의 GitHub total_count",
            "gh_stars": "최다 스타 저장소의 stargazers_count",
            "hn_total": "기준 검색구(따옴표)의 Algolia nbHits",
            "ios_count": "iTunes resultCount (--limit에서 잘림)",
            "ios_ratings": "최다 평가 앱의 userRatingCount",
            "gh_pushed": "반환된 저장소들의 pushed_at",
            "hn_engagement": "최고 관여 스토리의 points + num_comments",
            "ios_paid": "반환된 앱 중 iTunes price > 0",
            "gh_established": "반환 저장소 중 무관·보관 제외, 스타 100개 이상 (3개 = 만점)",
            "ios_relevant": "반환된 앱 중 무관이 아닌 앱 (10개 = 만점)",
            "ios_established": "관련 앱 중 userRatingCount 1,000건 이상 (5개 = 만점)",
        },
        "repo": "저장소",
        "stars": "스타",
        "pushed": "최근 푸시",
        "what": "무엇을 하는가",
        "story": "스토리",
        "points": "포인트",
        "comments": "댓글",
        "date": "날짜",
        "app": "앱",
        "rating": "평점",
        "ratings": "평가 수",
        "price": "가격",
        "link": "링크",
        "manual": "무료 API로 볼 수 없는 곳 - 직접 확인",
        "where": "어디서",
        "look": "무엇을 볼까",
        "verified": "이번 실행에서 확인된 근거",
        "ma_ios": "App Store: 앱 {count}개, 유료 {paid}개(가격 > 0), 최다 평가 {ratings}건",
        "ma_ios_none": "App Store 가격: {status}",
        "ma_github": "GitHub: 저장소 {repos}개, 최고 저장소 스타 {stars}개 (GitHub에는 가격 데이터가 없음)",
        "not_verified": "이번 실행에서 확인 안 됨(무료 API 없음) - 비어 있다고 단정하지 말 것",
        "no_results": "일치하는 기록이 없습니다.",
        "direct_matches": "반환된 결과 중 이름이 직접 겹치는 항목",
        "notes": "참고",
        "direct_gap": "직접 이름 일치:",
        "pivot_note": "전략은 CLI가 만들지 않습니다. 위 근거에서 차별화 각도 3개를 도출하세요. 각 각도는 '어떤 경쟁자를 피하는지'와 '어떤 사용자층을 얻는지'를 반드시 명시해야 합니다.",
        "experiment_note": "위 단어와 채널을 그대로 써서 48시간·10만원 이내로 실행할 실험 하나를 설계하고, 시작 전에 성공/실패 기준을 숫자로 적으세요.",
        "agent_handoff": "이 절은 의도적으로 에이전트 몫으로 남겨 둡니다. 1~3절의 근거로만 채우고 상상으로 채우지 마세요.",
        "unavailable": "사용 불가",
        "fail_reason": "사유",
        "rate_limited": "호출 한도 초과",
        "paid": "유료",
        "free": "무료",
        "package_names": "패키지 이름 확인(npm / PyPI)",
        "taken": "사용 중",
        "name_free": "비어 있음",
        "unknown": "미확인",
        "storefront": "스토어",
        "other_queries": "함께 시도한 검색어(점수에는 쓰지 않음 · 참고용)",
        "keyword": "검색어",
        "github": "GitHub 저장소",
        "hackernews": "HN 스토리",
        "sources_line": "응답한 출처: {ok} · 실패: {failed}",
        "none": "없음",
        "key_evidence": "핵심 근거",
        "top_repo": "스타 최다 저장소",
        "top_app": "평가 최다 앱",
        "top_story": "관여 최다 HN 스토리",
        "sat_table": "포화도 {score} - 공간이 얼마나 붐비는가",
        "reality_table": "실수요 신호 {score} - 수요가 얼마나 증명됐는가",
        "web_search": "웹 검색어(검색 도구에 그대로 붙여 넣기)",
        "unmeasurable": "{value} - 측정 불가(무료+구독 앱도 가격 0으로 표시) · 가중치는 다른 신호로 재분배",
        "coverage": "측정된 가중치 {p}%",
        "ma_paid_note": "가격 0이 '아무도 돈을 안 낸다'는 뜻은 아닙니다. 인앱 구독은 이 API에 보이지 않으므로 유료 앱 0개는 '수익화 없음'이 아니라 '측정 불가'로 표시합니다.",
        "scope": '실제로 판정한 범위: "{judged}". 점수에 쓴 검색에 들어가지 않은 아이디어의 단어: {words}.',
        "scope_hold": "가져온 결과 중 {words}을(를) 언급한 행이 없습니다. 이 판정은 \"{judged}\" 전반에 대한 것이며, 니치 판정은 그 단어로 따로 검색하기 전까지 보류합니다(예: --keywords).",
        "scope_rows": "가져온 결과 중 {n}건이 {words}을(를) 언급합니다(관련성 열 참고).",
        "n_ratings": "평가 {n}건",
        "n_points": "{n}포인트",
        "n_comments": "댓글 {n}개",
        "open_search": "이 검색 열기",
        "next_step": "다음 한 걸음",
        "next": {
            "BLUE OCEAN": "만들기 전에 이 문제를 겪는 사람 다섯 명을 찾아 지금 어떻게 해결하는지 물어보세요. 경쟁자가 없다는 것만으로는 수요가 증명되지 않습니다.",
            "FILLING UP": "위 상위 세 행을 열어 각자 놓친 점을 적고, 그중 빈틈 하나를 골라 시험하세요.",
            "CROWDED": "위 선두 제품들이 가장 못 챙기는 사용자층 하나를 골라 그 쐐기만 시험하세요.",
            "RED OCEAN": "범용 버전은 만들지 마세요. 선두가 외면한 니치·가격·워크플로를 한 구절로 정하고 그 구절을 --keywords에 넣어 다시 돌리세요.",
            "UNKNOWN": "아직 판정이 아닙니다. 1분 뒤 GITHUB_TOKEN이나 --cache-dir를 붙여 다시 실행하세요.",
        },
        "agent_hint": "SKILL.md를 설치한 에이전트(Claude Code·Codex·Cursor)에 이 보고서를 붙이면 이 근거로 4·5절을 채웁니다.",
        "fit": "관련성",
        "fit_labels": {"direct": "직접", "adjacent": "인접", "unrelated": "무관", "unverified": "미확인"},
        "fit_note": "관련성은 아이디어와의 단어 겹침 규칙입니다. 직접 = 검색어의 모든 단어를 담음, 인접 = 아이디어의 다른 단어를 공유, 미확인 = 규칙이 읽을 수 없는 문자로 된 설명(점수에는 포함), 무관 = 목록에는 보이지만 모든 점수와 핵심 근거에서 제외.",
        "excluded": "반환된 {total}건 중 {n}건은 무관으로 판정해 점수에서 뺐습니다",
    },
}


def _md(text) -> str:
    return " ".join(str(text if text is not None else "").split()).replace("|", "\\|")


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(_md(cell) for cell in row) + " |")
    return lines


def _format_component(component, labels):
    unit = component.get("unit")
    raw = component.get("raw")
    template = labels["units"].get(unit)
    if raw is None:
        return "n/a"
    if template is None:
        return _fmt_int(raw)
    if unit == "ratio":
        return template.replace("{p}", str(int(round(float(raw or 0) * 100))))
    return template.replace("{n}", _fmt_int(raw))


def _render_component_table(components, labels):
    rows = []
    for component in components:
        name = labels["comp_names"].get(component["name"], component["name"])
        basis = labels["basis_text"].get(component["basis_key"], component["basis_key"])
        value = component["value"]
        shown = _format_component(component, labels)
        if component.get("status") == "unmeasurable":
            shown = labels["unmeasurable"].format(value=shown)
        rows.append(
            [
                name,
                shown,
                "{:.2f}".format(value) if value is not None else "n/a",
                "{:.2f}".format(component["weight"]),
                basis,
            ]
        )
    return _table(
        [labels["signal"], labels["value"], labels["score"], labels["weight"], labels["basis"]], rows
    )


def _fit(item, labels):
    label = item.get("relevance")
    return labels["fit_labels"].get(label, label) if label else "-"


def _source_line(query, labels):
    line = "_source: `%s`" % query.get("endpoint")
    if query.get("search_url"):
        line += " · [%s](%s)" % (labels["open_search"], query["search_url"])
    return line + "_"


def _render_github(block, labels, primary=None):
    lines = []
    for query in block["queries"]:
        if primary and query.get("keyword") != primary:
            continue
        lines.append(
            "### GitHub - %s%s \"%s\""
            % (_fmt_int(query.get("total")), labels["repos"], query.get("keyword"))
        )
        if query.get("status") != "ok":
            lines.append("_%s: %s (%s)_" % (labels["unavailable"], query.get("error"), query.get("status")))
            lines.append("")
            continue
        items = query.get("items") or []
        if not items:
            lines.append("_%s_" % labels["no_results"])
        else:
            rows = []
            for item in items:
                rows.append(
                    [
                        "[%s](%s)" % (item["name"], item["url"]),
                        _fmt_int(item["stars"]),
                        (item.get("pushed_at") or "")[:10],
                        _fit(item, labels),
                        item.get("description") or "",
                    ]
                )
            lines.extend(
                _table([labels["repo"], labels["stars"], labels["pushed"], labels["fit"], labels["what"]], rows)
            )
        lines.append("")
        lines.append(_source_line(query, labels))
        lines.append("")
    return lines


def _render_hn(block, labels, primary=None):
    lines = []
    for query in block["queries"]:
        if primary and query.get("keyword") != primary:
            continue
        lines.append(
            "### Hacker News - %s%s \"%s\"" % (_fmt_int(query.get("total")), labels["stories"], query.get("keyword"))
        )
        if query.get("status") != "ok":
            lines.append("_%s: %s (%s)_" % (labels["unavailable"], query.get("error"), query.get("status")))
            lines.append("")
            continue
        items = query.get("items") or []
        if not items:
            lines.append("_%s_" % labels["no_results"])
        else:
            rows = []
            for item in items[:5]:
                rows.append(
                    [
                        "[%s](%s)" % (clip(item["title"], 90), item["hn_url"]),
                        _fmt_int(item["points"]),
                        _fmt_int(item["comments"]),
                        (item.get("created_at") or "")[:10],
                        _fit(item, labels),
                    ]
                )
            lines.extend(
                _table([labels["story"], labels["points"], labels["comments"], labels["date"], labels["fit"]], rows)
            )
        lines.append("")
        lines.append(_source_line(query, labels))
        lines.append("")
    return lines


def _render_itunes(block, labels):
    lines = []
    for query in block["queries"]:
        country = (query.get("country") or "").upper()
        lines.append(
            "### App Store (%s) - %s%s \"%s\""
            % (country, _fmt_int(query.get("total")), labels["apps"], query.get("keyword"))
        )
        if query.get("status") != "ok":
            lines.append("_%s: %s (%s)_" % (labels["unavailable"], query.get("error"), query.get("status")))
            lines.append("")
            continue
        items = (query.get("items") or [])[:8]
        if not items:
            lines.append("_%s_" % labels["no_results"])
        else:
            rows = []
            for item in items:
                price = item.get("price_text") or ("n/a" if item.get("price") is None else "%s" % item.get("price"))
                rating = "%.2f" % item["rating"] if item.get("rating") is not None else "n/a"
                rows.append(
                    [
                        "[%s](%s)" % (clip(item["name"], 60), item["url"]),
                        rating,
                        _fmt_int(item.get("ratings")),
                        price,
                        _fit(item, labels),
                    ]
                )
            lines.extend(
                _table([labels["app"], labels["rating"], labels["ratings"], labels["price"], labels["fit"]], rows)
            )
        lines.append("")
        lines.append(_source_line(query, labels))
        lines.append("")
    return lines


def _render_npm(block, name_checks, labels):
    lines = []
    for query in block.get("queries") or []:
        lines.append(
            "### npm - %s%s \"%s\""
            % (_fmt_int(query.get("total")), labels["npm_packages"], query.get("keyword"))
        )
        if query.get("status") != "ok":
            lines.append("_%s: %s (%s)_" % (labels["unavailable"], query.get("error"), query.get("status")))
            lines.append("")
            continue
        items = query.get("items") or []
        if items:
            rows = [
                ["[%s](%s)" % (item["name"], item["url"]), item.get("version") or "", item.get("description") or ""]
                for item in items
            ]
            lines.extend(_table(["Package", "Version", labels["what"]], rows))
        else:
            lines.append("_%s_" % labels["no_results"])
        lines.append("")

    if name_checks:
        status_labels = {"taken": "taken", "free": "name_free", "unknown": "unknown"}
        rows = []
        for check in name_checks:
            npm_status = (check.get("npm") or {}).get("status")
            pypi_status = (check.get("pypi") or {}).get("status")
            rows.append(
                [
                    "`%s`" % check.get("slug"),
                    labels[status_labels.get(npm_status, "unknown")],
                    labels[status_labels.get(pypi_status, "unknown")],
                ]
            )
        lines.append("**" + labels["package_names"] + "**")
        lines.append("")
        lines.extend(_table(["Package name", "npm", "PyPI"], rows))
        lines.append("")
    return lines


def _render_other_queries(report, labels):
    """Single-word queries are too broad to score, but keep them visible."""
    primary = report["baseline"]["keyword"]
    others = [keyword for keyword in report["input"]["keywords"] if keyword != primary]
    if not others:
        return []
    github = report["sources"]["github"]["queries"]
    hackernews = report["sources"]["hackernews"]["queries"]
    rows = []
    for keyword in others:
        gh = _find_query(github, keyword) or {}
        hn = _find_query(hackernews, keyword) or {}
        rows.append(
            [
                keyword,
                _fmt_int(gh.get("total")) if gh.get("status") == "ok" else gh.get("status") or "n/a",
                _fmt_int(hn.get("total")) if hn.get("status") == "ok" else hn.get("status") or "n/a",
            ]
        )
    return [
        "### " + labels["other_queries"],
        "",
    ] + _table([labels["keyword"], labels["github"], labels["hackernews"]], rows) + [""]


def _key_evidence(report, labels):
    """Up to three bullets: the single strongest retrieved row per source."""
    primary = report["baseline"]["keyword"]
    sources = report["sources"]
    bullets = []
    github = _find_query(sources["github"]["queries"], primary) or {}
    repos = (github.get("items") or []) if github.get("status") == "ok" else []
    top = _best(repos, lambda item: item["stars"])
    if top:
        bullets.append(
            "- %s: [%s](%s) - ★ %s, %s %s, %s %s%s"
            % (labels["top_repo"], top["name"], top["url"], _fmt_int(top["stars"]), labels["pushed"].lower(), (top.get("pushed_at") or "n/a")[:10], labels["fit"].lower(), _fit(top, labels), _gist(top.get("description")))
        )
    apps = []
    for query in sources["appstore"]["queries"]:
        if query.get("status") == "ok":
            for item in query.get("items") or []:
                item = dict(item)
                item["_country"] = query.get("country")
                apps.append(item)
    top = _best(apps, lambda item: item.get("ratings") or -1)
    if top:
        rating = "%.2f" % top["rating"] if top.get("rating") is not None else "n/a"
        bullets.append(
            "- %s (%s): [%s](%s) - %s, %s %s, %s, %s %s%s"
            % (labels["top_app"], (top.get("_country") or "").upper(), _md(top["name"]), top["url"], labels["n_ratings"].format(n=_fmt_int(top["ratings"])), labels["rating"].lower(), rating, top.get("price_text") or top.get("price"), labels["fit"].lower(), _fit(top, labels), _gist(top.get("description")))
        )
    hn = _find_query(sources["hackernews"]["queries"], primary) or {}
    stories = (hn.get("items") or []) if hn.get("status") == "ok" else []
    top = _best(stories, lambda item: item["points"] + item["comments"])
    if top:
        bullets.append(
            "- %s: [%s](%s) - %s, %s, %s, %s %s"
            % (labels["top_story"], _md(clip(top["title"], 80)), top["hn_url"], labels["n_points"].format(n=_fmt_int(top["points"])), labels["n_comments"].format(n=_fmt_int(top["comments"])), (top.get("created_at") or "")[:10], labels["fit"].lower(), _fit(top, labels))
        )
    return bullets


def _scope_lines(report, labels):
    scope = report.get("scope") or {}
    if not scope.get("left_out"):
        return []
    words = ", ".join('"%s"' % word for word in scope["left_out"])
    line = labels["scope"].format(judged=scope["judged"], words=words)
    if scope.get("niche_on_hold"):
        line += " " + labels["scope_hold"].format(judged=scope["judged"], words=words)
    else:
        line += " " + labels["scope_rows"].format(n=scope.get("niche_rows") or 0, words=words)
    return ["> " + line, ""]


def _gist(description):
    """First 80 characters of a description, so a reader can judge the row at a glance."""
    text = clip(description or "", 80)
    return ' - "%s"' % _md(text) if text else ""


def render_markdown(report):
    lang = report["input"]["lang"]
    report_lang = "ko" if lang == "ko" else "en"
    labels = STRINGS[report_lang]
    verdict = report["verdict"]
    facts = report["facts"]

    tier = verdict["saturation_tier"]
    tier_display = TIER_LABELS_KO.get(tier, tier) + " (%s)" % tier if report_lang == "ko" else tier
    dup = verdict["duplicate_likelihood"]
    dup_display = DUP_LABELS_KO.get(dup, dup) if report_lang == "ko" else dup
    conf = verdict["confidence"]
    conf_display = CONF_LABELS_KO.get(conf, conf) if report_lang == "ko" else conf

    reality = verdict["reality_signal"]
    saturation = verdict["saturation_score"]
    reality_text = "n/a" if reality is None else "%d/100" % reality
    saturation_text = "n/a" if saturation is None else "%.1f/100" % saturation

    lines = []
    lines.append("# %s: %s" % (labels["title"], report["input"]["idea"]))
    lines.append("")
    lines.append(
        "**%s - %s**  (%s %s · %s %s · %s: %s · %s: %s)"
        % (
            labels["verdict"],
            tier_display,
            labels["reality"],
            reality_text,
            labels["saturation"],
            saturation_text,
            labels["duplicate"],
            dup_display,
            labels["confidence"],
            conf_display,
        )
    )
    lines.append("")
    lines.append(
        "_%s: \"%s\" · %s · %s %s_"
        % (
            labels["baseline"],
            report["baseline"]["keyword"],
            labels["query_count"] % len(report["input"]["keywords"]),
            labels["generated"],
            report["generated_at"],
        )
    )
    lines.append("")
    lines.extend(_scope_lines(report, labels))
    failed = [SOURCE_LABELS.get(name, name) for name in verdict.get("sources_failed") or []]
    answered = [SOURCE_LABELS.get(name, name) for name in verdict.get("sources_ok") or []]
    lines.append(
        "_"
        + labels["sources_line"].format(
            ok=", ".join(answered) or labels["none"], failed=", ".join(failed) or labels["none"]
        )
        + "_"
    )
    lines.append("")

    # 1 -------------------------------------------------------------------
    lines.append("## " + labels["sec1"])
    lines.append("")
    lines.append(verdict["summary"])
    lines.append("")
    key_lines = _key_evidence(report, labels)
    if key_lines:
        lines.append("**%s**" % labels["key_evidence"])
        lines.append("")
        lines.extend(key_lines)
        lines.append("")
    coverage = verdict.get("coverage") or {}
    lines.append(
        "**%s** (%s)"
        % (labels["sat_table"].format(score=saturation_text), labels["coverage"].format(p=int(round(100 * coverage.get("saturation", 0)))))
    )
    lines.append("")
    lines.extend(_render_component_table(report["components"]["saturation"], labels))
    lines.append("")
    lines.append(
        "**%s** (%s)"
        % (labels["reality_table"].format(score=reality_text), labels["coverage"].format(p=int(round(100 * coverage.get("reality", 0)))))
    )
    lines.append("")
    lines.extend(_render_component_table(report["components"]["reality"], labels))
    lines.append("")
    direct = facts.get("github_direct_matches")
    if direct is not None:
        lines.append(
            "%s %d (GitHub, %s)"
            % (labels["direct_gap"], direct, report["baseline"]["keyword"])
        )
        lines.append("")

    # 2 -------------------------------------------------------------------
    lines.append("## " + labels["sec2"])
    lines.append("")
    sources = report["sources"]
    lines.append("_" + labels["fit_note"] + "_")
    lines.append("")
    for key, name in (("github", "GitHub"), ("hn", "Hacker News"), ("ios", "App Store")):
        excluded = facts.get("%s_excluded_unrelated" % key)
        if excluded:
            total = facts.get("%s_returned" % key)
            lines.append("- %s: %s" % (name, labels["excluded"].format(n=excluded, total=_fmt_int(total))))
    if any(facts.get("%s_excluded_unrelated" % key) for key in ("github", "hn", "ios")):
        lines.append("")
    lines.extend(_render_github(sources["github"], labels, report["baseline"]["keyword"]))
    lines.extend(_render_hn(sources["hackernews"], labels, report["baseline"]["keyword"]))
    lines.extend(_render_itunes(sources["appstore"], labels))
    other = _render_other_queries(report, labels)
    if other:
        lines.extend(other)
    if sources.get("npm", {}).get("queries"):
        lines.extend(_render_npm(sources["npm"], sources.get("package_names"), labels))

    manual_competitors = [item for item in report["manual_checks"] if item["group"] == "competitors"]
    if manual_competitors:
        lines.append("### " + labels["manual"])
        lines.append("")
        rows = [
            ["[%s](%s)" % (item["site"], item["url"]), item["what"], "`%s`" % item["web_search"]]
            for item in manual_competitors
        ]
        lines.extend(_table([labels["where"], labels["look"], labels["web_search"]], rows))
        lines.append("")

    # 3 -------------------------------------------------------------------
    lines.append("## " + labels["sec3"])
    lines.append("")
    lines.append("**" + labels["verified"] + "**")
    lines.append("")
    paid = facts.get("ios_paid_apps")
    if paid is None:
        lines.append("- " + labels["ma_ios_none"].format(status=labels["unavailable"]))
    else:
        lines.append(
            "- "
            + labels["ma_ios"].format(
                count=_fmt_int(facts.get("ios_app_count")),
                paid=_fmt_int(paid),
                ratings=_fmt_int(facts.get("ios_max_ratings")),
            )
        )
        if paid == 0:
            lines.append("  " + labels["ma_paid_note"])
    lines.append(
        "- "
        + labels["ma_github"].format(
            repos=_fmt_int(facts.get("github_total")),
            stars=_fmt_int(facts.get("github_top_stars")),
        )
    )
    lines.append("")
    lines.append("**" + labels["not_verified"] + "**")
    lines.append("")
    if sources.get("product_hunt", {}).get("status") == "unavailable":
        lines.append("- Product Hunt: %s - %s" % (labels["unavailable"], sources["product_hunt"]["reason"]))
    manual_ma = [item for item in report["manual_checks"] if item["group"] == "ma"]
    if manual_ma:
        rows = [
            ["[%s](%s)" % (item["site"], item["url"]), item["what"], "`%s`" % item["web_search"]]
            for item in manual_ma
        ]
        lines.append("")
        lines.extend(_table([labels["where"], labels["look"], labels["web_search"]], rows))
    lines.append("")

    # 4 -------------------------------------------------------------------
    lines.append("## " + labels["sec4"])
    lines.append("")
    lines.append("> " + labels["agent_handoff"])
    lines.append("")
    lines.append("1. ")
    lines.append("2. ")
    lines.append("3. ")
    lines.append("")
    lines.append("_" + labels["pivot_note"] + "_")
    lines.append("")

    # 5 -------------------------------------------------------------------
    lines.append("## " + labels["sec5"])
    lines.append("")
    lines.append("> " + labels["agent_handoff"])
    lines.append("")
    lines.append("_" + labels["experiment_note"] + "_")
    lines.append("")

    # method --------------------------------------------------------------
    lines.append("---")
    lines.append("")
    lines.append("### " + labels["method"])
    lines.append("")
    for note in report["limits"]:
        lines.append("- " + note)
    lines.append("")
    warnings = report.get("warnings") or []
    if warnings:
        lines.append("### " + labels["notes"])
        lines.append("")
        for warning in warnings:
            lines.append("- " + warning)
        lines.append("")

    if lang == "both":
        lines.append("---")
        lines.append("")
        lines.extend(_render_korean_summary(report))

    lines.append("---")
    lines.append("")
    lines.append("**%s:** %s" % (labels["next_step"], labels["next"].get(tier, labels["next"]["UNKNOWN"])))
    lines.append("")
    lines.append("_%s_" % labels["agent_hint"])

    return "\n".join(lines).rstrip() + "\n"


def _render_korean_summary(report):
    ko = STRINGS["ko"]
    verdict = report["verdict"]
    facts = report["facts"]
    tier = verdict["saturation_tier"]
    dup = DUP_LABELS_KO.get(verdict["duplicate_likelihood"], verdict["duplicate_likelihood"])
    conf = CONF_LABELS_KO.get(verdict["confidence"], verdict["confidence"])
    reality = "확인 불가" if verdict["reality_signal"] is None else "%d/100" % verdict["reality_signal"]
    saturation = (
        "확인 불가" if verdict["saturation_score"] is None else "%.1f/100" % verdict["saturation_score"]
    )
    lines = [
        "## 한국어 요약",
        "",
        "**판정: %s(%s)** - 실수요 신호 %s · 포화도 %s · 중복 가능성 %s · 신뢰도 %s"
        % (TIER_LABELS_KO.get(tier, tier), tier, reality, saturation, dup, conf),
        "",
        "- 기준 검색어: \"%s\" (후보 %d개 중 GitHub 일치가 있는 첫 구문, 한국어 구문은 추출 순서)"
        % (report["baseline"]["keyword"], len(report["input"]["keywords"])),
        "- GitHub: %s개 저장소, 최고 ★%s"
        % (_fmt_int(facts.get("github_total")), _fmt_int(facts.get("github_top_stars"))),
        "- Hacker News: %s건, 최고 관여도 %s"
        % (_fmt_int(facts.get("hn_total")), _fmt_int(facts.get("hn_max_engagement"))),
        "- App Store: %s개 앱, 최다 평가 %s건, 유료 %s개"
        % (
            _fmt_int(facts.get("ios_app_count")),
            _fmt_int(facts.get("ios_max_ratings")),
            _fmt_int(facts.get("ios_paid_apps"))
            + (" (구독 앱이 가려져 수익화는 측정 불가)" if facts.get("ios_paid_apps") == 0 else ""),
        ),
        "- 확인 못 한 곳: Product Hunt·Disquiet·BetaList·TAAFT·Flippa·Acquire.com·fello (무료 API 없음 → 수동 확인 목록)",
        "",
    ]
    return lines


def render_text(report):
    """Compact terminal summary: verdict, top hits, where to go next."""
    verdict = report["verdict"]
    facts = report["facts"]
    sources = report["sources"]
    lang = "ko" if report["input"]["lang"] == "ko" else "en"
    labels = STRINGS[lang]
    lines = []
    lines.append("idea-reality-check v%s - %s" % (report["version"], report["input"]["idea"]))
    reality = "n/a" if verdict["reality_signal"] is None else "%d/100" % verdict["reality_signal"]
    saturation = "n/a" if verdict["saturation_score"] is None else "%.1f/100" % verdict["saturation_score"]
    lines.append(
        "%s: %s - %s %s, %s %s, %s %s (%s: %s)"
        % (
            labels["verdict"],
            verdict["saturation_tier"],
            labels["reality"],
            reality,
            labels["saturation"],
            saturation,
            labels["duplicate"],
            verdict["duplicate_likelihood"],
            labels["confidence"],
            verdict["confidence"],
        )
    )
    lines.append('%s: "%s"' % (labels["baseline"], report["baseline"]["keyword"]))
    lines.extend(line[2:] for line in _scope_lines(report, labels) if line)
    lines.append("")

    github = _find_query(sources["github"]["queries"], report["baseline"]["keyword"])
    if github and github.get("status") == "ok":
        lines.append("GitHub: %s repos" % _fmt_int(github.get("total")))
        for item in (github.get("items") or [])[:5]:
            lines.append(
                "  - %s  *%s  %s" % (item["name"], _fmt_int(item["stars"]), item["url"])
            )
    elif github:
        lines.append("GitHub: %s (%s)" % (github.get("status"), github.get("error")))

    hn = _find_query(sources["hackernews"]["queries"], report["baseline"]["keyword"])
    if hn and hn.get("status") == "ok":
        top = max((item["points"] for item in (hn.get("items") or [])), default=0)
        lines.append("Hacker News: %s stories (top %s points)" % (_fmt_int(hn.get("total")), _fmt_int(top)))

    ios = sources["appstore"]["queries"]
    if ios and ios[0].get("status") == "ok":
        lines.append(
            "App Store (%s): %s apps, most-rated %s ratings"
            % (
                (ios[0].get("country") or "").upper(),
                _fmt_int(facts.get("ios_app_count")),
                _fmt_int(facts.get("ios_max_ratings")),
            )
        )
    lines.append("")
    if report.get("warnings"):
        lines.append("%s:" % labels["notes"])
        for warning in report["warnings"][:4]:
            lines.append("  - " + warning)
        lines.append("")
    lines.append("Full evidence report: --pretty   Machine-readable: --json")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _emit(text: str, stream=None):
    stream = stream or sys.stdout
    try:
        stream.write(text)
    except UnicodeEncodeError:
        buffer = getattr(stream, "buffer", None)
        if buffer is not None:
            buffer.write(text.encode("utf-8", "replace"))
        else:
            stream.write(text.encode("ascii", "replace").decode("ascii"))


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="check.py",
        description="Evidence-first market reality check for a product idea (free APIs only, no invented data).",
    )
    parser.add_argument("idea", nargs="?", help="The idea or keywords, in one line, in quotes.")
    parser.add_argument(
        "--keywords",
        help="Explicit search keywords, comma or pipe separated. Overrides automatic extraction.",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "ko", "both"],
        default="en",
        help="Report language and App Store storefront(s): en (US), ko (KR), both (US+KR, English report + Korean summary).",
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--pretty", action="store_true", help="Full Markdown evidence report.")
    output.add_argument("--json", action="store_true", help="Machine-readable JSON report.")
    parser.add_argument(
        "--timeout", type=float, default=DEFAULT_TIMEOUT, help="Per-request timeout in seconds (default 10)."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help="Results per source per keyword (default 5, max 20).",
    )
    parser.add_argument(
        "--max-keywords",
        type=int,
        default=DEFAULT_MAX_KEYWORDS,
        help="How many extracted keywords to search (default 3, max 5).",
    )
    parser.add_argument(
        "--deadline",
        type=float,
        default=None,
        help="Total seconds for the whole run. Requests that would start later are skipped and the report is built from what answered.",
    )
    parser.add_argument(
        "--cache-dir",
        help="Reuse successful API answers younger than 15 minutes from this directory (off by default). Helps re-runs stay under GitHub's limit.",
    )
    parser.add_argument("--dev", dest="dev", action="store_true", default=None, help="Force npm/PyPI name checks.")
    parser.add_argument(
        "--no-dev", dest="dev", action="store_false", help="Skip npm/PyPI checks even if the idea looks technical."
    )
    parser.add_argument("--version", action="version", version="idea-reality-check %s" % __version__)
    return parser.parse_args(argv)


def prepare_inputs(idea, keywords=None, max_keywords=DEFAULT_MAX_KEYWORDS, timeout=DEFAULT_TIMEOUT, limit=DEFAULT_LIMIT, deadline=None, note=None):
    """Validate options and derive (idea, keywords) exactly as the CLI does.

    keywords: a "a,b" string or a list, or None to extract from the idea.
    note: optional callable(str) for non-fatal notes. Raises InputError.
    Shared by main() and the MCP server so both read input the same way.
    """
    idea = " ".join((idea or "").split())
    if keywords:
        keywords = split_keywords(keywords if isinstance(keywords, str) else ",".join(keywords))
        if len(keywords) > MAX_KEYWORDS_CAP:
            # Each keyword costs one GitHub search; 10/min is the unauthenticated limit.
            if note:
                note(
                    "note: using the first %d of %d keywords (GitHub allows 10 searches/minute)"
                    % (MAX_KEYWORDS_CAP, len(keywords))
                )
            keywords = keywords[:MAX_KEYWORDS_CAP]
        if not idea:
            idea = ", ".join(keywords)
    else:
        if not idea:
            raise InputError('give an idea in quotes, or --keywords "a,b"')
        keywords = extract_keywords(idea, max(1, min(MAX_KEYWORDS_CAP, max_keywords)))

    if not keywords:
        raise InputError("no searchable keyword could be extracted; pass --keywords")
    if timeout <= 0:
        raise InputError("--timeout must be greater than 0")
    if limit < 1 or limit > 20:
        raise InputError("--limit must be between 1 and 20")
    if deadline is not None and deadline <= 0:
        raise InputError("--deadline must be greater than 0")
    return idea, keywords


def main(argv=None):
    args = parse_args(argv)
    try:
        idea, keywords = prepare_inputs(
            args.idea,
            args.keywords,
            args.max_keywords,
            args.timeout,
            args.limit,
            args.deadline,
            note=lambda message: _emit(message + "\n", sys.stderr),
        )
    except InputError as exc:
        _emit("error: %s\n" % exc, sys.stderr)
        return 2

    CACHE["dir"] = os.path.expanduser(args.cache_dir) if args.cache_dir else None
    CACHE["hits"] = 0
    try:
        report = build_report(
            idea,
            keywords,
            lang=args.lang,
            timeout=args.timeout,
            limit=args.limit,
            dev=args.dev,
            # Progress goes to stderr so --json on stdout stays parseable.
            progress=lambda message: _emit("[idea-reality-check] %s\n" % message, sys.stderr),
            deadline=args.deadline,
        )
    except InputError as exc:
        _emit("error: %s\n" % exc, sys.stderr)
        return 2
    except KeyboardInterrupt:
        _emit("interrupted\n", sys.stderr)
        return 130

    if args.json:
        _emit(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    elif args.pretty:
        _emit(render_markdown(report))
    else:
        _emit(render_text(report))

    if not report["verdict"]["sources_ok"]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
