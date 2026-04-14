const path = require("node:path");
const express = require("express");
const { WebSocketServer } = require("ws");

function createEmployeeApp() {
  const app = express();
  const state = {
    employees: new Map(),
    sseClients: new Map(),
    wsClients: new Map(),
    connectionHistory: [],
    nextEmployeeId: 1,
    nextClientId: 1,
  };

  function now() {
    return new Date().toISOString();
  }

  function serializeEmployee(employee) {
    return {
      id: employee.id,
      name: employee.name,
      role: employee.role,
      status: employee.status,
      updatedAt: employee.updatedAt,
    };
  }

  function snapshotState() {
    const sseConns = Array.from(state.sseClients.values()).map((c) => ({
      clientId: c.clientId,
      label: c.label,
      state: c.state,
      transport: "sse",
      connectedAt: c.connectedAt,
    }));
    const wsConns = Array.from(state.wsClients.values()).map((c) => ({
      clientId: c.clientId,
      label: c.label,
      state: c.state,
      transport: "ws",
      connectedAt: c.connectedAt,
    }));
    return {
      employees: Array.from(state.employees.values()).map(serializeEmployee),
      connections: [...sseConns, ...wsConns],
      connectionCount: state.sseClients.size + state.wsClients.size,
      connectionHistory: state.connectionHistory.slice(-20),
    };
  }

  function recordConnectionEvent(client, status, transport) {
    client.state = status;
    state.connectionHistory.push({
      clientId: client.clientId,
      label: client.label,
      status,
      transport,
      at: now(),
    });
  }

  function sendSse(res, event, data) {
    res.write(`event: ${event}\n`);
    res.write(`data: ${JSON.stringify(data)}\n\n`);
  }

  function sendWs(ws, type, data) {
    if (ws.readyState === ws.OPEN) {
      ws.send(JSON.stringify({ type, data }));
    }
  }

  function broadcast(event, data) {
    for (const client of state.sseClients.values()) {
      sendSse(client.res, event, data);
    }
    for (const client of state.wsClients.values()) {
      sendWs(client.ws, event, data);
    }
  }

  function upsertEmployee(input, existingEmployee) {
    const employee = existingEmployee || {
      id: String(state.nextEmployeeId++),
      createdAt: now(),
    };

    employee.name = input.name ?? employee.name;
    employee.role = input.role ?? employee.role;
    employee.status = input.status ?? employee.status ?? "Working";
    employee.updatedAt = now();
    state.employees.set(employee.id, employee);
    return employee;
  }

  function validateEmployeePayload(body, { partial = false } = {}) {
    const name = body.name?.trim();
    const role = body.role?.trim();
    const status = body.status?.trim();

    if (!partial || body.name !== undefined) {
      if (!name) return "Name is required.";
    }
    if (!partial || body.role !== undefined) {
      if (!role) return "Role is required.";
    }
    if (body.status !== undefined) {
      if (!new Set(["Working", "Away", "Offline"]).has(status)) {
        return "Status must be Working, Away, or Offline.";
      }
    }
    return null;
  }

  app.use(express.json());
  app.use(express.static(path.join(__dirname, "..", "public")));

  app.get("/api/employees", (_req, res) => {
    res.json({ employees: snapshotState().employees });
  });

  app.post("/api/employees", (req, res) => {
    const error = validateEmployeePayload(req.body);
    if (error) { res.status(400).json({ error }); return; }

    const employee = upsertEmployee(req.body);
    const payload = serializeEmployee(employee);
    broadcast("employee-updated", payload);
    res.status(201).json({ employee: payload });
  });

  app.patch("/api/employees/:id", (req, res) => {
    const employee = state.employees.get(req.params.id);
    if (!employee) { res.status(404).json({ error: "Employee not found." }); return; }

    const error = validateEmployeePayload(req.body, { partial: true });
    if (error) { res.status(400).json({ error }); return; }

    upsertEmployee(req.body, employee);
    const payload = serializeEmployee(employee);
    broadcast("employee-updated", payload);
    res.json({ employee: payload });
  });

  app.get("/api/state", (_req, res) => {
    res.json(snapshotState());
  });

  // SSE endpoint
  app.get("/api/events", (req, res) => {
    const client = {
      clientId: String(state.nextClientId++),
      label: req.query.clientName?.toString().trim() || "browser",
      connectedAt: now(),
      state: "connecting",
      res,
    };

    recordConnectionEvent(client, "connecting", "sse");

    res.setHeader("Content-Type", "text/event-stream");
    res.setHeader("Cache-Control", "no-cache, no-transform");
    res.setHeader("Connection", "keep-alive");
    res.flushHeaders();

    state.sseClients.set(client.clientId, client);
    recordConnectionEvent(client, "connected", "sse");

    sendSse(res, "connection-state", {
      clientId: client.clientId,
      label: client.label,
      state: client.state,
      transport: "sse",
    });
    sendSse(res, "snapshot", snapshotState());

    req.on("close", () => {
      if (!state.sseClients.has(client.clientId)) return;
      state.sseClients.delete(client.clientId);
      recordConnectionEvent(client, "disconnected", "sse");
    });
  });

  // Attach WebSocket server to an existing http.Server
  function attachWebSocket(httpServer) {
    const wss = new WebSocketServer({ server: httpServer, path: "/ws" });

    wss.on("connection", (ws, req) => {
      const url = new URL(req.url, "http://localhost");
      const label = url.searchParams.get("clientName")?.trim() || "browser";

      const client = {
        clientId: String(state.nextClientId++),
        label,
        connectedAt: now(),
        state: "connecting",
        ws,
      };

      recordConnectionEvent(client, "connecting", "ws");
      state.wsClients.set(client.clientId, client);
      recordConnectionEvent(client, "connected", "ws");

      sendWs(ws, "connection-state", {
        clientId: client.clientId,
        label,
        state: client.state,
        transport: "ws",
      });
      sendWs(ws, "snapshot", snapshotState());

      ws.on("close", () => {
        if (!state.wsClients.has(client.clientId)) return;
        state.wsClients.delete(client.clientId);
        recordConnectionEvent(client, "disconnected", "ws");
      });
    });

    return wss;
  }

  return { app, state, snapshotState, attachWebSocket };
}

module.exports = { createEmployeeApp };
