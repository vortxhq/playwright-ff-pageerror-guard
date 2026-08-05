# playwright-ff-pageerror-guard

A one-file guard for a real, still-unfixed crash in **Playwright's bundled Firefox driver**: a page
that emits an uncaught JS error **without a source `location`** makes the Node driver throw
(`TypeError: reading 'url'`) and **hangs the calling worker**. Chromium is unaffected — this bites the
Firefox path only (including camoufox-style stealth stacks).

## Is this still needed?
Yes, as of **Playwright 1.62.0** (latest at time of writing). Verified by inspecting the shipped
`driver/package/lib/coreBundle.js`: it still reads `pageError.location.url` unconditionally. The
community fix PRs — `microsoft/playwright` **#41629, #41302, #41173, #41169** — were all **closed
without merge**. So until upstream ships a guard, you need a local one.

## Install
No dependency beyond `playwright` itself. Drop the file in your repo, or:
```bash
curl -O https://raw.githubusercontent.com/<you>/playwright-ff-pageerror-guard/main/fix_playwright_ff_pageerror.py
```

## Use
```bash
python fix_playwright_ff_pageerror.py          # apply the guard (idempotent)
python fix_playwright_ff_pageerror.py --check   # exit 1 if unpatched (CI gate), no write
```
It patches `coreBundle.js` to emit valid typed defaults when `location` is missing:
`url → ''`, `line → 0`, `column → 0` (exactly what a correct upstream guard would do).

⚠️ A `pip install playwright` rewrites the driver file, so **re-run after any (re)install** — or call
`main()` at your worker's startup (it's idempotent: a read + regex, writes only when needed).

## How it works
The bug is in the JS driver bundle, not the browser. The script finds
`…/playwright/driver/package/lib/coreBundle.js` via `import playwright`, and null-guards the three
`pageError.location.*` reads in the page-error dispatcher.

## Why publish a patch instead of a PR?
The upstream PRs were rejected; this exists so anyone hitting the hang can fix it in one command. If
upstream ever guards it, this becomes a no-op (`already guarded ✓`) and you can drop it.

MIT.
