# High-Throughput Dataset Ingestion from Reverse-Engineered Web Endpoints

Technique and operational rules derived from deep reverse-engineering of SPA document readers (e.g., Mushaf Makkah, page-based readers).

## 1. The Browser-to-Pipeline Transition
Once REA (`capture-browser-scenario` + `export-web-scripts`) has identified the underlying REST API, payload schemas, and required request headers:
- **Stop using heavy browser automation** (Playwright/Puppeteer/Chromium) for bulk data extraction. Running full browser automation across hundreds of pages causes high CPU/RAM overhead, slow sequential throughput, and iteration-cap exhaustion in subagents.
- **Pivot immediately to a lightweight, direct HTTP extraction pipeline** (Python `urllib`/`httpx`/`requests` or Node.js) configured with the exact browser header envelope discovered during REA analysis.

## 2. Mandatory Header Replication (Anti-400 / WAF Bypass)
Modern SPAs (Nuxt, Next.js, Laravel backends) frequently enforce platform guards at the API gateway. Omitting these headers causes immediate `400 Bad Request` or Cloudflare WAF challenges:
```python
headers = {
    "platform": "browser",
    "device-id": "browser",
    "app-version": "0.0.0",
    "api-lang": "en",
    "origin": "https://target-domain.com",
    "referer": "https://target-domain.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}
```

## 3. Rate-Limiting & Jitter (Anti-IP Ban)
When Owner requests full extraction ("sikat aja"), never hammer endpoints with unbounded parallel threads (risks Cloudflare IP ban on home/office network).
- Implement sequential or bounded 2-concurrency requests with random sleep jitter (e.g., `time.sleep(random.uniform(0.12, 0.25))`).
- 600 pages at 200ms avg delay finish in ~2.5 minutes without triggering WAF rate-limiting.

## 4. Coordinate Hotspot & Percentage Geometry Compilation
In image-plus-hotspot readers, servers return raw integer bounding boxes `[x1, y1, x2, y2, page_width, page_height]`.
Convert them directly during ingestion into resolution-independent CSS `inset` percentages:
$$\text{top} = \frac{y_1}{H}\times 100\%, \quad \text{right} = \frac{W - x_2}{W}\times 100\%$$
$$\text{bottom} = \frac{H - y_2}{H}\times 100\%, \quad \text{left} = \frac{x_1}{W}\times 100\%$$

## 5. Direct SQLite Compilation Pattern
Do not leave scraped data as hundreds of loose JSON files that future engineers must parse. Compile on-the-fly into an indexed SQLite master database (`master.db`):
- `pages` table: `(page_number, image_path, width, height)`
- `items/verses` table: `(id, page_number, item_order, text, metadata...)`
- `hotspots` table: `(id, page_number, item_id, box_order, x1, y1, x2, y2, top_pct, right_pct, bottom_pct, left_pct)`
Indexed SQLite files (<15 MB) can be queried directly by mobile apps, frontend mock servers, or test runners.
