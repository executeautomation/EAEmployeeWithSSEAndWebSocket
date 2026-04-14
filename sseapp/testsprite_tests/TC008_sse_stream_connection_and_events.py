import threading
import time
import requests
import sseclient
import json

BASE_URL = "http://localhost:3000"
TIMEOUT = 30


def test_sse_stream_connection_and_events():
    # Helper to create an employee
    def create_employee(name, role, status=None):
        payload = {"name": name, "role": role}
        if status:
            payload["status"] = status
        resp = requests.post(f"{BASE_URL}/api/employees", json=payload, timeout=TIMEOUT)
        resp.raise_for_status()
        assert resp.status_code == 201
        employee = resp.json().get("employee")
        assert employee is not None
        assert employee["name"] == name
        assert employee["role"] == role
        assert "id" in employee
        return employee

    # Since there is no DELETE endpoint, we don't remove created employees

    # Container for received SSE events
    sse_events = []

    def sse_listen(client_name, stop_event):
        url = f"{BASE_URL}/api/events?clientName={client_name}"
        with requests.get(url, stream=True, timeout=TIMEOUT, headers={"Accept": "text/event-stream"}) as resp:
            resp.raise_for_status()
            assert resp.status_code == 200
            assert resp.headers.get("content-type").startswith("text/event-stream")
            client = sseclient.SSEClient(resp)
            for event in client.events():
                sse_events.append(event)
                if stop_event.is_set():
                    break

    stop_event = threading.Event()
    client_name = "Alice-TestTC008"

    # Start SSE client listener in a thread
    listener_thread = threading.Thread(target=sse_listen, args=(client_name, stop_event), daemon=True)
    listener_thread.start()

    try:
        # Wait until at least two events received: connection-state and snapshot
        timeout = time.time() + 5
        received_connection_state = False
        received_snapshot = False
        while time.time() < timeout and not (received_connection_state and received_snapshot):
            time.sleep(0.1)
            for ev in sse_events:
                if ev.event == "connection-state":
                    # Validate connection-state event data
                    try:
                        data = json.loads(ev.data)
                        assert "clientId" in data
                        assert data.get("label") == client_name
                        assert data.get("state") in ("connected", "reconnected")
                        assert data.get("transport") == "sse"
                        received_connection_state = True
                    except Exception:
                        pass
                elif ev.event == "snapshot":
                    try:
                        data = json.loads(ev.data)
                        assert "employees" in data
                        assert "connections" in data
                        assert "connectionCount" in data
                        assert "connectionHistory" in data
                        received_snapshot = True
                    except Exception:
                        pass

        assert received_connection_state, "Did not receive connection-state event within timeout"
        assert received_snapshot, "Did not receive snapshot event within timeout"

        # Clear events captured so far before employee creation
        sse_events.clear()

        # Create a new employee to trigger employee-updated event broadcast
        new_employee = create_employee("Sam-TestTC008", "Designer")

        # Wait for employee-updated event that matches created employee
        timeout_emp = time.time() + 5
        received_employee_updated = False
        while time.time() < timeout_emp and not received_employee_updated:
            time.sleep(0.1)
            for ev in sse_events:
                if ev.event == "employee-updated":
                    try:
                        data = json.loads(ev.data)
                        if data.get("id") == new_employee["id"]:
                            assert data["name"] == new_employee["name"]
                            assert data["role"] == new_employee["role"]
                            assert "updatedAt" in data
                            received_employee_updated = True
                            break
                    except Exception:
                        pass

        assert received_employee_updated, "Did not receive employee-updated event after employee creation"

    finally:
        # Signal SSE client thread to stop and wait for it
        stop_event.set()
        listener_thread.join(timeout=2)


test_sse_stream_connection_and_events()