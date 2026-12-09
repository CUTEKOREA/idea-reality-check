"""Imported by the MCP subprocess test: replaces urlopen with canned answers.

Nothing leaves the machine; any URL not listed here fails the test loudly.
"""

import io
import json
import os
import time
import urllib.request
from email.message import Message

ANSWERS = {
    "api.github.com": {"total_count": 120, "incomplete_results": False, "items": [
        {"full_name": "a/menu-planner", "html_url": "https://github.com/a/menu-planner", "stargazers_count": 340,
         "forks_count": 4, "pushed_at": "2026-11-01T00:00:00Z", "description": "Weekly menu planner for couples", "archived": False},
    ]},
    "hn.algolia.com": {"nbHits": 3, "exhaustiveNbHits": True, "hits": [
        {"objectID": "7", "title": "Show HN: A menu planner", "points": 40, "num_comments": 12, "created_at": "2026-01-01T00:00:00Z"},
    ]},
    "itunes.apple.com": {"resultCount": 1, "results": [
        {"trackName": "Menu Planner Duo", "averageUserRating": 4.6, "userRatingCount": 2100, "price": 0.0,
         "formattedPrice": "Free", "trackViewUrl": "https://apps.apple.com/app/id9", "primaryGenreName": "Food & Drink",
         "description": "Plan meals together."},
    ]},
}


class _Response(io.BytesIO):
    def __init__(self, payload):
        io.BytesIO.__init__(self, json.dumps(payload).encode("utf-8"))
        self.headers = Message()
        self.headers["Content-Type"] = "application/json; charset=utf-8"

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


DELAY = float(os.environ.get("MCP_FAKE_DELAY", "0"))  # seconds per request, to test a slow run


def _urlopen(request, timeout=None):
    url = request.full_url
    if DELAY:
        time.sleep(DELAY)
    for host, payload in ANSWERS.items():
        if host in url:
            return _Response(payload)
    raise AssertionError("unexpected URL in MCP test: " + url)


urllib.request.urlopen = _urlopen
