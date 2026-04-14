import requests

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_serve_static_frontend():
    try:
        # Test GET / for SPA HTML
        resp_root = requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
        assert resp_root.status_code == 200, f"Expected status 200 for /, got {resp_root.status_code}"
        content_type = resp_root.headers.get("Content-Type", "")
        assert "text/html" in content_type, "Expected Content-Type text/html for /"
        html_content = resp_root.text
        assert "<html" in html_content.lower(), "Expected HTML content for /"
        assert "Employee Pulse" in html_content or "employee" in html_content.lower()

        # Test GET /app.js for JavaScript asset
        resp_js = requests.get(f"{BASE_URL}/app.js", timeout=TIMEOUT)
        assert resp_js.status_code == 200, f"Expected status 200 for /app.js, got {resp_js.status_code}"
        js_content_type = resp_js.headers.get("Content-Type", "")
        assert "javascript" in js_content_type or "application/x-javascript" in js_content_type or "text/javascript" in js_content_type, \
            f"Expected JavaScript Content-Type for /app.js, got {js_content_type}"
        assert len(resp_js.content) > 0, "Expected non-empty JavaScript content for /app.js"

        # Test GET /styles.css for CSS asset
        resp_css = requests.get(f"{BASE_URL}/styles.css", timeout=TIMEOUT)
        assert resp_css.status_code == 200, f"Expected status 200 for /styles.css, got {resp_css.status_code}"
        css_content_type = resp_css.headers.get("Content-Type", "")
        assert "css" in css_content_type, f"Expected CSS Content-Type for /styles.css, got {css_content_type}"
        assert len(resp_css.content) > 0, "Expected non-empty CSS content for /styles.css"
    except requests.RequestException as e:
        assert False, f"Request to static frontend failed: {e}"

test_serve_static_frontend()