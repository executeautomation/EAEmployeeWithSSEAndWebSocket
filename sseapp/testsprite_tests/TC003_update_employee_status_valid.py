import requests
import time

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_update_employee_status_valid():
    headers = {"Content-Type": "application/json"}
    created_employee_id = None
    try:
        # Step 1: Create a new employee to have a valid existing employee ID
        create_payload = {
            "name": "Test Employee",
            "role": "Tester",
            "status": "Working"
        }
        create_resp = requests.post(
            f"{BASE_URL}/api/employees", 
            json=create_payload,
            headers=headers,
            timeout=TIMEOUT
        )
        assert create_resp.status_code == 201, f"Expected 201 but got {create_resp.status_code}"
        create_data = create_resp.json()
        assert "employee" in create_data, "Response missing 'employee'"
        employee = create_data["employee"]
        created_employee_id = employee.get("id")
        assert created_employee_id, "Created employee has no 'id'"

        # Step 2: PATCH to update the status to a valid new state
        patch_payload = {
            "status": "Away"
        }
        patch_resp = requests.patch(
            f"{BASE_URL}/api/employees/{created_employee_id}",
            json=patch_payload,
            headers=headers,
            timeout=TIMEOUT
        )
        assert patch_resp.status_code == 200, f"Expected 200 but got {patch_resp.status_code}"
        patch_data = patch_resp.json()
        assert "employee" in patch_data, "Response missing 'employee'"
        updated_employee = patch_data["employee"]

        # Validate the updated employee details
        assert updated_employee.get("id") == created_employee_id, "Employee id mismatch"
        assert updated_employee.get("name") == create_payload["name"], "Employee name changed unexpectedly"
        assert updated_employee.get("role") == create_payload["role"], "Employee role changed unexpectedly"
        assert updated_employee.get("status") == "Away", "Employee status not updated correctly"
        assert "updatedAt" in updated_employee, "'updatedAt' field missing in updated employee"

        # Step 3: GET /api/employees to verify the employee status update persisted
        get_resp = requests.get(f"{BASE_URL}/api/employees", timeout=TIMEOUT)
        assert get_resp.status_code == 200, f"Expected 200 but got {get_resp.status_code}"
        employees_data = get_resp.json()
        assert "employees" in employees_data and isinstance(employees_data["employees"], list), "Invalid employees data"
        found_employee = next((emp for emp in employees_data["employees"] if emp.get("id") == created_employee_id), None)
        assert found_employee is not None, "Updated employee not found in employee list"
        assert found_employee.get("status") == "Away", "Employee status in list not updated correctly"
    finally:
        # Clean up is not possible as no DELETE endpoint; do nothing
        pass

test_update_employee_status_valid()