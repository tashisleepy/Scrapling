"""
Bug Test 1: Cloudflare Turnstile bypass.
Target: nowsecure.nl (Cloudflare protected, used by anti-bot researchers)
"""
import time, traceback, json
from scrapling.fetchers import Fetcher, StealthyFetcher

results = {}

def safe_title(page):
    try:
        sel = page.css("title::text")
        if sel:
            return str(sel[0])[:80]
    except Exception:
        pass
    return None

def test(name, fn):
    print(f"\n=== {name} ===")
    t0 = time.time()
    try:
        page = fn()
        elapsed = time.time() - t0
        body = page.body if hasattr(page, "body") else b""
        body_str = body.decode("utf-8", errors="ignore") if isinstance(body, bytes) else (body or "")
        results[name] = {
            "status": getattr(page, "status", None),
            "title": safe_title(page),
            "body_bytes": len(body) if body else 0,
            "cf_block": "Just a moment" in body_str or "challenge-platform" in body_str,
            "elapsed_s": round(elapsed, 2),
        }
        print(f"  status={results[name]['status']} title={results[name]['title']!r} bytes={results[name]['body_bytes']} cf_block={results[name]['cf_block']} t={elapsed:.2f}s")
    except Exception as e:
        elapsed = time.time() - t0
        results[name] = {
            "error": f"{type(e).__name__}: {e}",
            "elapsed_s": round(elapsed, 2),
        }
        print(f"  EXCEPTION ({elapsed:.2f}s): {type(e).__name__}: {e}")

URL = "https://nowsecure.nl/"

test("basic_fetcher_curl", lambda: Fetcher.get(URL, timeout=20))
test("basic_fetcher_stealthy_headers", lambda: Fetcher.get(URL, stealthy_headers=True, timeout=20))
test("stealthy_fetcher_default", lambda: StealthyFetcher.fetch(URL, headless=True, network_idle=True, timeout=60000))
test("stealthy_fetcher_solve_cf", lambda: StealthyFetcher.fetch(URL, headless=True, solve_cloudflare=True, timeout=90000))

print("\n=== SUMMARY ===")
print(json.dumps(results, indent=2, default=str))
