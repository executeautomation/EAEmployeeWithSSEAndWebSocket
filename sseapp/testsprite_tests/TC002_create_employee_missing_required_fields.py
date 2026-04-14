import requests

def test_create_employee_missing_required_fields():
    base_url = "http://localhost:3000"
    url = f"{base_url}/api/employees"
    headers = {"Content-Type": "application/json"}
    payload = {
        # Missing "name" field (required)
        "role": "Engineer"
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 400, f"Expected status code 400 but got {response.status_code}"
    try:
        error_response = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"
    assert "error" in error_response, "Response JSON does not contain 'error' field"
    assert isinstance(error_response["error"], str) and len(error_response["error"]) > 0, "Error message should be a non-empty string"

test_create_employee_missing_required_fields()