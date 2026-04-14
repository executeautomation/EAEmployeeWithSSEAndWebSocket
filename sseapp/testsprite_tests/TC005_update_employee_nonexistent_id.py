import requests

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_update_employee_nonexistent_id():
    # Using a presumably non-existent employee ID
    fake_employee_id = "nonexistent-id-12345"
    url = f"{BASE_URL}/api/employees/{fake_employee_id}"
    payload = {"status": "Away"}
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.patch(url, json=payload, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request failed with exception: {e}"

    assert response.status_code == 404, f"Expected 404 status code, got {response.status_code}"
    try:
        data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"
    assert "error" in data, "Response JSON does not contain 'error' field"
    error_msg = data["error"].lower()
    assert "not found" in error_msg or "employee" in error_msg, f"Error message does not indicate employee not found: {data['error']}"

test_update_employee_nonexistent_id()