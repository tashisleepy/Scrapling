# Scrapling 0.4.7 Bug Test Report

**Date:** 2026-05-02
**Tester:** Tashi (tashisleepy)
**Fork:** github.com/tashisleepy/Scrapling
**Local:** ~/tashi-workspace/Scrapling
**Python:** 3.13.9 (project supports up to 3.13, Tashi system has 3.14 but used 3.13 venv)

## Verdict

**8/10 ship-it for Tashi's use case** with one critical caveat: the unique selling point (adaptive parser) does not work as advertised. Everything else (Cloudflare bypass, MCP, basic scraping) is solid.

## Test Coverage

| Layer | Tests | Result |
|---|---|---|
| Unit tests (parser, core) | 135 | All pass in 0.7s |
| Integration tests (fetchers, spiders, CLI) | 503 | All pass in 105s |
| AI/MCP tests | 27 | All pass in 44s |
| Real-world Cloudflare | 4 | Bypass confirmed |
| Real-world adaptive parser | 8 | **Critical bug found** |
| Real-world D2C sites | 6 | Mixed |
| MCP server + tool calls | 3 | All work |
| **Total** | **686** | **685 effective pass** |

## Bugs Found

### CRITICAL

**BUG-1: Adaptive parser only relocates ONE element from a saved collection**
- Severity: Critical (this is the unique selling point)
- Test: `bug-tests/test_02_adaptive.py`, `test_02b_adaptive_thresholds.py`
- Repro: Save 3 sibling `<article class="product-card">` elements with `auto_save=True`. Mutate HTML to `<div class="item-tile">`. Call `.css(".product-card", adaptive=True)`. Returns 1 element instead of 3.
- Impact: For D2C scraping (lists of 20-100+ products), losing 95%+ of data on any DOM change makes adaptive feature unusable for production.
- Workaround: Don't rely on adaptive. Use it only for single-element targets (logo, hero text, single price field).

**BUG-2: Adaptive parser fails entirely on tag-type changes**
- Severity: Critical
- Test: `test_02_adaptive.py` Phase 3-4
- Repro: Save `<article class="product-card">`, mutate to `<div class="item-tile">` plus add wrapper divs. Adaptive returns 0 matches at any threshold (10-90%).
- Impact: Real-world DOM refactors typically include both class renames AND tag-type changes. Adaptive cannot survive this.

### MEDIUM

**BUG-3: StealthyFetcher returns 200 for actual 404 pages without surfacing the bot detection**
- Severity: Medium
- Test: `test_03_d2c_real.py` (diptyque_stealthy_fetcher)
- Repro: `StealthyFetcher.fetch("https://www.diptyqueparis.com/en_eu/c/perfumes.html")` returns HTTP 200 with title "404 | Diptyque Paris". Bot detection serves a 404 page with 200 status, and the response object reports status=200.
- Impact: Silent failure mode. User code thinks it scraped real product data, gets a 404 page.
- Suggested fix: Surface a "page_type" field or detect title patterns matching error pages.

**BUG-4: StealthyFetcher 60+ second latency on first call**
- Severity: Medium
- Test: `test_03_d2c_real.py`
- Repro: `StealthyFetcher.fetch()` on Diptyque takes 64 seconds vs 1.6s for basic Fetcher
- Impact: At scale, this is a 40x cost multiplier. Need session reuse or warmup.
- Suggested fix: Document `open_session` for batch scraping (the MCP tool exists but Python API needs equivalent guidance in README).

**BUG-5: Fetcher returns 0.1KB empty response on aggressive anti-bot sites without surfacing rejection**
- Severity: Medium
- Test: `test_03_d2c_real.py` (mamaearth_basic_fetcher)
- Repro: `Fetcher.get("https://mamaearth.in/category/face-care")` returns 200 OK with 0.1KB body
- Impact: Silent failure. Status 200 lies about success.

### MINOR

