import requests
import websocket
import json
import threading
import time

BASE_URL = "http://localhost:3000"
WS_URL = BASE_URL.replace("http", "ws") + "/ws"
TIMEOUT = 30

def test_websocket_connection_and_events():
    client_name = "test-client-tc009"
    created_employee = None
    ws_messages = []
    ws_connected = threading.Event()
    stop_ws = threading.Event()

    def on_message(ws, message):
        try:
            msg = json.loads(message)
            ws_messages.append(msg)
        except Exception:
            # If message is not JSON, just ignore
            pass

    def on_open(ws):
        ws_connected.set()

    def on_error(ws, error):
        ws_connected.set()  # Unblock in case of error on connect

    def on_close(ws, close_status_code, close_msg):
        stop_ws.set()

    # Start websocket client in separate thread
    def run_ws():
        ws = websocket.WebSocketApp(
            f"{WS_URL}?clientName={client_name}",
            on_message=on_message,
            on_open=on_open,
            on_error=on_error,
            on_close=on_close,
        )
        ws.run_forever()

    ws_thread = threading.Thread(target=run_ws, daemon=True)
    ws_thread.start()

    # Wait for WebSocket connection to open or fail
    if not ws_connected.wait(timeout=TIMEOUT):
        raise AssertionError("WebSocket connection was not established within timeout")

    # Validate connection-state and snapshot messages received on connect
    start_time = time.time()
    connection_state_msg = None
    snapshot_msg = None
    # Wait up to 5 seconds for these 2 messages
    while time.time() - start_time < 5:
        for m in ws_messages:
            if isinstance(m, dict) and "state" in m and m.get("transport") == "ws" and "clientId" in m:
                connection_state_msg = m
            elif isinstance(m, dict) and all(k in m for k in ["employees", "connections", "connectionCount", "connectionHistory"]):
                snapshot_msg = m
        if connection_state_msg and snapshot_msg:
            break
        time.sleep(0.1)

    assert connection_state_msg is not None, "Did not receive connection-state message on WebSocket connect"
    assert connection_state_msg.get("label") == client_name, f"connection-state label expected '{client_name}' but got '{connection_state_msg.get('label')}'"
    assert connection_state_msg.get("state") in ("connecting","connected","ready","online","init") or isinstance(connection_state_msg.get("state"), str), "connection-state state missing or invalid"
    assert connection_state_msg.get("transport") == "ws"

    assert snapshot_msg is not None, "Did not receive snapshot message on WebSocket connect"
    assert isinstance(snapshot_msg.get("employees"), list), "Snapshot missing employees list"
    assert isinstance(snapshot_msg.get("connections"), list), "Snapshot missing connections list"
    assert isinstance(snapshot_msg.get("connectionCount"), int), "Snapshot missing connectionCount"
    assert isinstance(snapshot_msg.get("connectionHistory"), list), "Snapshot missing connectionHistory"

    # Create a new employee to trigger an "employee-updated" broadcast
    employee_payload = {
        "name": "TC009 Employee",
        "role": "Tester",
        "status": "Working"
    }
    try:
        resp = requests.post(f"{BASE_URL}/api/employees", json=employee_payload, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create employee, status code {resp.status_code}"
        created_employee = resp.json().get("employee")
        assert created_employee is not None, "Response missing employee data"
        assert created_employee.get("name") == employee_payload["name"]
        assert created_employee.get("role") == employee_payload["role"]
        # Wait up to 5 seconds for employee-updated message on WS
        start_time = time.time()
        employee_updated_msg = None
        while time.time() - start_time < 5:
            for m in ws_messages:
                if isinstance(m, dict) and m.get("id") == created_employee.get("id") and m.get("name") == created_employee.get("name") and m.get("role") == created_employee.get("role"):
                    employee_updated_msg = m
                    break
            if employee_updated_msg:
                break
            time.sleep(0.1)
        assert employee_updated_msg is not None, "Did not receive employee-updated message for created employee via WebSocket"
    finally:
        # No DELETE endpoint; cannot cleanup employee

        # Close the websocket cleanly
        stop_ws.set()
        # Use a dummy connection to trigger on_close if needed
        try:
            ws_close = websocket.create_connection(f"{WS_URL}?clientName=close-{client_name}", timeout=3)
            ws_close.close()
        except Exception:
            pass

    # Attempt to join websocket thread if still alive (short timeout)
    if ws_thread.is_alive():
        ws_thread.join(timeout=1)

test_websocket_connection_and_events()