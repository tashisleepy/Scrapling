"""
Bug Test 3: Real D2C target sites — Tashi-relevant use case.
Testing brands that compete with Oro Vento (perfume) and other Tashi client domains.

Targets:
- diptyqueparis.com (Cloudflare protected, JS-heavy)
- lelabofragrances.com (heavy JS, anti-bot)
- nykaa.com (Indian D2C beauty/perfume marketplace)
- mamaearth.in (Indian D2C, basic protection)
"""
import time, json, traceback
from scrapling.fetchers import Fetcher, StealthyFetcher

results = {}

def test(name, fn, find_fn=None):
    print(f"\n=== {name} ===")
    t0 = time.time()
    try:
        page = fn()
        elapsed = time.time() - t0
        body = page.body if hasattr(page, "body") else ""
        if isinstance(body, bytes):
            body = body.decode("utf-8", errors="ignore")
        title_sel = page.css("title::text") if hasattr(page, "css") else None
        title = str(title_sel[0]) if title_sel else None
        finding = None
        if find_fn:
            try:
                finding = find_fn(page)
            except Exception as e:
                finding = f"finder_error: {e}"
        results[name] = {
            "status": getattr(page, "status", None),
            "title": title[:100] if title else None,
            "body_kb": round(len(body) / 1024, 1),
            "blocked": "Access Denied" in body or "Just a moment" in body or "captcha" in body.lower()[:5000],
            "finding": finding,
            "elapsed_s": round(elapsed, 2),
        }
        print(f"  status={results[name]['status']} title={results[name]['title']!r}")
        print(f"  body={results[name]['body_kb']}KB blocked={results[name]['blocked']} finding={finding}")
        print(f"  t={elapsed:.2f}s")
    except Exception as e:
        elapsed = time.time() - t0
        results[name] = {
            "error": f"{type(e).__name__}: {e}",
            "elapsed_s": round(elapsed, 2),
        }
        print(f"  EXCEPTION ({elapsed:.2f}s): {type(e).__name__}: {e}")

# Diptyque - Tashi competitor for Oro Vento, French luxury fragrance
test(
    "diptyque_basic_fetcher",
    lambda: Fetcher.get("https://www.diptyqueparis.com/en_eu/c/perfumes.html", stealthy_headers=True, timeout=20),
    lambda p: f"products_found={len(p.css('a[href*=\"/perfume/\"]') or [])}"
)

test(
    "diptyque_stealthy_fetcher",
    lambda: StealthyFetcher.fetch("https://www.diptyqueparis.com/en_eu/c/perfumes.html",
                                  headless=True, network_idle=True, timeout=60000),
    lambda p: f"products_found={len(p.css('a[href*=\"/perfume/\"]') or [])}"
)

# Le Labo - Tashi competitor for Oro Vento
test(
    "lelabo_basic_fetcher",
    lambda: Fetcher.get("https://www.lelabofragrances.com/en/all-fragrances", stealthy_headers=True, timeout=20),
    lambda p: f"products_found={len(p.css('[data-product-id], .product-tile, a[href*=\"/products/\"]') or [])}"
)

test(
    "lelabo_stealthy_fetcher",
    lambda: StealthyFetcher.fetch("https://www.lelabofragrances.com/en/all-fragrances",
                                  headless=True, network_idle=True, timeout=60000),
    lambda p: f"products_found={len(p.css('[data-product-id], .product-tile, a[href*=\"/products/\"]') or [])}"
)

# Nykaa - Indian D2C marketplace
test(
    "nykaa_basic_fetcher",
    lambda: Fetcher.get("https://www.nykaa.com/perfumes-luxury/c/8456", stealthy_headers=True, timeout=20),
    lambda p: f"products_found={len(p.css('.css-xrzmfa, [class*=\"product\"]') or [])}"
)

# Mamaearth - Indian D2C
test(
    "mamaearth_basic_fetcher",
    lambda: Fetcher.get("https://mamaearth.in/category/face-care", stealthy_headers=True, timeout=20),
    lambda p: f"products_found={len(p.css('a.product-link, [class*=\"ProductCard\"], a[href*=\"/product/\"]') or [])}"
)

print("\n\n=== SUMMARY ===")
print(json.dumps(results, indent=2, default=str))