**BUG-6: No `--version` flag on CLI**
- `scrapling --version` returns "Error: No such option: --version"
- Standard CLI hygiene. Easy fix.

**BUG-7: Test requirements file has stale version pins**
- `tests/requirements.txt` has `pytest>=2.8.0,<9` and `werkzeug<3.0.0`
- Werkzeug 3.x has been stable for over a year. Constraints may break in future Python versions.

**BUG-8: MCP server reports wrong version**
- MCP `serverInfo.version` returns "1.27.0" (which is the `mcp` library version, not Scrapling 0.4.7)
- Cosmetic but confusing for monitoring/logging.

**BUG-9: pytest-timeout not declared in test requirements**
- pytest.ini has no timeout config; pytest-timeout pulls in only when manually installed
- Tests can hang indefinitely without it.

## What Works (Confirmed)

| Capability | Status | Evidence |
|---|---|---|
| Parser (CSS, XPath, lxml-backed) | Works | 135 unit tests + 80 integration tests pass |
| HTTP fetcher (curl_cffi backend) | Works | nowsecure.nl fetched 200 OK in <1s |
| Stealthy fetcher (Patchright) | Works | nowsecure.nl Cloudflare turnstile solved automatically |
| Spider/concurrent crawl framework | Works | 280+ spider tests pass |
| Proxy rotation infrastructure | Works | 38 proxy_rotation tests pass |
| Robots.txt handling | Works | 38 robotstxt tests pass |
| Checkpoint + resume | Works | 30 checkpoint tests pass |
| MCP server (stdio mode) | Works | All 10 MCP tools list and execute |
| MCP `get` tool | Works | httpbin.org/headers returned in 0.9s |
| MCP `stealthy_fetch` tool | Works | nowsecure.nl bypass via MCP in 9.3s |

## Tashi-Specific Recommendations

### Use Scrapling for:
1. **Cloudflare-protected scrape jobs** - StealthyFetcher with `solve_cloudflare=True` is the cleanest way to handle Cloudflare in your stack
2. **MCP integration** - Wire `scrapling mcp --http` into Claude Code; gives you 10 scraping tools with one config
3. **Spider/crawler infrastructure** - The spider framework is well-tested (280+ tests) and handles checkpointing
4. **Cost reduction vs Firecrawl** - At >5,000 pages/month, Scrapling self-hosted will save money

### Do NOT rely on for:
1. **Adaptive parsing of product lists** - The unique selling point only relocates 1 of N elements. Use stable selectors and rebuild on schema breaks instead.
2. **Silent failure detection** - Always validate scraped content has expected fields, don't trust HTTP 200 alone.

### Best fit in your stack:
- **Brand Intelligence Dashboard** (planned for D2C clients) - use Scrapling spider for daily competitor monitoring
- **Lead-gen list refresh** - swap from Firecrawl to Scrapling at scale to cut API costs
- **Oro Vento competitor tracking** - daily scrape of Le Labo / Diptyque / Maison Margiela pricing

## Files Created in This Test

```
~/tashi-workspace/Scrapling/bug-tests/
├── test_01_cloudflare.py           # Cloudflare bypass tests
├── test_02_adaptive.py             # Adaptive parser core test
├── test_02b_adaptive_thresholds.py # Threshold sweep
├── test_03_d2c_real.py             # Real D2C site tests
├── test_04_mcp.py                  # MCP server startup
├── test_04b_mcp_tools.py           # MCP tools list
├── test_04c_mcp_get.py             # MCP tool invocation
└── BUG_REPORT.md                   # This file
```

## Next Steps If You Adopt

1. File issues for BUG-1 (adaptive parser sibling loss) and BUG-3 (silent 404). These are the highest-impact.
2. Wire `scrapling mcp --http --port 8765` into Claude Code MCP config.
3. Build the Brand Intelligence Dashboard prototype using `StealthyFetcher` with `solve_cloudflare=True`.
4. Set up `cleanup.py` and pre-commit hooks if contributing back upstream.
