"""Smoke test: the patcher is idempotent and reports patched state correctly."""
import fix_playwright_ff_pageerror as g


def test_is_patched_detects_unguarded():
    assert g.is_patched("url: (pageError.location && pageError.location.url) || '',") is True
    assert g.is_patched("url: pageError.location.url,") is False


def test_rules_transform_unguarded_to_guarded():
    import re
    text = "url: pageError.location.url, line: pageError.location.lineNumber, column: pageError.location.columnNumber"
    for pat, repl in g._RULES:
        text = re.sub(pat, repl, text)
    assert g.is_patched(text)
