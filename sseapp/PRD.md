# Product Requirements Document — Employee Pulse

## Overview

**Employee Pulse** is a lightweight, real-time employee status board. It allows teams to add employees and track their availability (Working / Away / Offline) with live updates pushed to all connected clients simultaneously. The application demonstrates dual real-time transport support: Server-Sent Events (SSE) and WebSockets.

---

## Goals

- Provide a single-page dashboard where team members can view and update employee statuses in real time.
- Support two real-time transports (SSE and WebSocket) so clients can choose the most appropriate channel.
- Keep the server stateless between restarts (in-memory state) for simplicity and fast iteration.

## Non-Goals

- Persistent storage / database integration.
- Authentication or authorization.
- Multi-room or multi-tenant support.
- Mobile-native applications.

---

## Users

| Persona | Description |
|---|---|
| **Team Member** | Views the live employee board in a browser, adds colleagues, and updates statuses. |
| **Developer / Integrator** | Connects programmatically via SSE or WebSocket to consume real-time events (e.g., `demo-client.js`). |

---

## Features

### 1. Employee Management

| ID | Requirement |
|---|---|
| F-01 | A user can add an employee with a **name**, **role**, and initial **status**. |
| F-02 | Name and role are required fields; submitting without them returns a 400 error. |
| F-03 | Status must be one of `Working`, `Away`, or `Offline`; defaults to `Working` on creation. |
| F-04 | A user can update any employee's status using the action buttons on their card. |
| F-05 | Employee cards are sorted alphabetically by name. |
| F-06 | The employee count badge updates automatically when the list changes. |

### 2. Real-Time Updates

| ID | Requirement |
|---|---|
| F-07 | Every connected client (SSE or WS) receives a `snapshot` event immediately upon connection containing the current employee list and connection metadata. |
| F-08 | When an employee is created or updated, an `employee-updated` event is broadcast to **all** connected clients. |
| F-09 | Each client receives a `connection-state` event confirming its client ID, label, and transport type. |
| F-10 | The connection history retains the last 20 connect/disconnect events. |

### 3. SSE Transport

| ID | Requirement |
|---|---|
| F-11 | The server exposes `GET /api/events` as an SSE endpoint. |
| F-12 | Clients may pass `?clientName=<label>` to identify themselves in the connection log. |
| F-13 | The browser UI defaults to SSE on page load. |
| F-14 | The connection state badge reflects `Connecting…`, `Connected`, or `Reconnecting…`. |

### 4. WebSocket Transport

| ID | Requirement |
|---|---|
| F-15 | The server exposes a WebSocket endpoint at `ws://<host>/ws`. |
| F-16 | Clients may pass `?clientName=<label>` as a query parameter when opening the connection. |
| F-17 | The browser UI allows switching to WebSocket via a transport toggle button. |
| F-18 | The connection state badge reflects `Connecting…`, `Connected`, `Error`, or `Disconnected`. |

### 5. State Inspection API

| ID | Requirement |
|---|---|
| F-19 | `GET /api/employees` returns the full list of current employees. |
| F-20 | `GET /api/state` returns a snapshot including employees, active connections, connection count, and recent connection history. |

### 6. Demo / Developer Client

| ID | Requirement |
|---|---|
| F-21 | A CLI demo client (`demo-client.js`) connects simultaneously via SSE, WebSocket, and periodic polling of `/api/state`. |
| F-22 | The demo client accepts an optional base URL argument (defaults to `http://localhost:3000`). |
| F-23 | Output is colour-coded by transport channel for readability. |
| F-24 | The state poller runs every 4 seconds and can be stopped with `Ctrl+C`. |

---

## API Reference

### REST Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/employees` | List all employees |
| `POST` | `/api/employees` | Create a new employee |
| `PATCH` | `/api/employees/:id` | Partially update an employee (name, role, and/or status) |
| `GET` | `/api/state` | Full application snapshot (employees + connections + history) |
| `GET` | `/api/events` | SSE stream |

### WebSocket

| Path | Description |
|---|---|
| `/ws` | WebSocket connection endpoint |

### Event Types (SSE & WebSocket)

| Event | Direction | Payload |
|---|---|---|
| `connection-state` | Server → Client | `{ clientId, label, state, transport }` |
| `snapshot` | Server → Client | `{ employees[], connections[], connectionCount, connectionHistory[] }` |
| `employee-updated` | Server → Client (broadcast) | `{ id, name, role, status, updatedAt }` |

---

## Data Models

### Employee

```json
{
  "id": "1",
  "name": "Jane Smith",
  "role": "Engineer",
  "status": "Working",
  "updatedAt": "2026-04-14T20:00:00.000Z"
}
```

### Connection

```json
{
  "clientId": "2",
  "label": "browser",
  "state": "connected",
  "transport": "sse",
  "connectedAt": "2026-04-14T20:00:00.000Z"
}
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Runtime | Node.js (CommonJS) |
| Server framework | Express 5 |
| Real-time (WS) | `ws` library |
| Real-time (SSE) | Native HTTP / Express response streaming |
| Frontend | Vanilla HTML, CSS, JavaScript (no build step) |

---

## Constraints & Assumptions

- State is **in-memory only**; all data is lost on server restart.
- The server supports a single instance (no clustering or shared state).
- The application targets modern browsers that support the native `EventSource` and `WebSocket` APIs.
- No rate limiting or input sanitisation beyond trimming whitespace and validating required fields.

---

## Future Considerations

- Persist employee data to a database (e.g., SQLite, PostgreSQL).
- Add authentication so only authorised users can modify employee records.
- Support deleting employees.
- Add a notifications/audit trail panel to the UI.
- Horizontal scaling with a pub/sub layer (e.g., Redis) to synchronise state across server instances.
- Unit and integration test coverage for the REST API and broadcast logic.
