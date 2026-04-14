import requests

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_get_application_state_server_error():
    url = f"{BASE_URL}/api/state"
    try:
        response = requests.get(url, timeout=TIMEOUT)
        # We expect a 500 status code with an error message string in the body
        assert response.status_code == 500, f"Expected status 500, got {response.status_code}"

        # The response body should be a string error message, not JSON with state fields
        content_type = response.headers.get("Content-Type", "")
        assert "application/json" not in content_type, "Expected error message not JSON on 500"
        assert response.text.strip() != "", "Expected non-empty error message on 500"

    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

test_get_application_state_server_error()