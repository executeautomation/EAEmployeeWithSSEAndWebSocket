import requests

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_create_employee_with_valid_data():
    url = f"{BASE_URL}/api/employees"
    headers = {"Content-Type": "application/json"}
    payload = {
        "name": "Alice Johnson",
        "role": "Developer",
        "status": "Working"
    }
    response = None
    employee_id = None
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=TIMEOUT)
        assert response.status_code == 201, f"Expected status 201, got {response.status_code}"
        data = response.json()
        assert "employee" in data, "Response missing 'employee'"
        employee = data["employee"]
        assert employee["name"] == payload["name"], f"Expected name {payload['name']}, got {employee.get('name')}"
        assert employee["role"] == payload["role"], f"Expected role {payload['role']}, got {employee.get('role')}"
        expected_status = payload.get("status", "Working")
        assert employee.get("status") == expected_status, f"Expected status {expected_status}, got {employee.get('status')}"
        assert "id" in employee and isinstance(employee["id"], str) and employee["id"], "Employee id missing or invalid"
        assert "updatedAt" in employee and isinstance(employee["updatedAt"], str) and employee["updatedAt"], "Employee updatedAt missing or invalid"
        employee_id = employee["id"]
    finally:
        # Cleanup: the PRD specifies no DELETE endpoint, so cannot delete created employee
        # No cleanup possible here.
        pass

test_create_employee_with_valid_data()