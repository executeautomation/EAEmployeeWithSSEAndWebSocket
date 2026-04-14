import requests

def test_get_application_state_success():
    base_url = "http://localhost:3000"
    url = f"{base_url}/api/state"
    timeout = 30
    try:
        response = requests.get(url, timeout=timeout)
        assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
        json_data = response.json()
        # Validate presence and types of required fields
        assert isinstance(json_data, dict), "Response is not a JSON object"
        
        assert "employees" in json_data, "Missing 'employees' key in response"
        assert isinstance(json_data["employees"], list), "'employees' is not a list"
        
        assert "connections" in json_data, "Missing 'connections' key in response"
        assert isinstance(json_data["connections"], list), "'connections' is not a list"
        
        assert "connectionCount" in json_data, "Missing 'connectionCount' key in response"
        assert isinstance(json_data["connectionCount"], int), "'connectionCount' is not an integer"
        
        assert "connectionHistory" in json_data, "Missing 'connectionHistory' key in response"
        assert isinstance(json_data["connectionHistory"], list), "'connectionHistory' is not a list"
        
    except requests.RequestException as e:
        assert False, f"Request to GET /api/state failed: {e}"

test_get_application_state_success()