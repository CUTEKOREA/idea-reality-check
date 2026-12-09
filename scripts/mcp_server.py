#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""idea-reality-check as an MCP server (stdio, standard library only).

A thin wrapper: every answer comes from check.py's own functions
(prepare_inputs, build_report, render_text). Nothing is scored here.

Transport: newline-delimited JSON-RPC 2.0 on stdin/stdout, always UTF-8.
stdout carries protocol messages only; logs go to stderr.
Lifecycle: initialize -> notifications/initialized -> tools/list, tools/call
(the handshake of MCP revisions 2024-11-05 through 2025-11-25).

One worker thread runs checks in arrival order, so ping and
notifications/cancelled are answered while a check is running. A request
that carries params._meta.progressToken gets notifications/progress.
Answers are cached in memory-backed temp files for 15 minutes per session.

Run:
    python3 scripts/mcp_server.py
"""

import atexit
import json
import math
import os
import queue
import re
import shutil
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check  # noqa: E402

# Newest first; an unknown requested version is answered with the newest.
SUPPORTED_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603

MAX_IDEA_CHARS = 1000
MAX_KEYWORD_CHARS = 120
MAX_TIMEOUT = 60.0
MAX_DEADLINE = 600.0
SUMMARY_ROWS = 3
SUMMARY_ITEM_KEYS = (
    "name", "title", "url", "hn_url", "stars", "points", "comments", "rating", "ratings",
    "price", "price_text", "pushed_at", "updated_at", "created_at", "relevance",
)
SUMMARY_QUERY_KEYS = ("keyword", "status", "total", "count_is_approximate", "country", "error", "search_url")

TOOL = {
    "name": "check_idea",
    "title": "Idea reality check",
    "description": (
        "Search GitHub, Hacker News, the App Store (US or KR) and npm for a product idea and "
        "return a saturation verdict with competitors' URLs. Numbers come only from the APIs; "
        "failed sources are marked, never filled in. By default structuredContent is a summary "
        "(verdict, scores, warnings, top 3 relevant rows per query); pass detail=\"full\" for "
        "every row, the same report as `check.py --json`. A Korean idea searches the KR App Store "
        "unless lang is given; for Korean ideas also pass keywords that name the category as it is "
        "sold (e.g. [\"영수증 관리\", \"가계부\"]), because GitHub and Hacker News barely index Korean. Usually 5-30 seconds; up to about 2 minutes when a source times "
        "out or GitHub's rate limit (10 searches/minute without a token) needs a wait."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "idea": {"type": "string", "maxLength": MAX_IDEA_CHARS, "description": "The idea in one line, e.g. \"menu planner for couples\"."},
            "keywords": {
                "type": "array",
                "items": {"type": "string", "maxLength": MAX_KEYWORD_CHARS},
                "description": "Explicit search phrases (up to 5) instead of automatic extraction; the first is the baseline the verdict is scored on.",
            },
            "lang": {"type": "string", "enum": ["en", "ko", "both"], "description": "Report language and App Store storefront (US, KR, or both). Default: ko if the idea or keywords contain Korean, else en."},
            "detail": {"type": "string", "enum": ["summary", "full"], "default": "summary", "description": "summary: top rows only (a few thousand tokens). full: every row and field."},
            "timeout": {"type": "number", "exclusiveMinimum": 0, "maximum": MAX_TIMEOUT, "default": check.DEFAULT_TIMEOUT, "description": "Per-request timeout in seconds."},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": check.DEFAULT_LIMIT, "description": "Rows kept per GitHub and npm query (Hacker News and the App Store always fetch 20 to score)."},
            "max_keywords": {"type": "integer", "minimum": 1, "maximum": check.MAX_KEYWORDS_CAP, "default": check.DEFAULT_MAX_KEYWORDS, "description": "How many extracted keywords to search."},
            "dev": {"type": "boolean", "description": "Force (true) or skip (false) npm/PyPI name checks; omit to auto-detect."},
            "deadline": {"type": "number", "exclusiveMinimum": 0, "maximum": MAX_DEADLINE, "description": "Total seconds for the run; later requests are skipped and the report is partial."},
        },
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": True},
}

_write_lock = threading.Lock()


def log(message):
    sys.stderr.write("[idea-reality-check mcp] %s\n" % message)
    sys.stderr.flush()


class RpcError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


class Cancelled(Exception):
    """The client sent notifications/cancelled for the running request."""


def _write(payload):
    try:
        line = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    except ValueError:  # NaN/Infinity would make the line invalid JSON for strict parsers
        line = json.dumps({"jsonrpc": "2.0", "id": payload.get("id") if isinstance(payload, dict) else None, "error": {
            "code": INTERNAL_ERROR, "message": "internal error: result contained a non-finite number"}})
    with _write_lock:
        sys.stdout.write(line + "\n")
        sys.stdout.flush()


# check.py speaks in CLI flags (--limit, --cache-dir); MCP clients know argument names.
CLI_FLAG = re.compile(
    r"(?<![\w/-])--(keywords|lang|limit|max-keywords|timeout|deadline|cache-dir|dev|no-dev|json|pretty)\b(?![-/])"
)
MCP_WORDING = (
    ("or wait a minute and re-run with --cache-dir so answers that already worked are not fetched again",
     "or wait a minute and call again; answers that already worked are cached for this session"),
    ("1분 뒤 --cache-dir를 붙여 다시 실행하면 이미 받은 응답은 다시 가져오지 않습니다",
     "1분 뒤 다시 호출하면 이미 받은 응답은 이 세션의 캐시에서 씁니다"),
    ("the --cache-dir cache", "the session cache"),
    ("--cache-dir 캐시", "세션 캐시"),
    ("--dev/--no-dev", "the dev argument"),
    ("use --dev to force a package check", "set dev=true to force a package check"),
    ("--json", 'detail="full"'),
)


def mcp_wording(text):
    for cli, mcp in MCP_WORDING:
        text = text.replace(cli, mcp)
    # Only check.py's own flags, standing alone: an idea like "a--b" or a URL keeps its dashes.
    return CLI_FLAG.sub(lambda match: match.group(1).replace("-", "_"), text)


def _mcp_message(exc):
    return mcp_wording(str(exc))


def mcp_report(report):
    """The report with its notes in MCP terms; scores and rows untouched."""
    out = dict(report)
    out["warnings"] = [mcp_wording(text) for text in report.get("warnings") or []]
    out["limits"] = [mcp_wording(text) for text in report.get("limits") or []]
    out["input"] = dict(report["input"], dev_reason=mcp_wording(report["input"].get("dev_reason") or ""))
    out["verdict"] = dict(report["verdict"], summary=mcp_wording(report["verdict"].get("summary") or ""))
    return out


def _number(arguments, key, default, kind, maximum=None):
    value = arguments.get(key)
    if value is None:
        return default
    try:
        finite = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    except OverflowError:  # a JSON integer too large for a float
        finite = False
    if not finite:
        raise check.InputError("%s must be a finite %s" % (key, "whole number" if kind is int else "number"))
    if kind is int and value != int(value):
        raise check.InputError("%s must be a whole number" % key)
    if maximum is not None and value > maximum:
        raise check.InputError("%s must be at most %g" % (key, maximum))
    return kind(value)


def parse_arguments(arguments):
    """Validate tools/call arguments; returns the plan or raises check.InputError."""
    keywords = arguments.get("keywords")
    if keywords is not None and not (
        isinstance(keywords, str) or (isinstance(keywords, list) and all(isinstance(k, str) for k in keywords))
    ):
        raise check.InputError("keywords must be a list of strings")
    if isinstance(keywords, list) and any(len(k) > MAX_KEYWORD_CHARS for k in keywords):
        raise check.InputError("each keyword must be at most %d characters" % MAX_KEYWORD_CHARS)
    idea = arguments.get("idea")
    if idea is not None and not isinstance(idea, str):
        raise check.InputError("idea must be a string")
    idea = (idea or "").strip()
    if len(idea) > MAX_IDEA_CHARS:
        raise check.InputError("idea is %d characters; describe it in one line (at most %d)" % (len(idea), MAX_IDEA_CHARS))
    if not idea and not keywords:
        raise check.InputError('give "idea" (one line) or "keywords" (a list of search phrases)')
    lang = arguments.get("lang")
    if lang is None:
        text = idea + " " + (keywords if isinstance(keywords, str) else " ".join(keywords or []))
        lang = "ko" if check.is_korean(text) else "en"
    if lang not in ("en", "ko", "both"):
        raise check.InputError("lang must be en, ko, or both")
    detail = arguments.get("detail", "summary")
    if detail not in ("summary", "full"):
        raise check.InputError("detail must be summary or full")
    dev = arguments.get("dev")
    if dev is not None and not isinstance(dev, bool):
        raise check.InputError("dev must be true or false")
    timeout = _number(arguments, "timeout", check.DEFAULT_TIMEOUT, float, MAX_TIMEOUT)
    limit = _number(arguments, "limit", check.DEFAULT_LIMIT, int)
    max_keywords = _number(arguments, "max_keywords", check.DEFAULT_MAX_KEYWORDS, int)
    if not 1 <= max_keywords <= check.MAX_KEYWORDS_CAP:
        raise check.InputError("max_keywords must be between 1 and %d" % check.MAX_KEYWORDS_CAP)
    deadline = _number(arguments, "deadline", None, float, MAX_DEADLINE)
    idea, keywords = check.prepare_inputs(idea, keywords, max_keywords, timeout, limit, deadline, note=log)
    return {"idea": idea, "keywords": keywords, "lang": lang, "detail": detail, "dev": dev,
            "timeout": timeout, "limit": limit, "deadline": deadline}


def top_rows(items, limit=SUMMARY_ROWS):
    """First `limit` relevant rows, plus the row holding each maximum the scores quote."""
    relevant = [item for item in items if item.get("relevance") != "unrelated"]
    kept = relevant[:limit]
    for metric in ("stars", "ratings", "points"):
        scored = [item for item in relevant if isinstance(item.get(metric), (int, float))]
        if scored:
            best = max(scored, key=lambda item: item[metric])
            if all(best is not item for item in kept):
                kept.append(best)
    return kept


def summarize(report):
    """The report minus bulk: top relevant rows per query, manual checks as links."""
    out = {key: value for key, value in report.items() if key not in ("sources", "manual_checks")}
    out["detail"] = "summary"
    sources = {}
    for name, block in report["sources"].items():
        if not (isinstance(block, dict) and "queries" in block):
            sources[name] = block
            continue
        sources[name] = {"status": block.get("status"), "queries": _summarize_queries(block.get("queries") or [])}
        if block.get("other_phrases"):
            sources[name]["other_phrases"] = _summarize_queries(block["other_phrases"])
    out["sources"] = sources
    out["manual_checks"] = [
        {key: site[key] for key in ("site", "url", "web_search", "record", "status") if key in site}
        for site in report.get("manual_checks") or []
    ]
    return out


def _summarize_queries(queries_in):
    queries = []
    for query in queries_in:
        entry = {key: query[key] for key in SUMMARY_QUERY_KEYS if query.get(key) is not None}
        items = query.get("items") or []
        entry["items"] = [
            {key: item[key] for key in SUMMARY_ITEM_KEYS if item.get(key) is not None}
            for item in top_rows(items)
        ]
        if len(items) > len(entry["items"]):
            entry["rows_not_shown"] = len(items) - len(entry["items"])
        queries.append(entry)
    return queries


def summary_text(report):
    """check.render_text plus the App Store and HN rows it leaves out, without CLI flags."""
    lines = check.render_text(report).rstrip("\n").split("\n")
    if lines and lines[-1].startswith("Full evidence report"):
        lines.pop()
    primary = report["baseline"]["keyword"]
    extra = []
    for name, label, fmt in (
        ("appstore", "App Store", lambda i: "%s (%s ratings)" % (i.get("name"), check._fmt_int(i.get("ratings")))),
        ("hackernews", "Hacker News", lambda i: "%s (%s points)" % (i.get("title"), check._fmt_int(i.get("points")))),
    ):
        queries = report["sources"][name]["queries"]
        query = (queries[0] if queries else None) if name == "appstore" else check._find_query(queries, primary)
        rows = top_rows((query or {}).get("items") or [])
        if rows:
            extra.append("%s top:" % label)
            extra.extend("  - %s  %s" % (fmt(i), i.get("url")) for i in rows)
    if extra:
        while lines and not lines[-1]:
            lines.pop()
        lines += [""] + extra
    if not report["verdict"]["sources_ok"]:
        lines += ["", "No source answered: this is not a verdict. Retry in a minute."]
    lines += ["", 'Every row: call again with detail="full". Manual checks (Product Hunt and others): see manual_checks.']
    return mcp_wording("\n".join(lines) + "\n")


def run_check(plan, say=None, sleep=None):
    """Run one validated check; returns an MCP CallToolResult."""
    check.CACHE["hits"] = 0  # cache_hits and the cache warning are per report, not per session
    report = check.build_report(
        plan["idea"], plan["keywords"], lang=plan["lang"], timeout=plan["timeout"], limit=plan["limit"],
        dev=plan["dev"], progress=say or log, deadline=plan["deadline"], sleep=sleep,
    )
    report = mcp_report(report)
    return {
        "content": [{"type": "text", "text": summary_text(report)}],
        "structuredContent": report if plan["detail"] == "full" else summarize(report),
        "isError": False,
    }


def tool_error(message):
    # Input problems are tool execution errors, so the model can fix and retry.
    return {"content": [{"type": "text", "text": "error: %s" % message}], "isError": True}


def _valid_id(value):
    return isinstance(value, str) or (isinstance(value, int) and not isinstance(value, bool))


class Server:
    def __init__(self):
        self.state = {"initialized": False, "version": None}
        self.jobs = queue.Queue()
        self.pending = {}  # request id -> threading.Event (set = cancelled)
        self.worker = threading.Thread(target=self._work, daemon=True)
        self.worker.start()

    # -- worker ---------------------------------------------------------------
    def _work(self):
        while True:
            job = self.jobs.get()
            if job is None:
                return
            request_id, plan, token, cancelled = job
            try:
                if cancelled.is_set():
                    continue  # cancelled while queued: no response, per the spec
                if plan is None:  # a JSON-RPC batch, run here so checks stay one at a time
                    replies = [reply for reply in (self.respond(item, defer=False) for item in request_id) if reply is not None]
                    if replies:
                        _write(replies)
                    continue
                result = run_check(plan, self._progress(token, cancelled), self._sleeper(cancelled))
                _write({"jsonrpc": "2.0", "id": request_id, "result": result})
            except Cancelled:
                log("request %r cancelled" % (request_id,))
            except Exception as exc:  # defensive: one bad call must not end the session
                log("internal error: %r" % exc)
                _write({"jsonrpc": "2.0", "id": request_id, "error": {"code": INTERNAL_ERROR, "message": "internal error: %s" % exc}})
            finally:
                if plan is not None:
                    self.pending.pop(request_id, None)

    def _progress(self, token, cancelled):
        count = [0]

        def say(message):
            log(message)
            if cancelled.is_set():
                raise Cancelled()
            if token is not None:
                count[0] += 1
                _write({"jsonrpc": "2.0", "method": "notifications/progress",
                        "params": {"progressToken": token, "progress": count[0], "message": message}})
        return say

    @staticmethod
    def _sleeper(cancelled):
        def sleep(seconds):
            if cancelled.wait(seconds):
                raise Cancelled()
        return sleep

    # -- dispatch -------------------------------------------------------------
    def handle(self, message, defer=True):
        """Return a response dict, or None (notification, or a call queued for the worker)."""
        if not isinstance(message, dict):
            raise RpcError(INVALID_REQUEST, "not a JSON-RPC 2.0 request")
        has_id = "id" in message
        if message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            raise RpcError(INVALID_REQUEST, "not a JSON-RPC 2.0 request")
        if has_id and not _valid_id(message["id"]):
            raise RpcError(INVALID_REQUEST, "id must be a string or an integer")
        method = message["method"]
        params = message.get("params")
        if params is None:
            params = {}
        if not isinstance(params, dict):
            if not has_id:
                return None
            raise RpcError(INVALID_PARAMS, "params must be an object")

        if not has_id:
            if method == "notifications/initialized":
                self.state["initialized"] = True
            elif method == "notifications/cancelled" and _valid_id(params.get("requestId")):
                # True == 1 as a dict key; _valid_id keeps a boolean from cancelling request 1.
                event = self.pending.get(params.get("requestId"))
                if event is not None:
                    event.set()
            return None  # notifications never get a reply, known or not

        if method == "initialize":
            requested = params.get("protocolVersion")
            if not isinstance(requested, str):
                raise RpcError(INVALID_PARAMS, "initialize needs params.protocolVersion")
            version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
            self.state["version"] = version
            return {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "idea-reality-check", "title": "Idea Reality Check", "version": check.__version__},
                "instructions": (
                    "Call check_idea before judging whether a product idea already exists. Quote only numbers "
                    "and URLs from its result; treat rows with relevance 'unrelated' as non-competitors."
                ),
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": [TOOL]}
        if method == "tools/call":
            name = params.get("name")
            if not isinstance(name, str):
                raise RpcError(INVALID_PARAMS, "tools/call needs params.name")
            if name != TOOL["name"]:
                raise RpcError(INVALID_PARAMS, "unknown tool: %s" % name)
            arguments = params.get("arguments", {})
            if arguments is None:
                arguments = {}
            if not isinstance(arguments, dict):
                raise RpcError(INVALID_PARAMS, "params.arguments must be an object")
            try:
                plan = parse_arguments(arguments)
            except check.InputError as exc:
                return tool_error(_mcp_message(exc))
            meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
            token = meta.get("progressToken")
            token = token if _valid_id(token) else None
            if not defer:
                # Inside a JSON-RPC batch (2025-03-26), already on the worker thread.
                # shortcut: such a call cannot be cancelled; batches are rare and removed after 2025-03-26.
                return run_check(plan)
            cancelled = threading.Event()
            self.pending[message["id"]] = cancelled
            self.jobs.put((message["id"], plan, token, cancelled))
            return None
        raise RpcError(METHOD_NOT_FOUND, "method not found: %s" % method)

    def respond(self, message, defer=True):
        """One message in, one response dict (or None) out; never raises."""
        request_id = message.get("id") if isinstance(message, dict) and _valid_id(message.get("id")) else None
        is_notification = (
            isinstance(message, dict) and "id" not in message
            and message.get("jsonrpc") == "2.0" and isinstance(message.get("method"), str)
        )
        try:
            result = self.handle(message, defer)
        except RpcError as exc:
            if is_notification:
                return None
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": exc.code, "message": exc.message}}
        except Exception as exc:  # defensive: one bad call must not end the session
            log("internal error: %r" % exc)
            if is_notification:
                return None
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": INTERNAL_ERROR, "message": "internal error: %s" % exc}}
        if result is None:
            return None
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    def feed(self, line):
        line = line.strip().lstrip("\ufeff")  # PowerShell pipes start with a UTF-8 BOM
        if not line:
            return
        try:
            message = json.loads(line)
        except ValueError as exc:
            _write({"jsonrpc": "2.0", "id": None, "error": {"code": PARSE_ERROR, "message": "parse error: %s" % exc}})
            return
        if isinstance(message, list):
            if not message:
                _write({"jsonrpc": "2.0", "id": None, "error": {"code": INVALID_REQUEST, "message": "empty batch"}})
                return
            if any(isinstance(item, dict) and item.get("method") == "tools/call" for item in message):
                # A batch with a check waits its turn on the worker; the reader stays free for ping.
                self.jobs.put((message, None, None, threading.Event()))
                return
            replies = [reply for reply in (self.respond(item, defer=False) for item in message) if reply is not None]
            if replies:
                _write(replies)
            return
        reply = self.respond(message)
        if reply is not None:
            _write(reply)

    def close(self):
        self.jobs.put(None)
        self.worker.join()


def _utf8_stdio():
    # Clients send UTF-8; Windows pipes default to the locale code page (cp949 on Korean Windows).
    for stream, options in ((sys.stdin, {"encoding": "utf-8", "errors": "replace"}),
                            (sys.stdout, {"encoding": "utf-8", "newline": "\n"})):
        try:
            stream.reconfigure(**options)
        except (AttributeError, ValueError):
            pass


def _session_cache():
    if check.CACHE["dir"] is None:
        folder = tempfile.mkdtemp(prefix="idea-reality-check-mcp-")
        check.CACHE["dir"] = folder
        atexit.register(shutil.rmtree, folder, True)


def serve(stdin=None):
    if stdin is None:
        _utf8_stdio()
        stdin = sys.stdin
    _session_cache()
    server = Server()
    log("ready (protocol %s)" % "/".join(SUPPORTED_VERSIONS))
    for line in stdin:
        server.feed(line)
    server.close()  # finish queued checks before exiting on EOF
    return 0


if __name__ == "__main__":
    sys.exit(serve())
