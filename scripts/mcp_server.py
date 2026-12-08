#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""idea-reality-check as an MCP server (stdio, standard library only).

A thin wrapper: every answer comes from check.py's own functions
(prepare_inputs, build_report, render_text). Nothing is scored here.

Transport: newline-delimited JSON-RPC 2.0 on stdin/stdout. stdout carries
protocol messages only; progress and logs go to stderr.
Lifecycle: initialize -> notifications/initialized -> tools/list, tools/call
(the handshake of MCP revisions 2024-11-05 through 2025-11-25).

Run:
    python3 scripts/mcp_server.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check  # noqa: E402

# Newest first; an unknown requested version is answered with the newest.
SUPPORTED_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603

TOOL = {
    "name": "check_idea",
    "title": "Idea reality check",
    "description": (
        "Search GitHub, Hacker News, the App Store (US or KR) and npm for a product idea and "
        "return a saturation verdict with every competitor's URL. Same JSON as "
        "`check.py --json` in structuredContent, plus a short text summary. "
        "Numbers come only from the APIs; failed sources are marked, never filled in. "
        "Takes 5-30 seconds."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "idea": {"type": "string", "description": "The idea in one line, e.g. \"menu planner for couples\"."},
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Explicit search phrases (up to 5) instead of automatic extraction; the first is the baseline.",
            },
            "lang": {"type": "string", "enum": ["en", "ko", "both"], "default": "en", "description": "Report language and App Store storefront (US, KR, or both)."},
            "timeout": {"type": "number", "default": check.DEFAULT_TIMEOUT, "description": "Per-request timeout in seconds."},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": check.DEFAULT_LIMIT, "description": "Results per source per keyword."},
            "max_keywords": {"type": "integer", "minimum": 1, "maximum": check.MAX_KEYWORDS_CAP, "default": check.DEFAULT_MAX_KEYWORDS, "description": "How many extracted keywords to search."},
            "dev": {"type": "boolean", "description": "Force (true) or skip (false) npm/PyPI name checks; omit to auto-detect."},
            "deadline": {"type": "number", "description": "Total seconds for the run; later requests are skipped and the report is partial."},
        },
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": True},
}


def log(message):
    sys.stderr.write("[idea-reality-check mcp] %s\n" % message)
    sys.stderr.flush()


class RpcError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def _number(arguments, key, default, kind):
    value = arguments.get(key, default)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or (kind is int and value != int(value)):
        raise check.InputError("%s must be a %s" % (key, "whole number" if kind is int else "number"))
    return kind(value)


def call_check_idea(arguments):
    """tools/call for check_idea: returns an MCP CallToolResult."""
    try:
        if not isinstance(arguments, dict):
            raise check.InputError("arguments must be an object")
        keywords = arguments.get("keywords")
        if keywords is not None and not (
            isinstance(keywords, str) or (isinstance(keywords, list) and all(isinstance(k, str) for k in keywords))
        ):
            raise check.InputError("keywords must be a list of strings")
        lang = arguments.get("lang", "en")
        if lang not in ("en", "ko", "both"):
            raise check.InputError("lang must be en, ko, or both")
        dev = arguments.get("dev")
        if dev is not None and not isinstance(dev, bool):
            raise check.InputError("dev must be true or false")
        idea = arguments.get("idea") or ""
        if not isinstance(idea, str):
            raise check.InputError("idea must be a string")
        timeout = _number(arguments, "timeout", check.DEFAULT_TIMEOUT, float)
        limit = _number(arguments, "limit", check.DEFAULT_LIMIT, int)
        max_keywords = _number(arguments, "max_keywords", check.DEFAULT_MAX_KEYWORDS, int)
        deadline = _number(arguments, "deadline", None, float)
        idea, keywords = check.prepare_inputs(idea, keywords, max_keywords, timeout, limit, deadline, note=log)
        report = check.build_report(
            idea, keywords, lang=lang, timeout=timeout, limit=limit, dev=dev, progress=log, deadline=deadline
        )
    except check.InputError as exc:
        # Input problems are tool execution errors, so the model can fix and retry.
        return {"content": [{"type": "text", "text": "error: %s" % exc}], "isError": True}
    text = check.render_text(report)
    if not report["verdict"]["sources_ok"]:
        text += "\nNo source answered: this is not a verdict. Retry in a minute.\n"
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": report,
        "isError": False,
    }


def handle(message, state):
    """Return a response dict, or None for notifications."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        raise RpcError(INVALID_REQUEST, "not a JSON-RPC 2.0 request")
    method = message["method"]
    params = message.get("params") or {}
    is_notification = "id" not in message
    if is_notification:
        if method == "notifications/initialized":
            state["initialized"] = True
        return None  # notifications never get a reply, known or not
    if not isinstance(params, dict):
        raise RpcError(INVALID_PARAMS, "params must be an object")

    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
        state["version"] = version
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
        if name != TOOL["name"]:
            raise RpcError(INVALID_PARAMS, "unknown tool: %s" % name)
        return call_check_idea(params.get("arguments") or {})
    raise RpcError(METHOD_NOT_FOUND, "method not found: %s" % method)


def _write(payload):
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def serve(stdin=None):
    stdin = stdin or sys.stdin
    state = {"initialized": False, "version": None}
    log("ready (protocol %s)" % "/".join(SUPPORTED_VERSIONS))
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError as exc:
            _write({"jsonrpc": "2.0", "id": None, "error": {"code": PARSE_ERROR, "message": "parse error: %s" % exc}})
            continue
        request_id = message.get("id") if isinstance(message, dict) else None
        try:
            result = handle(message, state)
        except RpcError as exc:
            if isinstance(message, dict) and "id" not in message:
                continue
            _write({"jsonrpc": "2.0", "id": request_id, "error": {"code": exc.code, "message": exc.message}})
            continue
        except Exception as exc:  # defensive: one bad call must not end the session
            log("internal error: %r" % exc)
            if isinstance(message, dict) and "id" in message:
                _write({"jsonrpc": "2.0", "id": request_id, "error": {"code": INTERNAL_ERROR, "message": "internal error: %s" % exc}})
            continue
        if result is not None:
            _write({"jsonrpc": "2.0", "id": request_id, "result": result})
    return 0


if __name__ == "__main__":
    sys.exit(serve())
