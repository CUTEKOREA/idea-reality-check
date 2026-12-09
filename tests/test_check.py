#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for idea-reality-check.

No test touches the network: every HTTP call is mocked, so the suite runs
offline and deterministically. The one deliberate exception is the live smoke
test documented in the README, which is run by hand.

Run:
    python3 -m unittest discover -s tests -v
"""

import io
import json
import os
import socket
import sys
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from email.message import Message
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check  # noqa: E402

NOW = datetime(2026, 12, 8, 9, 0, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def ok_query(source="github", keyword="receipt tracker", total=10, items=None, **extra):
    query = check._query(source, keyword, "https://example.test/?q=" + keyword.replace(" ", "+"))
    query["status"] = "ok"
    query["http_status"] = 200
    query["total"] = total
    query["items"] = items or []
    query["retrieved_at"] = "2026-12-08T09:00:00Z"
    query.update(extra)
    return query


def failed_query(kind="rate_limited", source="github", keyword="receipt tracker", error="HTTP 403"):
    query = check._query(source, keyword, "https://example.test/")
    query["status"] = kind
    query["error"] = error
    return query


def github_item(name="acme/receipts", stars=120, days_ago=30, description="Receipt tracker"):
    pushed = (NOW - timedelta(days=days_ago)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "name": name,
        "url": "https://github.com/" + name,
        "stars": stars,
        "forks": 3,
        "pushed_at": pushed,
        "created_at": pushed,
        "description": description,
        "language": "Python",
        "archived": False,
    }


def hn_item(title="Show HN: receipt tracker", points=42, comments=7, days_ago=100):
    created = (NOW - timedelta(days=days_ago)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "title": title,
        "points": points,
        "comments": comments,
        "created_at": created,
        "url": "https://example.test/story",
        "hn_url": "https://news.ycombinator.com/item?id=1",
        "author": "pg",
    }


def ios_item(name="Receiptly", rating=4.5, ratings=1200, price=0.0, price_text="Free"):
    return {
        "name": name,
        "seller": "Acme",
        "rating": rating,
        "ratings": ratings,
        "price": price,
        "price_text": price_text,
        "url": "https://apps.apple.com/app/id1",
        "updated_at": "2026-11-01T00:00:00Z",
        "genre": "Finance",
    }


def http_error(code, body=b'{"message":"nope"}', headers=None):
    message = Message()
    for key, value in (headers or {}).items():
        message[key] = value
    return urllib.error.HTTPError(
        "https://example.test/", code, "error", message, io.BytesIO(body)
    )


FAKE_GITHUB = {
    "receipt tracker": 42,
    "expense tracker": 500,
    "receipt": 900,
    "tracker": 5000,
}


def fake_github(keyword, timeout=None, per_page=None, token=None):
    total = FAKE_GITHUB.get(keyword, 3)
    items = [github_item("acme/" + keyword.replace(" ", "-"), stars=120)]
    return ok_query("github", keyword, total, items)


def fake_hn(keyword, timeout=None):
    return ok_query("hackernews", keyword, 25, [hn_item()])


def fake_itunes(keyword, timeout=None, country="us", limit=20):
    query = ok_query("itunes", keyword, 4, [ios_item()])
    query["country"] = country
    query["total_is_capped"] = True
    return query


def fake_npm(keyword, timeout=None, size=5):
    return ok_query("npm", keyword, 7, [])


def fake_names(keyword, timeout=None):
    return {
        "keyword": keyword,
        "slug": check.slugify(keyword),
        "npm": {"registry": "npm", "slug": check.slugify(keyword), "url": "u", "status": "taken", "error": None},
        "pypi": {"registry": "pypi", "slug": check.slugify(keyword), "url": "u", "status": "free", "error": None},
    }


class FakeProviders:
    """Context manager patching every provider so nothing leaves the process."""

    def __init__(self, github=None, hn=None, itunes=None, npm=None, names=None):
        self.patches = {
            "github_query": github or fake_github,
            "hn_query": hn or fake_hn,
            "itunes_query": itunes or fake_itunes,
            "npm_search": npm or fake_npm,
            "name_availability": names or fake_names,
        }

    def __enter__(self):
        self.stack = mock.patch.multiple(check, **self.patches)
        return self.stack.__enter__()

    def __exit__(self, *exc):
        return self.stack.__exit__(*exc)


_REAL_BUILD_REPORT = check.build_report


def fake_report(idea, keywords):
    """A real report built from the fake providers (unaffected by patches of build_report)."""
    with FakeProviders():
        return _REAL_BUILD_REPORT(idea, keywords, lang="en", timeout=5)


# ---------------------------------------------------------------------------
# Text and keyword handling
# ---------------------------------------------------------------------------


class KeywordTests(unittest.TestCase):
    def test_phrase_comes_first(self):
        keywords = check.extract_keywords("AI receipt tracker for freelancers", limit=3)
        self.assertEqual(keywords[0], "receipt tracker")

    def test_stopwords_are_removed(self):
        keywords = check.extract_keywords("a better app for the busy freelancer", limit=5)
        joined = " ".join(keywords)
        for stopword in ("better", "app", "the"):
            self.assertNotIn(stopword, joined.split())

    def test_korean_particles_are_stripped(self):
        keywords = check.extract_keywords("프리랜서를 위한 영수증 정리 앱", limit=5)
        joined = " ".join(keywords)
        self.assertIn("영수증", joined)
        self.assertNotIn("프리랜서를", joined)

    def test_action_verbs_do_not_anchor_phrases(self):
        keywords = check.extract_keywords("CLI tool that parses bank statements", limit=3)
        self.assertNotIn("cli parses", keywords)
        self.assertIn("bank statements", keywords)
        self.assertEqual(keywords[0], "bank statements")

    def test_limit_is_respected(self):
        keywords = check.extract_keywords("inventory forecasting dashboard for warehouses", limit=2)
        self.assertEqual(len(keywords), 2)

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(check.extract_keywords(""), [])
        self.assertEqual(check.extract_keywords("   "), [])

    def test_split_keywords_handles_commas_and_pipes(self):
        self.assertEqual(
            check.split_keywords("invoice ocr, receipt scanner | menu planner;receipt scanner"),
            ["invoice ocr", "receipt scanner", "menu planner"],
        )

    def test_slugify(self):
        self.assertEqual(check.slugify("Invoice OCR!"), "invoice-ocr")
        self.assertEqual(check.slugify("  A__B  "), "a-b")

    def test_korean_detection(self):
        self.assertTrue(check.is_korean("영수증"))
        self.assertFalse(check.is_korean("receipt"))


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def bare_facts(**overrides):
    facts = {
        "baseline_keyword": "receipt tracker",
        "github_total": None,
        "github_top_stars": None,
        "github_recent_ratio": None,
        "github_direct_matches": None,
        "github_returned": None,
        "hn_total": None,
        "hn_max_engagement": None,
        "hn_recent_share": None,
        "hn_returned": None,
        "ios_app_count": None,
        "ios_max_ratings": None,
        "ios_paid_apps": None,
        "ios_rated_apps": None,
        "ios_relevant_apps": None,
        "ios_established_apps": None,
        "github_established": None,
        "npm_total": None,
        "package_names": [],
        "_ok_sources": [],
        "_evidence_items": 0,
    }
    facts.update(overrides)
    return facts


class ScoringTests(unittest.TestCase):
    def test_ratio_log_bounds(self):
        self.assertIsNone(check._ratio_log(None, 100))
        self.assertEqual(check._ratio_log(0, 100), 0.0)
        self.assertEqual(check._ratio_log(100000, 100), 1.0)
        self.assertGreater(check._ratio_log(50, 100), check._ratio_log(5, 100))

    def test_blue_ocean(self):
        verdict = check.score_facts(
            bare_facts(
                github_total=1,
                github_top_stars=3,
                github_recent_ratio=0.0,
                hn_total=1,
                hn_max_engagement=0,
                ios_app_count=1,
                ios_relevant_apps=1,
                ios_established_apps=0,
                github_established=0,
                ios_max_ratings=2,
                ios_paid_apps=0,
                _ok_sources=["github"],
                _evidence_items=2,
            )
        )
        self.assertEqual(verdict["saturation_tier"], "BLUE OCEAN")
        self.assertEqual(verdict["duplicate_likelihood"], "low")
        self.assertLess(verdict["saturation_score"], 30)

    def test_red_ocean(self):
        verdict = check.score_facts(
            bare_facts(
                github_total=50000,
                github_top_stars=40000,
                github_recent_ratio=0.9,
                github_direct_matches=5,
                hn_total=5000,
                hn_max_engagement=2000,
                ios_app_count=20,
                ios_relevant_apps=12,
                ios_established_apps=6,
                github_established=4,
                ios_max_ratings=900000,
                ios_paid_apps=4,
                _ok_sources=["github", "hackernews", "appstore"],
                _evidence_items=40,
            )
        )
        self.assertEqual(verdict["saturation_tier"], "RED OCEAN")
        self.assertEqual(verdict["duplicate_likelihood"], "high")
        self.assertGreaterEqual(verdict["saturation_score"], 75)

    def test_no_evidence_returns_null_scores(self):
        verdict = check.score_facts(bare_facts())
        self.assertIsNone(verdict["saturation_score"])
        self.assertIsNone(verdict["reality_signal"])
        self.assertEqual(verdict["saturation_tier"], "UNKNOWN")
        self.assertEqual(verdict["duplicate_likelihood"], "unverified")
        self.assertEqual(verdict["confidence"], "none")

    def test_missing_source_is_excluded_not_zeroed(self):
        strong_github = check.score_facts(
            bare_facts(
                github_total=900,
                github_top_stars=3000,
                github_recent_ratio=0.8,
                _ok_sources=["github"],
                _evidence_items=5,
            )
        )
        self.assertIsNotNone(strong_github["saturation_score"])
        # With App Store missing, GitHub-only evidence must not be dragged to 0.
        self.assertGreater(strong_github["reality_signal"], 40)
        used = strong_github["components_used"]["saturation"]
        self.assertNotIn("App Store presence", used)

    def test_direct_name_match_raises_duplicate_likelihood(self):
        verdict = check.score_facts(
            bare_facts(
                github_total=10,
                github_top_stars=20,
                github_recent_ratio=0.5,
                github_direct_matches=3,
                _ok_sources=["github"],
                _evidence_items=3,
            )
        )
        self.assertEqual(verdict["duplicate_likelihood"], "high")

    def test_zero_paid_apps_is_unmeasurable_not_zero(self):
        facts = bare_facts(github_top_stars=100, github_recent_ratio=0.5, ios_max_ratings=500, ios_paid_apps=0, _ok_sources=["github", "appstore"], _evidence_items=10)
        verdict = check.score_facts(facts)
        money = verdict["components"]["reality"][-1]
        self.assertIsNone(money["value"])
        self.assertEqual(money["status"], "unmeasurable")
        self.assertNotIn("Monetization evidence", verdict["components_used"]["reality"])
        self.assertLess(verdict["coverage"]["reality"], 1.0)
        facts["ios_paid_apps"] = 2
        paid = check.score_facts(facts)["components"]["reality"][-1]
        self.assertEqual(paid["value"], 1.0)

    def test_low_coverage_caps_confidence(self):
        self.assertEqual(check.confidence_for(3, 20, coverage=0.6), "medium")
        self.assertEqual(check.confidence_for(3, 20, coverage=0.8), "high")

    def test_unmeasurable_monetization_is_explained_in_both_languages(self):
        for lang, phrase in (("en", "not measurable"), ("ko", "측정 불가")):
            with FakeProviders():
                report = check.build_report("AI receipt tracker", ["receipt tracker"], lang=lang, timeout=5)
            self.assertIn(phrase, check.render_markdown(report))

    def test_no_raw_number_feeds_both_scores(self):
        verdict = check.score_facts(bare_facts(github_total=10, github_top_stars=10, github_established=0, github_recent_ratio=0.5, ios_relevant_apps=3, ios_established_apps=1, ios_max_ratings=5000, _ok_sources=["github", "appstore"], _evidence_items=8))
        sat_bases = {component["basis_key"] for component in verdict["components"]["saturation"]}
        real_bases = {component["basis_key"] for component in verdict["components"]["reality"]}
        self.assertEqual(sat_bases & real_bases, set())

    def test_established_players_and_archived_repos(self):
        items = [
            github_item("a/receipt-tracker", stars=500),
            github_item("b/receipt-tracker", stars=900),
            github_item("c/receipt-tracker", stars=20),
        ]
        items[1]["archived"] = True
        apps = [ios_item("Receipt Tracker A", ratings=5000), ios_item("Receipt Tracker B", ratings=10)]
        for item in items + apps:
            item["relevance"] = "direct"
        facts = check.build_facts("receipt tracker", [ok_query("github", "receipt tracker", 3, items)], [], [ok_query("itunes", "receipt tracker", 2, apps)], [], [], now=NOW)
        self.assertEqual(facts["github_established"], 1)
        self.assertEqual(facts["ios_relevant_apps"], 2)
        self.assertEqual(facts["ios_established_apps"], 1)

    def test_github_search_leaves_out_archived_repos(self):
        captured = {}

        def fake_get(url, **kwargs):
            captured["url"] = url
            return {"total_count": 0, "items": []}

        with mock.patch.object(check, "http_get_json", fake_get):
            check.github_query("receipt tracker")
        self.assertIn("archived%3Afalse", captured["url"])

    def test_tier_thresholds(self):
        self.assertEqual(check.tier_for(None), "UNKNOWN")
        self.assertEqual(check.tier_for(0), "BLUE OCEAN")
        self.assertEqual(check.tier_for(29.9), "BLUE OCEAN")
        self.assertEqual(check.tier_for(30), "FILLING UP")
        self.assertEqual(check.tier_for(55), "CROWDED")
        self.assertEqual(check.tier_for(75), "RED OCEAN")

    def test_confidence_levels(self):
        self.assertEqual(check.confidence_for(3, 20), "high")
        self.assertEqual(check.confidence_for(2, 6), "medium")
        self.assertEqual(check.confidence_for(1, 1), "low")
        self.assertEqual(check.confidence_for(0, 0), "none")

    def test_verdict_sentence_has_no_format_leftovers(self):
        for tier in ("UNKNOWN", "BLUE OCEAN", "FILLING UP", "CROWDED", "RED OCEAN"):
            sentence = check.verdict_sentence(tier, "receipt tracker", {}, "en")
            self.assertNotIn("%s", sentence)
            korean = check.verdict_sentence(tier, "영수증 정리", {}, "ko")
            self.assertNotIn("%s", korean)


# ---------------------------------------------------------------------------
# HTTP behaviour
# ---------------------------------------------------------------------------


class HttpTests(unittest.TestCase):
    def test_not_found_is_typed(self):
        with mock.patch("urllib.request.urlopen", side_effect=http_error(404)):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "not_found")

    def test_rate_limit_403_with_zero_remaining(self):
        error = http_error(403, headers={"X-RateLimit-Remaining": "0"})
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "rate_limited")
        self.assertIn("rate limit exhausted", ctx.exception.message)

    def test_plain_403_is_forbidden(self):
        error = http_error(403, headers={"X-RateLimit-Remaining": "42"})
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "forbidden")

    def test_timeout(self):
        with mock.patch("urllib.request.urlopen", side_effect=socket.timeout()):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "timeout")

    def test_server_error_retries_then_succeeds(self):
        payload = io.BytesIO(json.dumps({"ok": True}).encode("utf-8"))
        ok_response = mock.MagicMock()
        ok_response.read.return_value = payload.read()
        ok_response.headers.get_content_charset.return_value = "utf-8"
        ok_response.__enter__.return_value = ok_response
        with mock.patch(
            "urllib.request.urlopen", side_effect=[http_error(503), ok_response]
        ), mock.patch("time.sleep"):
            data = check.http_get_json("https://example.test/", retries=1)
        self.assertEqual(data, {"ok": True})

    def test_invalid_json_is_bad_response(self):
        response = mock.MagicMock()
        response.read.return_value = b"<html>not json</html>"
        response.headers.get_content_charset.return_value = "utf-8"
        response.__enter__.return_value = response
        with mock.patch("urllib.request.urlopen", return_value=response):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "bad_response")

    def test_provider_failure_is_recorded_not_raised(self):
        with mock.patch.object(check, "http_get_json", side_effect=check.FetchError("timeout", "slow")):
            query = check.github_query("receipt tracker", timeout=1)
        self.assertEqual(query["status"], "timeout")
        self.assertEqual(query["items"], [])
        self.assertIsNone(query["total"])


# ---------------------------------------------------------------------------
# Providers
# ---------------------------------------------------------------------------


class ProviderTests(unittest.TestCase):
    def test_github_quotes_multiword_phrase(self):
        captured = {}

        def fake_get(url, timeout=None, headers=None, retries=1):
            captured["url"] = url
            return {"total_count": 1, "items": []}

        with mock.patch.object(check, "http_get_json", side_effect=fake_get):
            query = check.github_query("receipt tracker", timeout=5, per_page=5)
        self.assertIn("%22receipt+tracker%22", captured["url"])
        self.assertIn("in%3Aname%2Cdescription", captured["url"])
        self.assertEqual(query["status"], "ok")
        self.assertEqual(query["total"], 1)

    def test_github_parses_items(self):
        payload = {
            "total_count": 900,
            "incomplete_results": False,
            "items": [
                {
                    "full_name": "acme/receipts",
                    "html_url": "https://github.com/acme/receipts",
                    "stargazers_count": 1234,
                    "forks_count": 12,
                    "pushed_at": "2026-11-01T00:00:00Z",
                    "created_at": "2024-01-01T00:00:00Z",
                    "description": "Receipt tracker",
                    "language": "TypeScript",
                    "archived": False,
                }
            ],
        }
        with mock.patch.object(check, "http_get_json", return_value=payload):
            query = check.github_query("receipt tracker", timeout=5, per_page=5)
        self.assertEqual(query["total"], 900)
        self.assertEqual(query["items"][0]["stars"], 1234)
        self.assertEqual(query["items"][0]["name"], "acme/receipts")

    def test_github_single_word_is_not_quoted(self):
        captured = {}
        with mock.patch.object(
            check,
            "http_get_json",
            side_effect=lambda url, **kw: captured.setdefault("url", url) and {"total_count": 1, "items": []},
        ):
            check.github_query("receipt", timeout=5)
        self.assertNotIn("%22receipt%22", captured["url"])

    def test_itunes_marks_result_count_capped(self):
        payload = {
            "resultCount": 1,
            "results": [
                {
                    "trackName": "Receiptly",
                    "sellerName": "Acme",
                    "averageUserRating": 4.123,
                    "userRatingCount": 99,
                    "price": 2.99,
                    "formattedPrice": "$2.99",
                    "trackViewUrl": "https://apps.apple.com/app/id1",
                    "currentVersionReleaseDate": "2026-10-01T00:00:00Z",
                    "primaryGenreName": "Finance",
                }
            ],
        }
        with mock.patch.object(check, "http_get_json", return_value=payload):
            query = check.itunes_query("receipt tracker", timeout=5, country="kr")
        self.assertTrue(query["total_is_capped"])
        self.assertEqual(query["country"], "kr")
        self.assertEqual(query["items"][0]["rating"], 4.12)
        self.assertEqual(query["items"][0]["price"], 2.99)

    def test_hn_marks_approximate_count(self):
        payload = {"nbHits": 36, "exhaustiveNbHits": False, "hits": []}
        with mock.patch.object(check, "http_get_json", return_value=payload):
            query = check.hn_query("receipt tracker", timeout=5)
        self.assertEqual(query["total"], 36)
        self.assertTrue(query["count_is_approximate"])

        payload["exhaustiveNbHits"] = True
        with mock.patch.object(check, "http_get_json", return_value=payload):
            query = check.hn_query("receipt tracker", timeout=5)
        self.assertFalse(query["count_is_approximate"])

    def test_name_availability_free_and_taken(self):
        calls = []

        def fake_get(url, timeout=None, headers=None, retries=1):
            calls.append(url)
            if "pypi" in url:
                raise check.FetchError("not_found", "HTTP 404", 404)
            return {"name": "invoice-ocr"}

        with mock.patch.object(check, "http_get_json", side_effect=fake_get):
            result = check.name_availability("invoice ocr", timeout=5)
        self.assertEqual(result["slug"], "invoice-ocr")
        self.assertEqual(result["npm"]["status"], "taken")
        self.assertEqual(result["pypi"]["status"], "free")
        self.assertTrue(any("pypi.org/pypi/invoice-ocr" in url for url in calls))

    def test_dev_mode_detection(self):
        detected, reason = check.detect_dev_mode("a CLI tool for parsing receipts", [])
        self.assertTrue(detected)
        self.assertIn("cli", reason)
        detected, _ = check.detect_dev_mode("a meal planner for couples", [])
        self.assertFalse(detected)


# ---------------------------------------------------------------------------
# Report assembly
# ---------------------------------------------------------------------------


class ReportTests(unittest.TestCase):
    def _report(self, **kwargs):
        with FakeProviders(**kwargs):
            return check.build_report(
                "AI receipt tracker", ["receipt tracker", "tracker app", "receipt"], lang="en", timeout=5
            )

    def test_report_shape(self):
        report = self._report()
        for key in ("tool", "version", "generated_at", "input", "baseline", "verdict", "components", "facts", "sources", "manual_checks", "warnings", "limits"):
            self.assertIn(key, report)
        self.assertEqual(report["baseline"]["keyword"], "receipt tracker")
        self.assertEqual(len(report["input"]["keywords"]), 3)
        self.assertIn(report["verdict"]["saturation_tier"], ("BLUE OCEAN", "FILLING UP", "CROWDED", "RED OCEAN"))
        self.assertEqual(report["sources"]["product_hunt"]["status"], "unavailable")

    def test_json_serializable(self):
        report = self._report()
        text = json.dumps(report, ensure_ascii=False)
        self.assertIn("idea-reality-check", text)
        self.assertEqual(json.loads(text)["tool"], "idea-reality-check")

    def test_facts_reflect_retrieved_numbers(self):
        report = self._report()
        self.assertEqual(report["facts"]["github_total"], 42)
        self.assertEqual(report["facts"]["hn_total"], 25)
        self.assertEqual(report["facts"]["ios_app_count"], 4)
        self.assertEqual(report["facts"]["github_direct_matches"], 1)

    def test_manual_checks_encode_the_keyword(self):
        report = self._report()
        ma = [item for item in report["manual_checks"] if item["group"] == "ma"]
        self.assertTrue(any("receipt+tracker" in item["url"] for item in ma))
        self.assertTrue(all(item["url"].startswith("https://") for item in report["manual_checks"]))

    def test_no_evidence_tags_unknown(self):
        def broken(keyword, *args, **kwargs):
            return failed_query("timeout", "github", keyword, "timed out")

        report = self._report(github=broken, hn=broken, itunes=broken)
        self.assertEqual(report["verdict"]["saturation_tier"], "UNKNOWN")
        self.assertIsNone(report["verdict"]["reality_signal"])
        self.assertEqual(report["verdict"]["sources_ok"], [])
        self.assertTrue(any("timeout" in warning for warning in report["warnings"]))

    def test_partial_source_keeps_scores(self):
        def broken(keyword, *args, **kwargs):
            return failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")

        report = self._report(github=broken)
        self.assertIsNotNone(report["verdict"]["saturation_score"])
        self.assertIn("appstore", report["verdict"]["sources_ok"])
        self.assertIn("github", report["verdict"]["sources_failed"])

    def test_broader_adjacent_query_warns(self):
        with FakeProviders():
            report = check.build_report(
                "AI receipt tracker", ["receipt tracker", "expense tracker"], lang="en", timeout=5
            )
        self.assertEqual(report["baseline"]["keyword"], "receipt tracker")
        self.assertTrue(any("Broader adjacent query" in warning for warning in report["warnings"]))

    def test_dev_mode_adds_package_checks(self):
        with FakeProviders():
            report = check.build_report("a CLI tool for receipts", ["receipt cli"], lang="en", timeout=5, dev=True)
        self.assertTrue(report["input"]["dev_mode"])
        self.assertTrue(report["sources"]["package_names"])
        self.assertTrue(any("Package name already taken" in warning for warning in report["warnings"]))


class RelevanceTests(unittest.TestCase):
    IDEA = "AI receipt tracker for freelancers"

    def test_read_receipt_is_a_false_friend(self):
        label, reason = check.classify_relevance(
            "read-receipt-tracker", "轻量级消息已读追踪服务，供 WeKit 等第三方微信模块对接", "receipt tracker", self.IDEA
        )
        self.assertEqual(label, "unrelated")
        self.assertIn("read receipt", reason)

    def test_trap_does_not_fire_when_the_idea_uses_the_phrase(self):
        label, _ = check.classify_relevance("read-receipt-tracker", "Track read receipts in chat", "read receipt", "read receipt tracker for chat")
        self.assertEqual(label, "direct")

    def test_foreign_script_description_is_unverified(self):
        label, _ = check.classify_relevance("japan-receipt-tracker-stack", "用 AI 辨識日文收據的旅行記帳工具", "receipt tracker", self.IDEA)
        self.assertEqual(label, "unverified")

    def test_phrase_words_in_description_are_direct(self):
        label, _ = check.classify_relevance("PersonalAccountant", "centralizes receipt tracking by forwarding emails", "receipt tracker", self.IDEA)
        self.assertEqual(label, "direct")

    def test_shared_idea_word_is_adjacent(self):
        label, reason = check.classify_relevance("Freelance invoices", "Invoices for freelancers", "receipt tracker", self.IDEA)
        self.assertEqual(label, "adjacent")
        self.assertIn("freelanc", reason)

    def test_no_shared_word_is_unrelated(self):
        label, _ = check.classify_relevance("Intuit QuickBooks for Business", "Business", "receipt tracker", self.IDEA)
        self.assertEqual(label, "unrelated")

    def test_korean_words_match_inside_inflected_text(self):
        label, _ = check.classify_relevance("우리집 식단관리", "식단을 관리하는 앱", "식단 관리", "부부 식단 관리 앱")
        self.assertEqual(label, "direct")

    def test_unrelated_rows_leave_the_score_but_stay_in_json(self):
        def github(keyword, *args, **kwargs):
            items = [
                github_item("x/read-receipt-tracker", stars=5000, description="WeChat read receipt tracker"),
                github_item("y/receipt-tracker", stars=12, description="Receipt tracker for freelancers"),
            ]
            return ok_query("github", keyword, 40, items)

        with FakeProviders(github=github):
            report = check.build_report(self.IDEA, ["receipt tracker"], lang="en", timeout=5)
        facts = report["facts"]
        self.assertEqual(facts["github_top_stars"], 12)
        self.assertEqual(facts["github_excluded_unrelated"], 1)
        raw = report["sources"]["github"]["queries"][0]["items"]
        self.assertEqual([item["relevance"] for item in raw], ["unrelated", "direct"])
        markdown = check.render_markdown(report)
        key = markdown.split("**Key evidence**")[1].split("**Saturation")[0]
        self.assertIn("y/receipt-tracker", key)
        self.assertNotIn("read-receipt", key)
        self.assertIn('"Receipt tracker for freelancers"', key)
        self.assertIn("1 of 2 returned rows judged unrelated", markdown)

    def test_unrelated_hn_story_gets_no_engagement_score(self):
        def hn(keyword, *args, **kwargs):
            return ok_query("hackernews", keyword, 2, [hn_item("Show HN: a chess engine in Rust", 900, 300), hn_item("Receipt tracker for freelancers", 3, 1)])

        with FakeProviders(hn=hn):
            report = check.build_report(self.IDEA, ["receipt tracker"], lang="en", timeout=5)
        self.assertEqual(report["facts"]["hn_max_engagement"], 4)


class ProgressDeadlineTests(unittest.TestCase):
    def test_progress_goes_to_stderr_and_json_stdout_stays_clean(self):
        out, err = io.StringIO(), io.StringIO()
        with FakeProviders(), redirect_stdout(out), redirect_stderr(err):
            code = check.main(["AI receipt tracker", "--json", "--timeout", "5"])
        self.assertEqual(code, 0)
        json.loads(out.getvalue())
        self.assertIn('GitHub "receipt tracker": ok', err.getvalue())
        self.assertIn("App Store", err.getvalue())

    def test_deadline_returns_a_partial_report(self):
        clock = iter([0.0] + [0.0] * 4 + [100.0] * 200)
        with FakeProviders(), mock.patch.object(check.time, "monotonic", lambda: next(clock)):
            report = check.build_report("AI receipt tracker", ["receipt tracker", "receipt"], lang="en", timeout=5, deadline=10)
        statuses = [query["status"] for query in report["sources"]["hackernews"]["queries"]]
        self.assertIn("deadline", statuses)
        self.assertTrue(report["input"]["partial"])
        self.assertTrue(report["warnings"][0].startswith("Partial result"))
        self.assertIn("github", report["verdict"]["sources_ok"])

    def test_bad_deadline_exit_two(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(check.main(["x y", "--deadline", "0"]), 2)


class RateLimitAndCacheTests(unittest.TestCase):
    def test_reset_header_becomes_wait_seconds(self):
        reset = str(int(check.time.time()) + 30)
        error = http_error(403, b'{"message":"API rate limit exceeded"}', {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": reset})
        with mock.patch.object(check.urllib.request, "urlopen", side_effect=error):
            with self.assertRaises(check.FetchError) as caught:
                check.http_get_json("https://api.github.com/search/repositories?q=x")
        self.assertEqual(caught.exception.kind, "rate_limited")
        self.assertTrue(25 <= caught.exception.wait_seconds <= 31)

    def test_github_backs_off_once_then_retries(self):
        calls = []

        def github(keyword, *args, **kwargs):
            calls.append(keyword)
            if len(calls) == 1:
                query = failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")
                query["retry_wait"] = 12
                return query
            return fake_github(keyword)

        sleeps = []
        with FakeProviders(github=github), mock.patch.object(check.time, "sleep", sleeps.append):
            report = check.build_report("AI receipt tracker", ["receipt tracker", "receipt"], lang="en", timeout=5)
        self.assertEqual(sleeps, [13])
        self.assertEqual(calls, ["receipt tracker", "receipt tracker", "receipt"])
        self.assertEqual(report["sources"]["github"]["status"], "ok")

    def test_rate_limit_wait_goes_through_the_sleep_hook(self):
        # The MCP server passes a sleep that a cancellation interrupts by raising.
        def github(keyword, *args, **kwargs):
            query = failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")
            query["retry_wait"] = 12
            return query

        class Interrupted(Exception):
            pass

        def sleep(seconds):
            raise Interrupted(seconds)

        with FakeProviders(github=github), mock.patch.object(check.time, "sleep", side_effect=AssertionError):
            with self.assertRaises(Interrupted) as caught:
                check.build_report("AI receipt tracker", ["receipt tracker"], lang="en", timeout=5, sleep=sleep)
        self.assertEqual(caught.exception.args, (13,))

    def test_github_does_not_wait_longer_than_the_cap_or_twice(self):
        def github(keyword, *args, **kwargs):
            query = failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")
            query["retry_wait"] = 600
            return query

        sleeps = []
        with FakeProviders(github=github), mock.patch.object(check.time, "sleep", sleeps.append):
            report = check.build_report("AI receipt tracker", ["receipt tracker", "receipt"], lang="en", timeout=5)
        self.assertEqual(sleeps, [])
        self.assertIn("not sent", report["sources"]["github"]["queries"][1]["error"])

    def test_cache_serves_a_second_identical_request(self):
        import tempfile

        payload = {"total_count": 1, "items": []}
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps(payload).encode("utf-8")
        response.headers.get_content_charset.return_value = "utf-8"
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(check.CACHE, {"dir": folder, "hits": 0}):
            with mock.patch.object(check.urllib.request, "urlopen", return_value=response) as opened:
                self.assertEqual(check.http_get_json("https://example.test/a"), payload)
                self.assertEqual(check.http_get_json("https://example.test/a"), payload)
            self.assertEqual(opened.call_count, 1)
            self.assertEqual(check.CACHE["hits"], 1)

    def test_cache_is_off_by_default(self):
        self.assertIsNone(check.CACHE["dir"])


class ReportLinkTests(unittest.TestCase):
    def test_providers_record_a_human_search_url(self):
        with mock.patch.object(check, "http_get_json", lambda url, **kw: {"total_count": 0, "items": [], "hits": [], "nbHits": 0, "results": [], "resultCount": 0, "objects": [], "total": 0}):
            gh = check.github_query("receipt tracker")
            hn = check.hn_query("receipt tracker")
            npm = check.npm_search("receipt tracker")
        self.assertTrue(gh["search_url"].startswith("https://github.com/search?"))
        self.assertIn("type=repositories", gh["search_url"])
        self.assertTrue(hn["search_url"].startswith("https://hn.algolia.com/?"))
        self.assertTrue(npm["search_url"].startswith("https://www.npmjs.com/search?"))

    def test_pretty_ends_with_next_step_and_agent_hint(self):
        for lang, step, hint in (("en", "**Next step:**", "fills sections 4 and 5"), ("ko", "**다음 한 걸음:**", "4·5절")):
            with FakeProviders():
                report = check.build_report("AI receipt tracker", ["receipt tracker"], lang=lang, timeout=5)
            tail = check.render_markdown(report).rstrip().splitlines()[-3:]
            self.assertTrue(tail[0].startswith(step), tail)
            self.assertIn(hint, tail[-1])

    def test_every_tier_has_a_next_step(self):
        for lang in ("en", "ko"):
            for tier in ("BLUE OCEAN", "FILLING UP", "CROWDED", "RED OCEAN", "UNKNOWN"):
                self.assertTrue(check.STRINGS[lang]["next"][tier])


class FakeResponse:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode("utf-8")
        self.headers = Message()
        self.headers["Content-Type"] = "application/json; charset=utf-8"

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, size=-1):
        return self.body


def routed_urlopen(routes):
    """urlopen stand-in: the first route whose host appears in the URL answers."""

    def opener(request, timeout=None):
        url = request.full_url
        for host, answer in routes.items():
            if host in url:
                if isinstance(answer, Exception):
                    raise answer
                return FakeResponse(answer)
        raise AssertionError("unexpected URL " + url)

    return opener


GITHUB_RECEIPT = {
    "total_count": 901,
    "incomplete_results": False,
    "items": [
        {"full_name": "g/read-receipt-tracker", "html_url": "https://github.com/g/read-receipt-tracker", "stargazers_count": 157, "forks_count": 1, "pushed_at": "2026-11-13T00:00:00Z", "description": "WeChat read receipt tracker service", "archived": False},
        {"full_name": "a/receiptstracker", "html_url": "https://github.com/a/receiptstracker", "stargazers_count": 13, "forks_count": 0, "pushed_at": "2012-07-27T00:00:00Z", "description": "A receipt tracking application", "archived": False},
    ],
}
HN_RECEIPT = {"nbHits": 2, "exhaustiveNbHits": True, "hits": [
    {"objectID": "1", "title": "Receipt tracker for freelancers", "points": 5, "num_comments": 2, "created_at": "2026-05-12T00:00:00Z"},
    {"objectID": "2", "title": "Show HN: My chess engine", "points": 400, "num_comments": 90, "created_at": "2026-05-12T00:00:00Z"},
]}
ITUNES_RECEIPT = {"resultCount": 2, "results": [
    {"trackName": "Receipt Tracker Pro", "averageUserRating": 4.5, "userRatingCount": 2500, "price": 0.0, "formattedPrice": "Free", "trackViewUrl": "https://apps.apple.com/app/id1", "primaryGenreName": "Finance", "description": "Scan receipts."},
    {"trackName": "Chess Clock", "averageUserRating": 4.0, "userRatingCount": 90000, "price": 1.99, "formattedPrice": "$1.99", "trackViewUrl": "https://apps.apple.com/app/id2", "primaryGenreName": "Games", "description": "A clock."},
]}


class MockedNetworkTests(unittest.TestCase):
    """The whole pipeline, from urlopen up, with canned answers and no network."""

    def _run(self, routes, keywords=("receipt tracker",)):
        with mock.patch.object(check.urllib.request, "urlopen", routed_urlopen(routes)), mock.patch.object(check.time, "sleep", lambda s: None):
            return check.build_report("AI receipt tracker for freelancers", list(keywords), lang="en", timeout=5)

    def test_unrelated_rows_never_reach_a_score(self):
        report = self._run({"api.github.com": GITHUB_RECEIPT, "hn.algolia.com": HN_RECEIPT, "itunes.apple.com": ITUNES_RECEIPT})
        facts = report["facts"]
        self.assertEqual(facts["github_top_stars"], 13)
        self.assertEqual(facts["hn_max_engagement"], 7)
        self.assertEqual(facts["ios_max_ratings"], 2500)
        self.assertEqual(facts["ios_paid_apps"], 0)  # the paid chess app is unrelated
        self.assertIsNone(report["verdict"]["components"]["reality"][-1]["value"])
        self.assertEqual(len(report["sources"]["appstore"]["queries"][0]["items"]), 2)

    def test_api_failures_give_a_partial_report(self):
        rate = http_error(403, b'{"message":"API rate limit exceeded"}', {"X-RateLimit-Remaining": "0"})
        report = self._run({"api.github.com": rate, "hn.algolia.com": socket.timeout(), "itunes.apple.com": ITUNES_RECEIPT})
        self.assertEqual(report["verdict"]["sources_ok"], ["appstore"])
        self.assertEqual(set(report["verdict"]["sources_failed"]), {"github", "hackernews"})
        self.assertIsNotNone(report["verdict"]["saturation_score"])
        self.assertEqual(report["verdict"]["confidence"], "low")
        self.assertIn("rate_limited", " ".join(report["warnings"]))

    def test_everything_down_is_unknown(self):
        down = urllib.error.URLError("no route")
        report = self._run({"api.github.com": down, "hn.algolia.com": down, "itunes.apple.com": down})
        self.assertEqual(report["verdict"]["saturation_tier"], "UNKNOWN")
        self.assertIn("Nothing here is a verdict yet", check.render_markdown(report))


class BoundaryScoreTests(unittest.TestCase):
    """Facts that land exactly on a tier edge, found by searching small integer inputs."""

    def _score(self, hn, related, established):
        facts = bare_facts(hn_total=hn, ios_relevant_apps=related, ios_established_apps=established, _ok_sources=["appstore"], _evidence_items=10)
        verdict = check.score_facts(facts)
        return verdict["saturation_score"], verdict["saturation_tier"]

    def test_75_is_red_and_74_9_is_crowded(self):
        self.assertEqual(self._score(0, 9, 5), (75.0, "RED OCEAN"))
        self.assertEqual(self._score(50, 3, 5), (74.9, "CROWDED"))

    def test_55_and_30_edges(self):
        self.assertEqual(self._score(39, 0, 4), (55.0, "CROWDED"))
        self.assertEqual(self._score(38, 0, 4), (54.9, "FILLING UP"))
        self.assertEqual(self._score(39, 1, 1), (30.0, "FILLING UP"))
        self.assertEqual(self._score(38, 1, 1), (29.9, "BLUE OCEAN"))


class ScopeTests(unittest.TestCase):
    def test_modifier_left_out_of_the_search_puts_the_niche_on_hold(self):
        def github(keyword, *args, **kwargs):
            return ok_query("github", keyword, 30, [github_item("a/menu-planner", description="Weekly menu planner")])

        with FakeProviders(github=github):
            report = check.build_report("menu planner for couples", ["menu planner"], lang="en", timeout=5)
        scope = report["scope"]
        self.assertEqual(scope["judged"], "menu planner")
        self.assertEqual(scope["left_out"], ["couples"])
        self.assertTrue(scope["niche_on_hold"])
        markdown = check.render_markdown(report)
        self.assertIn('Judged scope: "menu planner"', markdown)
        self.assertIn("niche call is on hold", markdown)

    def test_niche_rows_are_counted_when_rows_mention_the_modifier(self):
        def github(keyword, *args, **kwargs):
            return ok_query("github", keyword, 30, [github_item("a/menu-planner", description="Menu planner for couples")])

        with FakeProviders(github=github):
            report = check.build_report("menu planner for couples", ["menu planner"], lang="ko", timeout=5)
        self.assertFalse(report["scope"]["niche_on_hold"])
        self.assertEqual(report["scope"]["niche_rows"], 1)
        self.assertIn("실제로 판정한 범위", check.render_markdown(report))

    def test_keywords_only_run_has_no_scope_line(self):
        with FakeProviders():
            report = check.build_report("receipt tracker, receipt", ["receipt tracker", "receipt"], lang="en", timeout=5)
        self.assertEqual(report["scope"]["left_out"], [])
        self.assertNotIn("Judged scope", check.render_markdown(report))


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


class RenderTests(unittest.TestCase):
    def _report(self, lang="en"):
        with FakeProviders():
            return check.build_report(
                "AI receipt tracker", ["receipt tracker", "tracker app", "receipt"], lang=lang, timeout=5
            )

    def test_english_report_has_all_five_sections(self):
        markdown = check.render_markdown(self._report("en"))
        for heading in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "### Method & limits"):
            self.assertIn(heading, markdown)
        self.assertIn("**Verdict", markdown)
        self.assertIn("github.com", markdown)
        self.assertIn("source: `https://", markdown)

    def test_korean_report_is_korean(self):
        markdown = check.render_markdown(self._report("ko"))
        self.assertIn("## 1. 판정과 포화 신호", markdown)
        self.assertIn("실수요 신호", markdown)
        self.assertIn("방법과 한계", markdown)

    def test_both_language_appends_korean_summary(self):
        markdown = check.render_markdown(self._report("both"))
        self.assertIn("## 1. Verdict & saturation signal", markdown)
        self.assertIn("## 한국어 요약", markdown)

    def test_text_summary_is_short(self):
        report = self._report("en")
        text = check.render_text(report)
        self.assertLess(len(text.splitlines()), 25)
        self.assertIn("--pretty", text)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class CliTests(unittest.TestCase):
    def _run(self, argv, providers=None):
        buffer = io.StringIO()
        with FakeProviders(**(providers or {})), redirect_stdout(buffer), redirect_stderr(io.StringIO()):
            code = check.main(argv)
        return code, buffer.getvalue()

    def test_json_output_exit_zero(self):
        code, output = self._run(["AI receipt tracker", "--json", "--timeout", "5"])
        self.assertEqual(code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["tool"], "idea-reality-check")
        self.assertIn("verdict", payload)

    def test_pretty_output_is_markdown(self):
        code, output = self._run(["AI receipt tracker", "--pretty", "--timeout", "5"])
        self.assertEqual(code, 0)
        self.assertTrue(output.startswith("# Idea Reality Check"))

    def test_invalid_input_exit_two(self):
        code, output = self._run([])
        self.assertEqual(code, 2)
        self.assertEqual(output, "")

    def test_bad_limit_exit_two(self):
        code, _ = self._run(["receipt tracker", "--limit", "99"])
        self.assertEqual(code, 2)

    def test_bad_timeout_exit_two(self):
        code, _ = self._run(["receipt tracker", "--timeout", "0"])
        self.assertEqual(code, 2)

    def test_no_evidence_exit_three(self):
        def broken(keyword, *args, **kwargs):
            return failed_query("network_error", "github", keyword, "DNS failure")

        code, output = self._run(
            ["receipt tracker", "--json"],
            providers={"github": broken, "hn": broken, "itunes": broken},
        )
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(output)["verdict"]["saturation_tier"], "UNKNOWN")

    def test_explicit_keywords_override_extraction(self):
        code, output = self._run(
            ["--keywords", "invoice ocr,receipt scanner", "--json", "--timeout", "5"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["input"]["keywords"], ["invoice ocr", "receipt scanner"])

    def test_max_keywords_caps_queries(self):
        code, output = self._run(
            ["inventory forecasting dashboard for warehouses and shops", "--json", "--max-keywords", "2", "--timeout", "5"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(output)["input"]["keywords"]), 2)


# ---------------------------------------------------------------------------
# v1.1 hardening: phrase boundaries, Korean morphology, HTTP edge cases
# ---------------------------------------------------------------------------


class PhraseBoundaryTests(unittest.TestCase):
    def test_no_phrase_across_a_stopword(self):
        keywords = check.extract_keywords("AI receipt tracker for freelancers", limit=5)
        self.assertNotIn("tracker freelancers", keywords)
        self.assertEqual(keywords[0], "receipt tracker")

    def test_no_phrase_across_punctuation(self):
        keywords = check.extract_keywords("menu planner, couples budget", limit=5)
        self.assertNotIn("planner couples", keywords)

    def test_category_modifiers_are_not_keywords(self):
        keywords = check.extract_keywords("B2B invoice OCR SaaS", limit=5)
        self.assertEqual(keywords[0], "invoice ocr")
        self.assertNotIn("saas", keywords)
        self.assertNotIn("b2b invoice", keywords)

    def test_korean_phrases_read_from_the_end(self):
        keywords = check.extract_keywords("동네 카페 재고 관리 앱", limit=5)
        self.assertEqual(keywords[0], "재고 관리")

    def test_category_word_does_not_join_a_korean_phrase(self):
        keywords = check.extract_keywords("AI 기반 회의록 요약 SaaS", limit=5)
        self.assertEqual(keywords[0], "회의록 요약")
        self.assertNotIn("요약 saas", keywords)

    def test_english_first_when_idea_is_mostly_english(self):
        keywords = check.extract_keywords("receipt tracker for 프리랜서", limit=5)
        self.assertEqual(keywords[0], "receipt tracker")


class KoreanMorphologyTests(unittest.TestCase):
    def test_multi_syllable_particles_are_stripped(self):
        self.assertEqual(check._normalize_korean("프리랜서에게서"), "프리랜서")
        self.assertEqual(check._normalize_korean("직장인에게"), "직장인")
        self.assertEqual(check._normalize_korean("사무실에서는"), "사무실")
        self.assertEqual(check._normalize_korean("프리랜서로서"), "프리랜서")
        self.assertEqual(check._normalize_korean("직장인으로서"), "직장인")

    def test_particle_must_agree_with_final_consonant(self):
        self.assertEqual(check._normalize_korean("직장인을"), "직장인")
        self.assertEqual(check._normalize_korean("프리랜서를"), "프리랜서")
        self.assertEqual(check._normalize_korean("전문가"), "전문가")
        self.assertEqual(check._normalize_korean("번역가"), "번역가")
        self.assertEqual(check._normalize_korean("소아과"), "소아과")
        self.assertEqual(check._normalize_korean("지하철로"), "지하철")

    def test_common_nouns_are_protected(self):
        self.assertEqual(check._normalize_korean("고양이"), "고양이")
        self.assertEqual(check._normalize_korean("고속도로"), "고속도로")

    def test_predicate_endings_leave_the_verbal_noun(self):
        self.assertEqual(check._normalize_korean("비교하는"), "비교")
        self.assertEqual(check._normalize_korean("관리해주는"), "관리")

    def test_short_verb_forms_are_dropped(self):
        self.assertEqual(check._normalize_korean("사는"), "")
        self.assertEqual(check._normalize_korean("마을"), "마을")
        self.assertEqual(check._normalize_korean("수은"), "수은")
        self.assertNotIn("받은", check.extract_keywords("고객에게 받은 견적서 정리", limit=5))

    def test_nouns_ending_like_predicates_or_particles_survive(self):
        # Regressions found in review: 한/로/도 endings that are part of the noun.
        for noun in ("예약기한", "접근권한", "매크로", "전자회로", "신뢰도", "만족도"):
            self.assertEqual(check._normalize_korean(noun), noun)

    def test_comma_separated_korean_keeps_first_clause_first(self):
        keywords = check.extract_keywords("영수증 관리 앱, 프리랜서 직장인 대상", limit=5)
        self.assertEqual(keywords[0], "영수증 관리")
        self.assertNotIn("직장인 대상", keywords)

    def test_latin_term_plus_korean_noun_is_a_phrase(self):
        self.assertEqual(check.extract_keywords("PDF 요약 도구", limit=3)[0], "pdf 요약")
        self.assertEqual(check.extract_keywords("SQL 튜닝 도구", limit=3)[0], "sql 튜닝")

    def test_generic_korean_heads_go_last(self):
        self.assertEqual(check.extract_keywords("동네 분식집 운영 관리 앱", limit=3)[0], "분식집 운영")
        self.assertEqual(check.extract_keywords("시장 경매 단가 확인 앱", limit=3)[0], "경매 단가")
        self.assertIn("운영 관리", check.extract_keywords("동네 분식집 운영 관리 앱", limit=5))
        self.assertEqual(check.extract_keywords("동네 카페 재고 관리 앱", limit=3)[0], "재고 관리")

    def test_batchim_detection(self):
        self.assertTrue(check._has_batchim("인"))
        self.assertFalse(check._has_batchim("서"))
        self.assertFalse(check._has_batchim("a"))


class HttpHardeningTests(unittest.TestCase):
    def test_secondary_rate_limit_is_rate_limited(self):
        error = http_error(403, b'{"message":"You have exceeded a secondary rate limit."}', {"X-RateLimit-Remaining": "12"})
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "rate_limited")

    def test_abuse_detection_403_is_rate_limited(self):
        error = http_error(
            403,
            b'{"message":"You have triggered an abuse detection mechanism. Please wait."}',
            {"X-RateLimit-Remaining": "12", "Retry-After": "60"},
        )
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/", retries=0)
        self.assertEqual(ctx.exception.kind, "rate_limited")

    def test_error_detail_drops_ip_addresses(self):
        detail = check._detail_suffix('{"message":"API rate limit exceeded for 192.0.2.123. Later text')
        self.assertNotIn("192.0.2.123", detail)
        detail = check._detail_suffix('{"message":"API rate limit exceeded for 2001:db8::1."}')
        self.assertNotIn("2001:db8", detail)

    def test_itunes_missing_price_and_ratings_are_unverified(self):
        with mock.patch.object(check, "http_get_json", return_value={"results": [{"trackName": "example"}]}):
            query = check.itunes_query("receipt tracker")
        self.assertIsNone(query["items"][0]["price"])
        self.assertIsNone(query["items"][0]["ratings"])
        facts = check.build_facts("receipt tracker", [], [], [query], [], [])
        self.assertIsNone(facts["ios_max_ratings"])
        self.assertIsNone(facts["ios_paid_apps"])

    def test_short_retry_after_429_is_retried_once(self):
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b'{"ok": true}'
        response.headers.get_content_charset.return_value = "utf-8"
        error = http_error(429, b"slow down", {"Retry-After": "1"})
        with mock.patch("urllib.request.urlopen", side_effect=[error, response]), mock.patch("time.sleep") as sleep:
            self.assertEqual(check.http_get_json("https://example.test/"), {"ok": True})
        sleep.assert_called_once_with(1.0)

    def test_long_retry_after_429_is_not_waited_for(self):
        error = http_error(429, b"slow down", {"Retry-After": "60"})
        with mock.patch("urllib.request.urlopen", side_effect=error), mock.patch("time.sleep") as sleep:
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/")
        self.assertEqual(ctx.exception.kind, "rate_limited")
        sleep.assert_not_called()

    def test_truncated_body_is_network_error(self):
        import http.client

        with mock.patch("urllib.request.urlopen", side_effect=http.client.IncompleteRead(b"")):
            with self.assertRaises(check.FetchError) as ctx:
                check.http_get_json("https://example.test/")
        self.assertEqual(ctx.exception.kind, "network_error")

    def test_missing_result_list_is_bad_response_not_zero(self):
        with mock.patch.object(check, "http_get_json", return_value={"resultCount": 0}):
            query = check.itunes_query("receipt tracker")
        self.assertEqual(query["status"], "bad_response")
        self.assertIsNone(query["total"])
        with mock.patch.object(check, "http_get_json", return_value={"message": "oops"}):
            self.assertEqual(check.github_query("receipt tracker")["status"], "bad_response")

    def test_missing_result_count_uses_returned_rows(self):
        payload = {"results": [{"trackName": "A", "userRatingCount": 3}]}
        with mock.patch.object(check, "http_get_json", return_value=payload):
            query = check.itunes_query("receipt tracker")
        self.assertEqual(query["total"], 1)

    def test_hn_quotes_multiword_phrase(self):
        seen = {}

        def fake_get(url, **kwargs):
            seen["url"] = url
            return {"hits": [], "nbHits": 0, "exhaustive": {"nbHits": False}}

        with mock.patch.object(check, "http_get_json", side_effect=fake_get):
            query = check.hn_query("receipt tracker")
        self.assertIn("%22receipt+tracker%22", seen["url"])
        self.assertTrue(query["count_is_approximate"])


class ReportHardeningTests(unittest.TestCase):
    def test_error_detail_drops_account_identifiers(self):
        body = (
            '{"message":"API rate limit exceeded for user ID 12345678. If you reach out to GitHub '
            'Support, include the request ID FF9D:3F82E7:36532 and timestamp'
        )
        detail = check._detail_suffix(body)
        self.assertNotIn("12345678", detail)
        self.assertNotIn("FF9D", detail)
        self.assertIn("API rate limit exceeded", detail)

    def test_rate_limit_advice_depends_on_token(self):
        def limited(keyword, *args, **kwargs):
            return failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")

        with FakeProviders(github=limited):
            anonymous = check.build_report("x", ["receipt tracker"], timeout=5, github_token="")
            token = check.build_report("x", ["receipt tracker"], timeout=5, github_token="t")
        self.assertTrue(any("set GITHUB_TOKEN" in warning for warning in anonymous["warnings"]))
        self.assertFalse(any("set GITHUB_TOKEN" in warning for warning in token["warnings"]))

    def test_github_stops_after_rate_limit(self):
        calls = []

        def limited(keyword, *args, **kwargs):
            calls.append(keyword)
            return failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")

        with FakeProviders(github=limited):
            report = check.build_report("x", ["receipt tracker", "expense tracker", "receipt"], timeout=5)
        self.assertEqual(calls, ["receipt tracker"])
        statuses = [query["status"] for query in report["sources"]["github"]["queries"]]
        self.assertEqual(statuses, ["rate_limited"] * 3)
        self.assertIn("not sent", report["sources"]["github"]["queries"][1]["error"])

    def test_korean_baseline_keeps_extraction_order(self):
        def github(keyword, *args, **kwargs):
            return ok_query("github", keyword, {"재고 관리": 0, "카페 재고": 2}.get(keyword, 0), [])

        with FakeProviders(github=github):
            report = check.build_report("동네 카페 재고 관리", ["재고 관리", "카페 재고"], lang="ko", timeout=5)
        self.assertEqual(report["baseline"]["keyword"], "재고 관리")
        self.assertTrue(any("영어 --keywords" in warning for warning in report["warnings"]))

    def test_manual_checks_carry_web_search_and_record_fields(self):
        checks = check.manual_checks("receipt tracker")
        self.assertEqual(len(checks), 7)
        for item in checks:
            self.assertIn('"receipt tracker"', item["web_search"])
            self.assertTrue(item["web_search"].startswith("site:"))
            self.assertTrue(item["record"])
            self.assertEqual(item["status"], "not_checked")
            self.assertNotIn("{q}", item["url"])

    def test_pretty_labels_both_score_tables_and_sources(self):
        with FakeProviders():
            report = check.build_report("AI receipt tracker", ["receipt tracker"], timeout=5)
        markdown = check.render_markdown(report)
        self.assertIn("**Saturation ", markdown)
        self.assertIn("**Reality signal ", markdown)
        self.assertIn("Sources answered:", markdown)
        self.assertIn("**Key evidence**", markdown)
        self.assertIn("site:producthunt.com", markdown)

    def test_explicit_keywords_are_capped(self):
        buffer, errors = io.StringIO(), io.StringIO()
        with FakeProviders(), redirect_stdout(buffer), redirect_stderr(errors):
            code = check.main(["--keywords", "a1 b,c2 d,e3 f,g4 h,i5 j,k6 l", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(buffer.getvalue())["input"]["keywords"]), 5)
        self.assertIn("first 5 of 6", errors.getvalue())


class EvalCasesTests(unittest.TestCase):
    """The offline half of evals/ runs with the unit suite."""

    def test_offline_eval_cases_pass(self):
        sys.path.insert(0, os.path.join(ROOT, "evals"))
        import run_evals

        with redirect_stdout(io.StringIO()) as output:
            code = run_evals.main([])
        self.assertEqual(code, 0, output.getvalue())


class McpServerTests(unittest.TestCase):
    """A real subprocess speaking newline-delimited JSON-RPC over stdio; urlopen is faked inside it."""

    def _session(self, messages, extra_env=None):
        import subprocess

        env = dict(os.environ)
        env.update(extra_env or {})
        env["PYTHONPATH"] = os.pathsep.join([os.path.join(ROOT, "tests"), os.path.join(ROOT, "scripts")])
        env.pop("GITHUB_TOKEN", None)
        code = "import mcp_fake_network, mcp_server, sys; sys.exit(mcp_server.serve())"
        stdin = "".join(json.dumps(m) + "\n" if not isinstance(m, str) else m + "\n" for m in messages)
        done = subprocess.run(
            [sys.executable, "-c", code], input=stdin.encode("utf-8"), capture_output=True, env=env, timeout=60
        )
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        lines = done.stdout.decode("utf-8").splitlines()

        def strict(constant):
            raise ValueError("non-JSON constant %s" % constant)

        return [json.loads(line, parse_constant=strict) for line in lines], done.stderr.decode("utf-8")

    def _call(self, request_id, arguments, meta=None):
        params = {"name": "check_idea", "arguments": arguments}
        if meta:
            params["_meta"] = meta
        return {"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": params}

    def _by_id(self, replies):
        return {reply["id"]: reply for reply in replies if isinstance(reply, dict) and "id" in reply}

    def test_initialize_list_call_round_trip(self):
        replies, stderr = self._session([
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "check_idea", "arguments": {"idea": "menu planner for couples", "keywords": ["menu planner"]}}},
        ])
        self.assertEqual([reply["id"] for reply in replies], [1, 2, 3])  # no reply to the notification
        init = replies[0]["result"]
        self.assertEqual(init["protocolVersion"], "2025-06-18")
        self.assertEqual(init["serverInfo"]["version"], check.__version__)
        self.assertIn("tools", init["capabilities"])
        tools = replies[1]["result"]["tools"]
        self.assertEqual([tool["name"] for tool in tools], ["check_idea"])
        result = replies[2]["result"]
        self.assertFalse(result["isError"])
        report = result["structuredContent"]
        self.assertEqual(report["tool"], "idea-reality-check")
        self.assertEqual(report["baseline"]["keyword"], "menu planner")
        self.assertEqual(report["facts"]["github_top_stars"], 340)
        self.assertIn("Verdict", result["content"][0]["text"])
        self.assertIn('GitHub "menu planner": ok', stderr)

    def test_protocol_errors_and_version_fallback(self):
        replies, _ = self._session([
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}},
            "{not json",
            {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "nope", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "check_idea", "arguments": {"limit": 99, "idea": "menu planner"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "ping"},
        ])
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(replies[1]["error"]["code"], -32700)
        self.assertEqual(replies[2]["error"]["code"], -32601)
        self.assertEqual(replies[3]["error"]["code"], -32602)
        self.assertTrue(replies[4]["result"]["isError"])
        self.assertIn("limit must be between 1 and 20", replies[4]["result"]["content"][0]["text"])
        self.assertNotIn("--", replies[4]["result"]["content"][0]["text"])
        self.assertEqual(replies[5]["result"], {})


    def test_summary_is_default_and_full_has_every_row(self):
        replies, _ = self._session([
            self._call(1, {"idea": "menu planner for couples", "keywords": ["menu planner"]}),
            self._call(2, {"idea": "menu planner for couples", "keywords": ["menu planner"], "detail": "full"}),
        ])
        by_id = self._by_id(replies)
        summary = by_id[1]["result"]["structuredContent"]
        full = by_id[2]["result"]["structuredContent"]
        self.assertEqual(summary["detail"], "summary")
        self.assertEqual(sorted(summary), sorted(set(full) | {"detail"}))  # same top-level keys as full
        self.assertEqual(summary["verdict"], full["verdict"])
        self.assertLessEqual(max(len(q["items"]) for q in summary["sources"]["github"]["queries"]), 3)
        self.assertIn("components", full)
        self.assertIn("items", full["sources"]["github"]["queries"][0])
        text = by_id[1]["result"]["content"][0]["text"]
        self.assertIn("https://apps.apple.com/app/id9", text)  # App Store row is in the text fallback too
        self.assertNotIn("--json", text)

    def test_input_validation_never_leaks_internal_errors(self):
        replies, _ = self._session([
            '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_idea","arguments":{"idea":"menu planner","timeout":1e309}}}',
            '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"check_idea","arguments":{"idea":"menu planner","timeout":NaN}}}',
            self._call(3, {"idea": "menu planner", "keywords": ["menu planner"], "timeout": None, "limit": None}),
            self._call(4, {"idea": "x" * 1001}),
            self._call(5, {"idea": "menu planner", "max_keywords": 99}),
            self._call(6, {"idea": ""}),
        ])
        by_id = self._by_id(replies)
        for request_id in (1, 2, 4, 5, 6):
            self.assertTrue(by_id[request_id]["result"]["isError"], by_id[request_id])
        self.assertIn("finite", by_id[1]["result"]["content"][0]["text"])
        self.assertFalse(by_id[3]["result"]["isError"])  # null means "use the default"
        self.assertEqual(by_id[3]["result"]["structuredContent"]["input"]["timeout"], check.DEFAULT_TIMEOUT)

    def test_envelope_errors_batches_and_initialize(self):
        replies, _ = self._session([
            "{}",
            {"jsonrpc": "2.0", "id": None, "method": "ping"},
            {"jsonrpc": "2.0", "id": True, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping", "params": False},
            {"jsonrpc": "2.0", "id": 4, "method": "initialize"},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "check_idea", "arguments": [1]}},
            [{"jsonrpc": "2.0", "id": 6, "method": "ping"}, {"jsonrpc": "2.0", "id": 7, "method": "ping"}],
            [{"jsonrpc": "2.0", "method": "notifications/initialized"}],
            "[]",
        ])
        self.assertEqual([r["error"]["code"] for r in replies[:3]], [-32600, -32600, -32600])
        self.assertEqual(replies[3]["error"]["code"], -32602)
        self.assertEqual(replies[4]["error"]["code"], -32602)
        self.assertEqual(replies[5]["error"]["code"], -32602)
        self.assertEqual([r["id"] for r in replies[6]], [6, 7])  # batch answered as an array
        self.assertEqual(replies[7]["error"]["code"], -32600)  # the notification-only batch got nothing; "[]" is an error
        self.assertEqual(len(replies), 8)

    def test_ping_and_cancel_are_handled_while_a_check_runs(self):
        replies, _ = self._session([
            self._call(1, {"idea": "menu planner", "keywords": ["menu planner"]}, {"progressToken": "p1"}),
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            self._call(3, {"idea": "menu planner", "keywords": ["menu planner"]}),
            {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 3}},
            {"jsonrpc": "2.0", "id": 4, "method": "ping"},
        ], {"MCP_FAKE_DELAY": "0.3"})
        ids = [r.get("id") for r in replies if "id" in r]
        self.assertLess(ids.index(2), ids.index(1))  # ping did not wait for the running check
        self.assertLess(ids.index(4), ids.index(1))
        self.assertNotIn(3, ids)  # cancelled before it started: no response
        progress = [r for r in replies if r.get("method") == "notifications/progress"]
        self.assertTrue(progress)
        self.assertEqual({p["params"]["progressToken"] for p in progress}, {"p1"})
        self.assertEqual([p["params"]["progress"] for p in progress], sorted(p["params"]["progress"] for p in progress))

    def test_korean_idea_defaults_to_korean_storefront(self):
        replies, _ = self._session([self._call(1, {"idea": "프리랜서 경비 정리", "keywords": ["경비 정리"]})])
        self.assertEqual(replies[0]["result"]["structuredContent"]["input"]["lang"], "ko")

    def test_survives_a_non_utf8_locale(self):
        replies, _ = self._session(
            [self._call(1, {"idea": "프리랜서 경비 정리", "keywords": ["경비 정리"]}), {"jsonrpc": "2.0", "id": 2, "method": "ping"}],
            {"PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0"},
        )
        by_id = self._by_id(replies)
        self.assertEqual(by_id[1]["result"]["structuredContent"]["input"]["idea"], "프리랜서 경비 정리")
        self.assertEqual(by_id[2]["result"], {})


class McpServerThreadTests(unittest.TestCase):
    """The server in-process with a controllable build_report, so timing is synchronized, not slept."""

    def setUp(self):
        import threading
        import mcp_server

        self.mcp = mcp_server
        self.threading = threading
        self.out = []
        self.written = threading.Condition()
        self.started = threading.Event()
        self.release = threading.Event()

        def write(payload):
            with self.written:
                self.out.append(payload)
                self.written.notify_all()

        def build_report(idea, keywords, progress=None, sleep=None, **kwargs):
            self.started.set()
            self.release.wait(5)
            progress("GitHub \"%s\": ok" % keywords[0])  # a cancelled run stops here
            return fake_report(idea, keywords)

        patches = [
            mock.patch.object(mcp_server, "_write", write),
            mock.patch.object(mcp_server, "log", lambda message: None),
            mock.patch.object(check, "build_report", build_report),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.server = mcp_server.Server()

    def _send(self, message):
        self.server.feed(json.dumps(message))

    def _wait_for(self, predicate):
        with self.written:
            self.assertTrue(self.written.wait_for(lambda: predicate(self.out), 5), self.out)

    def _ids(self):
        ids = []
        for payload in self.out:
            for reply in payload if isinstance(payload, list) else [payload]:
                if "id" in reply:
                    ids.append(reply["id"])
        return ids

    def _call(self, request_id):
        return {"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
                "params": {"name": "check_idea", "arguments": {"keywords": ["menu planner"]}}}

    def test_cancel_reaches_a_running_check_and_ping_does_not_wait(self):
        self._send(self._call(1))
        self.assertTrue(self.started.wait(5))  # the check is running on the worker
        self._send({"jsonrpc": "2.0", "id": 2, "method": "ping"})
        self._wait_for(lambda out: any(r.get("id") == 2 for r in out if isinstance(r, dict)))
        self._send({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1}})
        self.release.set()
        self.server.close()
        self.assertEqual(self._ids(), [2])  # the running check was cancelled: no response

    def test_a_leading_byte_order_mark_is_ignored(self):
        self.server.feed("\ufeff" + json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"}))
        self.server.close()
        self.assertEqual(self._ids(), [7])
        self.assertNotIn("error", self.out[0])

    def test_malformed_cancel_is_ignored(self):
        self._send(self._call(1))
        self.assertTrue(self.started.wait(5))
        self._send({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": True}})
        self.release.set()
        self.server.close()
        self.assertEqual(self._ids(), [1])

    def test_batch_with_a_check_runs_on_the_worker(self):
        self._send(self._call(1))
        self.assertTrue(self.started.wait(5))
        self.server.feed(json.dumps([self._call(2), {"jsonrpc": "2.0", "id": 3, "method": "ping"}]))
        self._send({"jsonrpc": "2.0", "id": 4, "method": "ping"})
        self._wait_for(lambda out: any(isinstance(r, dict) and r.get("id") == 4 for r in out))
        self.release.set()
        self.server.close()
        self.assertEqual(self._ids(), [4, 1, 2, 3])
        self.assertIsInstance(self.out[-1], list)


class GameAppTests(unittest.TestCase):
    def _itunes(self, keyword, timeout=None, country="us", limit=20):
        game = ios_item(name="Cafeland - Restaurant Cooking", ratings=37728)
        game["genre"] = "Games"
        tool = ios_item(name="Cafe Inventory Pro", ratings=4)
        return ok_query("itunes", keyword, 2, [game, tool], country=country)

    def test_games_do_not_count_for_an_app_idea(self):
        with FakeProviders(itunes=self._itunes):
            report = check.build_report("cafe inventory app", ["cafe inventory"], lang="en", timeout=5)
        items = report["sources"]["appstore"]["queries"][0]["items"]
        self.assertEqual([i["relevance"] for i in items][0], "unrelated")
        self.assertIn("game", items[0]["relevance_reason"])
        self.assertNotEqual(report["facts"]["ios_max_ratings"], 37728)

    def test_a_cafe_s_own_app_is_not_an_inventory_tool(self):
        label = lambda name, phrase, text="Food & Drink": check.classify_relevance(name, text, phrase, phrase)[0]
        self.assertEqual(label("La La Land Cafe", "cafe inventory"), "unrelated")
        self.assertEqual(label("Stock Count: inventory", "cafe inventory"), "adjacent")
        self.assertEqual(label("Inventory Tracker", "inventory management", "Business"), "adjacent")
        self.assertEqual(label("Receipt Scanner", "receipt tracker", "Finance"), "adjacent")
        self.assertEqual(label("재고 알리미", "재고 관리", "Business"), "adjacent")
        self.assertEqual(label("네이버 카페", "카페 재고", "Social Networking"), "unrelated")

    def test_a_game_filed_under_another_genre_is_caught_by_its_name(self):
        def itunes(keyword, timeout=None, country="us", limit=20):
            game = ios_item(name="Super Panda Cafe- Cooking Game", ratings=204)
            game["genre"] = "Education"
            return ok_query("itunes", keyword, 1, [game], country=country)
        with FakeProviders(itunes=itunes):
            report = check.build_report("cafe inventory app", ["cafe inventory"], lang="en", timeout=5)
        item = report["sources"]["appstore"]["queries"][0]["items"][0]
        self.assertEqual(item["relevance"], "unrelated")
        self.assertIn("in its name", item["relevance_reason"])

    def test_an_exact_match_named_game_is_not_a_game(self):
        def itunes(keyword, timeout=None, country="us", limit=20):
            item = ios_item(name="Game Plan Daily Planner", ratings=12000)
            item.update(genre="Productivity", description="Daily planner for tasks and appointments")
            return ok_query("itunes", keyword, 1, [item], country=country)
        with FakeProviders(itunes=itunes):
            report = check.build_report("daily planner", ["daily planner"], lang="en", timeout=5)
        self.assertEqual(report["sources"]["appstore"]["queries"][0]["items"][0]["relevance"], "direct")
        self.assertEqual(report["facts"]["ios_max_ratings"], 12000)

    def test_game_as_a_modifier_does_not_make_a_game(self):
        for name in ("Super Panda Cafe- Cooking Game", "Cafe Games", "카페 게임: 타이쿤", "My Cafe (Gaming)",
                     "Inventory Game. Cafe", "Inventory Game! Cafe", "재고 미니게임~카페", "Inventory Game 🎮 Cafe",
                     "Cafe Game Simulator", "Cooking Games for Kids", "Cafe Game 2"):
            self.assertTrue(check._named_game(name), name)
        for name in ("Game Plan Planner", "Gameday Tracker", "게임 플래너", "Endgame: Daily Planner",
                     "Game Day Tracker & Planner", "Games & Puzzles Planner", None, "",
                     "Scorekeeper for Board Games", "Board Games’ Scorekeeper", "Game 7.0 Stats"):
            self.assertFalse(check._named_game(name), name)

        def itunes(keyword, timeout=None, country="us", limit=20):
            item = ios_item(name="Game Plan Planner", ratings=12000)
            item.update(genre="Productivity", description="Plan your week")
            return ok_query("itunes", keyword, 1, [item], country=country)
        with FakeProviders(itunes=itunes):
            report = check.build_report("daily planner", ["daily planner"], lang="en", timeout=5)
        self.assertNotEqual(report["sources"]["appstore"]["queries"][0]["items"][0]["relevance"], "unrelated")

    def test_an_exact_match_is_dropped_only_by_its_genre(self):
        def itunes(keyword, timeout=None, country="us", limit=20):
            tool = ios_item(name="Scorekeeper for Board Games", ratings=12000)
            tool.update(genre="Productivity", description="Scorekeeper to record scores and rounds")
            curly = ios_item(name="Board Games’ Scorekeeper", ratings=500)
            curly.update(genre="Productivity", description="Scorekeeper to record scores")
            game = ios_item(name="Scorekeeper", ratings=30000)
            game.update(genre="Games", description="Scorekeeper")
            return ok_query("itunes", keyword, 3, [tool, curly, game], country=country)
        with FakeProviders(itunes=itunes):
            report = check.build_report("tabletop scorekeeper", ["scorekeeper"], lang="en", timeout=5)
        self.assertEqual([i["relevance"] for i in report["sources"]["appstore"]["queries"][0]["items"]], ["direct", "direct", "unrelated"])
        self.assertEqual(report["facts"]["ios_max_ratings"], 12000)

    def test_plural_function_words_and_particles_read_the_same(self):
        label = lambda name, phrase: check.classify_relevance(name, "", phrase, phrase)[0]
        self.assertEqual(label("Habit Streaks", "habit tracker"), label("Habit Streaks", "habit trackers"))
        self.assertEqual(label("네이버 카페", "카페의 재고"), "unrelated")

    def test_games_count_when_the_idea_is_a_game(self):
        with FakeProviders(itunes=self._itunes):
            report = check.build_report("cafe management game", ["cafe game"], lang="en", timeout=5)
        self.assertNotEqual(report["sources"]["appstore"]["queries"][0]["items"][0]["relevance"], "unrelated")


class KoreanBaselineTests(unittest.TestCase):
    """GitHub and HN barely index Korean, so the KR App Store decides; another phrase can dwarf the baseline."""

    def _itunes(self, ratings_by_keyword):
        def itunes(keyword, timeout=None, country="us", limit=20):
            query = ok_query("itunes", keyword, 1, [ios_item(name="%s 앱" % keyword, ratings=ratings_by_keyword.get(keyword, 0))])
            query["country"] = country
            return query
        return itunes

    def test_a_much_stronger_phrase_is_named_and_caps_confidence(self):
        with FakeProviders(itunes=self._itunes({"경비 정리": 334, "영수증 관리": 14245})):
            report = check.build_report("경비 정리, 영수증 관리", ["경비 정리", "영수증 관리"], lang="ko", timeout=5)
        self.assertEqual(report["baseline"]["keyword"], "경비 정리")  # explicit order is kept
        self.assertEqual(report["verdict"]["confidence"], "low")
        self.assertIn("영수증 관리", report["warnings"][0])
        self.assertIn("14,245", report["warnings"][0])
        self.assertEqual([q["keyword"] for q in report["sources"]["appstore"]["other_phrases"]], ["영수증 관리"])

    def test_similar_phrases_raise_no_warning_but_confidence_stays_below_high(self):
        with FakeProviders(itunes=self._itunes({"경비 정리": 3000, "영수증 관리": 5000})):
            report = check.build_report("경비 정리, 영수증 관리", ["경비 정리", "영수증 관리"], lang="ko", timeout=5)
        self.assertFalse(any("영수증 관리" in warning and "App Store" in warning for warning in report["warnings"]))
        self.assertNotEqual(report["verdict"]["confidence"], "high")

    def test_a_high_confidence_korean_call_is_capped(self):
        for ratings, expected in (({"경비 정리": 3000, "영수증 관리": 5000}, "medium"), ({"경비 정리": 334, "영수증 관리": 14245}, "low")):
            with FakeProviders(itunes=self._itunes(ratings)), mock.patch.object(check, "confidence_for", return_value="high"):
                report = check.build_report("경비 정리, 영수증 관리", ["경비 정리", "영수증 관리"], lang="ko", timeout=5)
            self.assertEqual(report["verdict"]["confidence"], expected, ratings)

    def test_zero_and_unknown_baselines(self):
        def query(keyword, ratings):
            return {"status": "ok", "country": "kr", "keyword": keyword,
                    "items": [{"ratings": n, "relevance": "direct"} for n in ratings]}
        alternatives = [query("영수증 관리", [14245])]
        self.assertEqual(check.stronger_app_phrase("경비 정리", [query("경비 정리", [])], alternatives)[1:], (14245, 0))
        self.assertIsNone(check.stronger_app_phrase("경비 정리", [query("경비 정리", [None])], alternatives))
        self.assertIsNone(check.stronger_app_phrase("경비 정리", [query("경비 정리", [5])], [query("영수증 관리", [None])]))

    def test_a_failed_comparison_search_is_reported(self):
        def itunes(keyword, timeout=None, country="us", limit=20):
            if keyword == "영수증 관리":
                return failed_query("rate_limited", "itunes", keyword, "HTTP 429")
            return self._itunes({"경비 정리": 334})(keyword, timeout, country, limit)
        with FakeProviders(itunes=itunes):
            report = check.build_report("경비 정리, 영수증 관리", ["경비 정리", "영수증 관리"], lang="ko", timeout=5)
        self.assertTrue(any("영수증 관리" in w and "rate_limited" in w for w in report["warnings"]), report["warnings"])

    def test_phrases_that_modify_the_baseline_are_not_compared(self):
        # "동네 카페" found Naver Cafe (715,204 ratings) and flagged a wrong category.
        with FakeProviders(itunes=self._itunes({"재고 관리": 180, "동네 카페": 715204, "카페 재고": 50000})):
            report = check.build_report("동네 카페 재고 관리 앱", ["재고 관리", "카페 재고", "동네 카페"], lang="ko", timeout=5)
        self.assertEqual(report["sources"]["appstore"]["other_phrases"], [])
        self.assertFalse(any("715,204" in w for w in report["warnings"]))

    def test_modifiers_are_read_from_the_noun_chain_not_the_raw_text(self):
        ratings = {"경비 정리": 334, "영수증 관리": 14245, "재고 관리": 180, "동네 카페": 715204, "카페 재고": 50000}
        cases = [
            ("영수증 관리 또는 경비 정리", ["경비 정리", "영수증 관리"], ["영수증 관리"]),  # an alternative, not a modifier
            ("동네 카페 재고를 관리하는 앱", None, []),  # particles and verb forms do not hide the chain
        ]
        for idea, keywords, expected in cases:
            keywords = keywords or check.extract_keywords(idea, 5)
            with FakeProviders(itunes=self._itunes(ratings)):
                report = check.build_report(idea, keywords, lang="ko", timeout=5)
            self.assertEqual([q["keyword"] for q in report["sources"]["appstore"]["other_phrases"]], expected, idea)

    def test_english_ideas_do_not_search_other_phrases(self):
        with FakeProviders():
            report = check.build_report("receipt tracker", ["receipt tracker", "expense app"], lang="en", timeout=5)
        self.assertEqual(report["sources"]["appstore"]["other_phrases"], [])


class McpSummaryTests(unittest.TestCase):
    def test_summary_keeps_the_row_behind_each_maximum(self):
        import mcp_server

        apps = [{"name": "app%d" % n, "url": "https://apps.apple.com/app/id%d" % n, "ratings": r, "relevance": "direct"}
                for n, r in enumerate([1, 2, 3, 987654])]
        report = fake_report("menu planner", ["menu planner"])
        report["sources"]["appstore"]["queries"][0]["items"] = apps
        summary = mcp_server.summarize(report)
        urls = [item["url"] for item in summary["sources"]["appstore"]["queries"][0]["items"]]
        self.assertIn("https://apps.apple.com/app/id3", urls)
        self.assertIn("https://apps.apple.com/app/id3", mcp_server.summary_text(report))
        self.assertIn("record", summary["manual_checks"][0])

    def test_cache_hits_are_counted_per_check(self):
        import mcp_server

        plan = mcp_server.parse_arguments({"keywords": ["menu planner"]})
        check.CACHE["hits"] = 3  # left over from an earlier check in the session
        with FakeProviders():
            result = mcp_server.run_check(plan, say=lambda message: None)
        self.assertEqual(result["structuredContent"]["input"]["cache_hits"], 0)

    def test_notes_name_mcp_arguments_not_cli_flags(self):
        import mcp_server

        def github(keyword, *args, **kwargs):
            query = failed_query("rate_limited", "github", keyword, "HTTP 403 rate limited")
            query["retry_wait"] = 600
            return query

        plan = mcp_server.parse_arguments({"idea": "receipt tracker for freelancers", "detail": "full"})
        with FakeProviders(github=github):
            result = mcp_server.run_check(plan, say=lambda message: None)
        report = result["structuredContent"]
        notes = report["warnings"] + report["limits"] + [report["input"]["dev_reason"], result["content"][0]["text"]]
        self.assertTrue(any("GITHUB_TOKEN" in note for note in notes))  # the rate-limit advice is there
        for note in notes:
            self.assertNotRegex(note, r"--[a-z]", note)

    def test_wording_leaves_user_text_and_urls_alone(self):
        import mcp_server

        self.assertEqual(mcp_server.mcp_wording("a--b https://x.test/a--b --limit"), "a--b https://x.test/a--b limit")

    def test_huge_integers_are_input_errors(self):
        import mcp_server

        for value in (10 ** 400, 1e309, float("nan")):
            with self.assertRaises(check.InputError):
                mcp_server.parse_arguments({"idea": "menu planner", "timeout": value})


# ---------------------------------------------------------------------------
# Packaging guarantees
# ---------------------------------------------------------------------------


class CompatibilityTests(unittest.TestCase):
    def test_script_is_valid_python39_syntax(self):
        import ast

        for name in ("check.py", "mcp_server.py"):
            path = os.path.join(ROOT, "scripts", name)
            with open(path, encoding="utf-8") as handle:
                source = handle.read()
            ast.parse(source, filename=path, feature_version=(3, 9))

    def test_no_third_party_imports(self):  # check.py and mcp_server.py
        import ast

        modules = set()
        nodes = []
        for name in ("check.py", "mcp_server.py"):
            with open(os.path.join(ROOT, "scripts", name), encoding="utf-8") as handle:
                nodes.extend(ast.walk(ast.parse(handle.read())))
        for node in nodes:
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
        allowed = {
            "__future__", "argparse", "http", "json", "math", "os", "re", "socket", "sys",
            "time", "unicodedata", "urllib", "datetime", "hashlib", "check",
            "atexit", "queue", "shutil", "tempfile", "threading",
        }
        self.assertEqual(modules - allowed, set())

    def test_version_is_exposed(self):
        self.assertTrue(check.__version__.count(".") == 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
