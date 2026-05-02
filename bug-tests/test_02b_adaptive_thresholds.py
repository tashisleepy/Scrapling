"""
Bug Test 2b: Same as 2a but with different percentage thresholds.
Question: Does lowering the similarity threshold help adaptive parser
relocate elements after tag changes / structural wrapping?
"""
import time, json, os, tempfile
from scrapling.parser import Selector

STORAGE_FILE = tempfile.mktemp(suffix="_scrapling_adaptive2.db")

HTML_V1 = """<html><body><main><div class="product-grid">
  <article class="product-card" id="prod-1">
    <h2 class="product-title">Noir Essence 50ml</h2>
    <span class="price-tag">125.00</span>
  </article>
  <article class="product-card" id="prod-2">
    <h2 class="product-title">Elegance Bloom 100ml</h2>
    <span class="price-tag">180.00</span>
  </article>
</div></main></body></html>"""

HTML_V3_TAG_CHANGE = HTML_V1.replace("<article", "<div").replace("</article>", "</div>") \
    .replace("product-card", "item-tile") \
    .replace("<h2 class=\"product-title\">", "<h3 class=\"tile-name\">").replace("</h2>", "</h3>") \
    .replace("price-tag", "tile-price")

results = {}

def test_at_threshold(threshold):
    if os.path.exists(STORAGE_FILE):
        os.remove(STORAGE_FILE)
    # Save baseline
    p1 = Selector(HTML_V1, url="http://t.com", adaptive=True,
                  storage_args={"storage_file": STORAGE_FILE})
    saved = p1.css(".product-card", adaptive=True, auto_save=True, identifier="card", percentage=threshold)
    # Try to relocate against changed HTML
    p2 = Selector(HTML_V3_TAG_CHANGE, url="http://t.com", adaptive=True,
                  storage_args={"storage_file": STORAGE_FILE})
    relocated = p2.css(".product-card", adaptive=True, identifier="card", percentage=threshold)
    return len(saved) if saved else 0, len(relocated) if relocated else 0

for threshold in [10, 30, 50, 70, 90]:
    saved, relocated = test_at_threshold(threshold)
    results[f"threshold_{threshold}"] = {"saved": saved, "relocated": relocated}
    print(f"threshold={threshold}: saved={saved}, relocated={relocated}")

# Test against just V2 (only class rename, no tag change) at all thresholds
HTML_V2 = HTML_V1.replace("product-card", "item-tile")

print("\nClass rename only:")
for threshold in [10, 30, 50, 70, 90]:
    if os.path.exists(STORAGE_FILE):
        os.remove(STORAGE_FILE)
    p1 = Selector(HTML_V1, url="http://t.com", adaptive=True,
                  storage_args={"storage_file": STORAGE_FILE})
    p1.css(".product-card", adaptive=True, auto_save=True, identifier="card", percentage=threshold)
    p2 = Selector(HTML_V2, url="http://t.com", adaptive=True,
                  storage_args={"storage_file": STORAGE_FILE})
    relocated = p2.css(".product-card", adaptive=True, identifier="card", percentage=threshold)
    print(f"  threshold={threshold}: relocated={len(relocated) if relocated else 0}")

if os.path.exists(STORAGE_FILE):
    os.remove(STORAGE_FILE)

print("\n=== SUMMARY ===")
print(json.dumps(results, indent=2))
