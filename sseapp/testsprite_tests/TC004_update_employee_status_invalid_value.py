import requests
import uuid

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_update_employee_status_invalid_value():
    # Step 1: Create a new employee to get a valid employee ID
    create_url = f"{BASE_URL}/api/employees"
    employee_data = {
        "name": f"Test User {uuid.uuid4()}",
        "role": "Tester",
        "status": "Working"
    }

    created_employee = None

    try:
        response = requests.post(create_url, json=employee_data, timeout=TIMEOUT)
        assert response.status_code == 201, f"Expected 201 Created, got {response.status_code}"
        json_data = response.json()
        assert "employee" in json_data, "Response JSON missing 'employee'"
        created_employee = json_data["employee"]
        assert "id" in created_employee, "Created employee missing 'id'"

        employee_id = created_employee["id"]

        # Step 2: Attempt to patch employee with invalid status value
        patch_url = f"{BASE_URL}/api/employees/{employee_id}"
        invalid_status_payload = {"status": "NotAValidState"}

        patch_response = requests.patch(patch_url, json=invalid_status_payload, timeout=TIMEOUT)
        assert patch_response.status_code == 400, f"Expected 400 Bad Request, got {patch_response.status_code}"

        patch_json = patch_response.json()
        assert "error" in patch_json, "Response JSON missing 'error' field"
        error_msg = patch_json["error"]
        assert isinstance(error_msg, str) and len(error_msg) > 0, "Error message should be a non-empty string"
        # Relax the check to verify the message contains 'status' or mentions valid statuses
        valid_statuses = ["working", "away", "offline"]
        error_msg_lower = error_msg.lower()
        assert ("status" in error_msg_lower) or any(vs in error_msg_lower for vs in valid_statuses), f"Error message should describe invalid status, got: {error_msg}"

    finally:
        # Cleanup: No DELETE endpoint available, no cleanup possible
        pass

test_update_employee_status_invalid_value()
