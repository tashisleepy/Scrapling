# Tashi's Patches On Top Of Scrapling 0.4.7

These are the local fixes applied in the `bug-tests-2026-05` branch on the
`tashisleepy` fork after the upstream maintainer closed all 4 reported issues
without merging the requested changes. Patches stay in our fork because we use
Scrapling internally for AEO Agent (M2 posting layer).

Branch: `tashisleepy/Scrapling@bug-tests-2026-05`
Verified: all 665 upstream tests still pass.

## Patch 1: CLI `--version` flag (was upstream issue #262)

**Before:**
```
$ scrapling --version
Error: No such option: --version
```

**After:**
```
$ scrapling --version
scrapling, version 0.4.7
```

**File:** `scrapling/cli.py`
**Change:** Imported `version_option` from click, decorated the main group.

## Patch 2: MCP `serverInfo.version` (was upstream issue #262)

**Before:** MCP server reported `"version": "1.27.0"` (the bundled mcp library version).
**After:** Reports `"version": "0.4.7"` (Scrapling's actual version).

**File:** `scrapling/core/ai.py`
**Change:** Override `_mcp_server.version` after FastMCP construction.

## Patch 3: Test requirements modernized (was upstream issue #262)

**Before:** `pytest>=2.8.0,<9`, `werkzeug<3.0.0`, missing `pytest-timeout`.
**After:** `pytest>=8.0.0,<10`, `werkzeug>=2.3,<4`, `pytest-timeout>=2.4.0`.

**File:** `tests/requirements.txt`

## Patch 4: Adaptive default percentage + diagnostic warning (was upstream issue #260)

The upstream maintainer agreed this was a real ergonomic gap but did not ship
the fix. Patched locally.

**Before:**
- Default `percentage=0` meant any score above 0 returned, often producing wrong matches
- When no match, callers got an empty list with no clue why

**After:**
- Default `percentage=40` (matches Karim's stated intent in his comment on #260)
- When no match found above threshold, emits a warning log:
  ```
  Adaptive relocation found no element above the 70% threshold.
  Highest match was 59%. Lower `percentage` to 54 to accept it.
  ```
- Tells the caller exactly what threshold would have worked

**File:** `scrapling/parser.py`
**Touched:** `relocate()`, `Selector.css()`, `Selector.xpath()`, `Selectors.css()`, `Selectors.xpath()`.

## Patch 5: `Response.likely_blocked` property (was upstream issue #261)

The upstream maintainer rejected this as "no need to handhold users." Patched
locally because for production AEO scraping we need the silent-failure signal.

**Before:** No way to detect bot-served 404 pages or Cloudflare/Akamai/DataDome
challenges that return HTTP 200.

**After:**
```python
r = StealthyFetcher.fetch("https://www.diptyqueparis.com/en_eu/c/perfumes.html")
print(r.status)            # 200 (lies)
print(r.likely_blocked)    # True
```

**Detection heuristics:**
- HTTP 4xx/5xx -> never flagged (caller handles those)
- Body under 1 KB on a 200 response -> True
- Common challenge markers in the body (Cloudflare, Akamai, Imperva, DataDome,
  CAPTCHA prompts) -> True
- Title contains "404", "not found", "access denied", "blocked", "error" -> True
- Otherwise False

**Verified live:**
- Diptyque silent 200/404: `likely_blocked=True` (caught the title pattern)
- nowsecure.nl legit 200: `likely_blocked=False`

**File:** `scrapling/engines/toolbelt/custom.py`

## Patch 6: `Selector.css_all_similar()` convenience method (was upstream issue #259)

The upstream maintainer said the limitation is by design and pointed at
`find_similar` as the workaround. Wrapped that pattern into a one-liner so
callers do not have to write the two-step every time.

**Before:**
```python
# Save 3 product cards
p1.css(".product-card", adaptive=True, auto_save=True, identifier="cards")
# After class rename, get only 1 back
result = p2.css(".product-card", adaptive=True, identifier="cards")
# len(result) == 1, lost 2 siblings
```

**After:**
```python
result = p2.css_all_similar(".product-card", identifier="cards")
# len(result) == 3, all siblings recovered
```

Internally: runs `css(adaptive=True)` to find one anchor, then `find_similar`
to recover sibling collection, then dedupes and returns combined `Selectors`.

**Verified live:** 3 of 3 sibling product cards recovered after class rename
(`product-card` -> `item-tile`).

**File:** `scrapling/parser.py`

## Test Status

| Suite | Tests | Result |
|---|---|---|
| Parser + Core + CLI + AI | 188 | All pass |
| Fetchers + Spiders | 477 | All pass |
| **Total** | **665** | **All pass** |

Plus the bug-tests in this directory still reproduce the original issues
on stock Scrapling 0.4.7 and now show the patched behavior.
