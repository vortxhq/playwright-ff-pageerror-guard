#!/usr/bin/env python3
"""Guard Playwright's vendored Firefox driver against a location-less `pageerror` crash.

THE BUG (reproduced on Playwright 1.60 → 1.62, the latest at time of writing): the bundled Firefox
driver (`.../playwright/driver/package/lib/coreBundle.js`) reads `pageError.location.url` (and
`.lineNumber` / `.columnNumber`) unconditionally. When a page emits an uncaught JS error that carries
no source `location`, `pageError.location` is `undefined` → `TypeError: reading 'url'` in the Node
driver → a protocol ValidationError → the calling worker HANGS. Any Firefox target whose JS throws
(e.g. some fingerprint-test pages) can trigger it. Chromium is unaffected.

WHY THIS SCRIPT: the fix belongs upstream, but the community PRs (microsoft/playwright #41629, #41302,
#41173, #41169) were all closed WITHOUT merge, and 1.62.0 still ships the unguarded code — so people
hitting this need a local guard. A `pip install playwright` rewrites the file, so re-run after any
(re)install (or call it at your worker's startup — it's idempotent: a file read + regex, writes only
when an unguarded read is present).

Usage:
    python fix_playwright_ff_pageerror.py          # apply the guard (idempotent)
    python fix_playwright_ff_pageerror.py --check   # exit 1 if unpatched, no write

MIT-licensed. No dependency beyond `playwright` itself.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Emit valid TYPED defaults when `location` is undefined (what a correct upstream guard would do).
_RULES = [
    (r"url:\s*pageError\.location\.url,",
     "url: (pageError.location && pageError.location.url) || '',"),
    (r"line:\s*pageError\.location\.lineNumber,",
     "line: (pageError.location && pageError.location.lineNumber) || 0,"),
    (r"column:\s*pageError\.location\.columnNumber",
     "column: (pageError.location && pageError.location.columnNumber) || 0"),
]
_UNGUARDED = re.compile(r"(?<!&& )pageError\.location\.url")


def driver_bundle() -> Path:
    import playwright
    return Path(playwright.__file__).parent / "driver" / "package" / "lib" / "coreBundle.js"


def is_patched(text: str) -> bool:
    return not _UNGUARDED.findall(text)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    bundle = driver_bundle()
    if not bundle.exists():
        print(f"coreBundle.js not found at {bundle} — is playwright installed?", file=sys.stderr)
        return 1
    text = bundle.read_text()
    if is_patched(text):
        print("already guarded ✓")
        return 0
    if check:
        print("UNPATCHED — run without --check to apply the guard", file=sys.stderr)
        return 1
    for pat, repl in _RULES:
        text = re.sub(pat, repl, text)
    bundle.write_text(text)
    print("guarded ✓" if is_patched(text) else "FAILED to guard (driver layout changed?)")
    return 0 if is_patched(text) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
