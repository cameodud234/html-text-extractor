# HTML Text Extractor

Tiny dependency-free CLI that fetches or reads HTML and prints cleaned page text, suitable for feeding into an LLM.

## Usage

```bash
python3 html_text_extractor.py https://example.com
```

Use `curl` when a site needs headers, cookies, or a URL that is easier to fetch outside Python:

```bash
curl -L 'https://example.com' | python3 html_text_extractor.py -
```

Read a saved HTML file:

```bash
python3 html_text_extractor.py page.html
```

Optional truncation:

```bash
python3 html_text_extractor.py https://example.com --max-chars 8000
```

The extractor removes head/script/style/template content, preserves useful block breaks, includes image alt text, and normalizes whitespace.

## Programmatic Use

```python
from html_text_extractor import fetch_html, html_to_text

text = html_to_text(fetch_html("https://example.com", timeout=20))
```

## Tests

```bash
python3 -m unittest
```
