#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Evals for idea-reality-check: does it read real ideas correctly?

Offline (default, deterministic, no network):
    python3 evals/run_evals.py
checks keyword extraction (first phrase, required phrases, phrases glued
across a gap or a mangled Korean particle), developer-tool detection, and the
fit label (direct / adjacent / unrelated / unverified) of real returned rows.

Live (hits the free APIs; ~3 GitHub searches per case):
    GITHUB_TOKEN=... python3 evals/run_evals.py --live
also checks that the baseline query is one of the extracted phrases and that
the tier falls inside the band the case allows. Without GITHUB_TOKEN the runner
paces itself to stay under GitHub's 10 searches/minute (6 s per case with a
token, which allows 30).

Exit 0 when every check passes, 1 otherwise.
"""

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import check  # noqa: E402


def offline_failures(case):
    failures = []
    keywords = check.extract_keywords(case["idea"], check.MAX_KEYWORDS_CAP)
    if not keywords or keywords[0] != case["first"]:
        failures.append("first keyword %r, expected %r" % (keywords[:1], case["first"]))
    for phrase in case.get("must_include", []):
        if phrase not in keywords:
            failures.append("missing %r" % phrase)
    for phrase in case.get("must_not_include", []):
        if phrase in keywords:
            failures.append("mangled or glued keyword present: %r" % phrase)
    if "dev" in case:
        dev, _ = check.detect_dev_mode(case["idea"], keywords)
        if dev != case["dev"]:
            failures.append("dev mode %s, expected %s" % (dev, case["dev"]))
    return keywords, failures


def live_failures(case, timeout):
    keywords = check.extract_keywords(case["idea"], check.DEFAULT_MAX_KEYWORDS)
    report = check.build_report(case["idea"], keywords, lang=case.get("lang", "en"), timeout=timeout)
    verdict = report["verdict"]
    failures = []
    if not verdict["sources_ok"]:
        failures.append("no source answered")
    if report["baseline"]["keyword"] not in keywords:
        failures.append("baseline %r is not an extracted keyword" % report["baseline"]["keyword"])
    if " " not in report["baseline"]["keyword"]:
        failures.append("baseline %r is a single word" % report["baseline"]["keyword"])
    tier = verdict["saturation_tier"]
    if tier != "UNKNOWN" and tier not in case.get("tier_any", [tier]):
        failures.append("tier %s outside %s" % (tier, "/".join(case["tier_any"])))
    summary = "%s sat=%s real=%s conf=%s base=%r failed=%s" % (
        tier,
        verdict["saturation_score"],
        verdict["reality_signal"],
        verdict["confidence"],
        report["baseline"]["keyword"],
        ",".join(verdict["sources_failed"]) or "-",
    )
    return summary, failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--live", action="store_true", help="also run each case against the live APIs")
    parser.add_argument("--only", help="comma-separated case ids")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args(argv)

    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as handle:
        data = json.load(handle)
    cases = data["cases"]
    relevance = data.get("relevance_cases", [])
    if args.only:
        wanted = set(args.only.split(","))
        cases = [case for case in cases if case["id"] in wanted]

    failed = 0
    # ~3 GitHub searches per case: 30/min with a token, 10/min without.
    pause = 6.0 if os.environ.get("GITHUB_TOKEN") else 20.0
    for index, case in enumerate(cases):
        keywords, failures = offline_failures(case)
        line = "%-18s %s" % (case["id"], ", ".join(keywords))
        if args.live:
            if index and pause:
                time.sleep(pause)
            summary, live = live_failures(case, args.timeout)
            failures += live
            line += "\n%-18s %s" % ("", summary)
        status = "PASS" if not failures else "FAIL"
        failed += bool(failures)
        print("%s %s" % (status, line))
        for failure in failures:
            print("     - " + failure)
    print("\n%d/%d cases passed%s" % (len(cases) - failed, len(cases), " (live)" if args.live else " (offline)"))

    wrong = relevance_failures(relevance if not args.only else [])
    for line in wrong:
        print("FAIL relevance " + line)
    print("%d/%d relevance rows judged as expected" % (len(relevance if not args.only else []) - len(wrong), len(relevance if not args.only else [])))
    return 1 if failed or wrong else 0


def relevance_failures(rows):
    failures = []
    for row in rows:
        label, reason = check.classify_relevance(row["name"], row["text"], row["query"], row["idea"])
        if label != row["expect"]:
            failures.append("%r for %r: %s (%s), expected %s" % (row["name"], row["query"], label, reason, row["expect"]))
    return failures


if __name__ == "__main__":
    sys.exit(main())
