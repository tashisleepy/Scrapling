"""
Bug Test 2: Adaptive parser - the unique selling point.
Claim: when website DOM changes, the parser relocates the target element automatically.

API: Selector(content, adaptive=True), then page.css(selector, adaptive=True, auto_save=True, identifier=...)
"""
import time, json, traceback, tempfile, os
from scrapling.parser import Selector

# Use unique storage so we don't pollute other tests
STORAGE_FILE = tempfile.mktemp(suffix="_scrapling_test.db")
URL = "https://test-d2c.example.com/products"

# Original HTML
HTML_V1 = """
<!DOCTYPE html>
<html>
<head><title>D2C Brand Store</title></head>
<body>
  <header class="site-header"><nav><a href="/">Home</a></nav></header>
  <main>
    <div class="product-grid">
      <article class="product-card" id="prod-1">
        <h2 class="product-title">Noir Essence 50ml</h2>
        <span class="price-tag" data-cents="12500">125.00</span>
        <button class="add-to-cart" data-product="prod-1">Add to cart</button>
      </article>
      <article class="product-card" id="prod-2">
        <h2 class="product-title">Elegance Bloom 100ml</h2>
        <span class="price-tag" data-cents="18000">180.00</span>
        <button class="add-to-cart" data-product="prod-2">Add to cart</button>
      </article>
    </div>
  </main>
</body>
</html>
"""

HTML_V2_CLASS_RENAME = HTML_V1.replace("product-card", "item-tile") \
    .replace("product-title", "tile-name") \
    .replace("price-tag", "tile-price") \
    .replace("add-to-cart", "buy-button")

HTML_V3_TAG_CHANGE = HTML_V2_CLASS_RENAME.replace("<article", "<div").replace("</article>", "</div>") \
    .replace("<h2 class=\"tile-name\">", "<h3 class=\"tile-name\">").replace("</h2>", "</h3>")

HTML_V4_WRAPPED = HTML_V3_TAG_CHANGE.replace(
    '<div class="item-tile"',
    '<section class="wrapper"><div class="card-container"><div class="item-tile"'
).replace("</div>\n      <div class=\"item-tile\"", "</div></div></section>\n      <div class=\"item-tile\"")

results = {}

def make_page(html, adaptive=False):
    return Selector(html, url=URL, adaptive=adaptive,
                    storage_args={"storage_file": STORAGE_FILE} if adaptive else None)

def test(name, html, css_query, *, adaptive=False, auto_save=False, identifier=""):
    print(f"\n=== {name} ===")
    t0 = time.time()
    try:
        page = make_page(html, adaptive=adaptive)
        if adaptive:
            cards = page.css(css_query, adaptive=True, auto_save=auto_save, identifier=identifier, percentage=70)
        else:
            cards = page.css(css_query)
        elapsed = time.time() - t0
        results[name] = {
            "matched": len(cards) if cards else 0,
            "first_text": str(cards[0].get_all_text())[:80].strip() if cards else None,
            "elapsed_s": round(elapsed, 3),
        }
        print(f"  matched={results[name]['matched']} first_text={results[name]['first_text']!r} t={elapsed:.3f}s")
        return page
    except Exception as e:
        elapsed = time.time() - t0
        results[name] = {
            "error": f"{type(e).__name__}: {e}",
            "traceback": traceback.format_exc()[:400],
            "elapsed_s": round(elapsed, 3),
        }
        print(f"  EXCEPTION: {type(e).__name__}: {e}")
        return None

# Clean storage
if os.path.exists(STORAGE_FILE):
    os.remove(STORAGE_FILE)

print("PHASE 1: Baseline scrape on V1 HTML, save fingerprint")
test("v1_baseline_strict", HTML_V1, ".product-card")
test("v1_save_for_later", HTML_V1, ".product-card", adaptive=True, auto_save=True, identifier="product_card")

print("\nPHASE 2: V2 (class renames) - strict should fail, adaptive should relocate")
test("v2_strict_should_fail", HTML_V2_CLASS_RENAME, ".product-card")
test("v2_adaptive_should_relocate", HTML_V2_CLASS_RENAME, ".product-card", adaptive=True, identifier="product_card")

print("\nPHASE 3: V3 (article -> div, h2 -> h3)")
test("v3_strict_should_fail", HTML_V3_TAG_CHANGE, "article.product-card")
test("v3_adaptive_should_relocate", HTML_V3_TAG_CHANGE, ".product-card", adaptive=True, identifier="product_card")

print("\nPHASE 4: V4 (structural wrappers)")
test("v4_strict_should_fail", HTML_V4_WRAPPED, ".product-grid > article.product-card")
test("v4_adaptive_should_relocate", HTML_V4_WRAPPED, ".product-card", adaptive=True, identifier="product_card")

# Cleanup
if os.path.exists(STORAGE_FILE):
    os.remove(STORAGE_FILE)

print("\n\n=== SUMMARY ===")
print(json.dumps(results, indent=2, default=str))
