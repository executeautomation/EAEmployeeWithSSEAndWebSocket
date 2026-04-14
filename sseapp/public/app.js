const employees = new Map();
const employeesRoot = document.querySelector("#employees");
const employeeCount = document.querySelector("#employeeCount");
const connectionState = document.querySelector("#connectionState");
const employeeTemplate = document.querySelector("#employeeTemplate");
const employeeForm = document.querySelector("#employeeForm");
const btnSse = document.querySelector("#btnSse");
const btnWs = document.querySelector("#btnWs");

// Current active transport — holds { type, close }
let activeTransport = null;

function renderEmployees() {
  employeesRoot.replaceChildren();

  const cards = Array.from(employees.values())
    .sort((a, b) => a.name.localeCompare(b.name))
    .map((employee) => {
      const fragment = employeeTemplate.content.cloneNode(true);
      fragment.querySelector(".employee-name").textContent = employee.name;
      fragment.querySelector(".employee-role").textContent = employee.role;
      fragment.querySelector(".employee-status").textContent = employee.status;

      for (const button of fragment.querySelectorAll("button[data-status]")) {
        button.addEventListener("click", async () => {
          const response = await fetch(`/api/employees/${employee.id}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: button.dataset.status }),
          });
          if (!response.ok) window.alert("Unable to update employee status.");
        });
      }

      return fragment;
    });

  employeesRoot.append(...cards);
  employeeCount.textContent = `${employees.size} ${employees.size === 1 ? "person" : "people"}`;
}

function upsertEmployee(employee) {
  employees.set(employee.id, employee);
  renderEmployees();
}

function setConnectionState(label) {
  connectionState.textContent = label;
}

// ── SSE transport ────────────────────────────────────────────────────────────

function connectSSE() {
  if (activeTransport) activeTransport.close();
  setConnectionState("SSE: Connecting…");

  const stream = new EventSource("/api/events");

  stream.addEventListener("open", () => setConnectionState("SSE: Connected"));
  stream.addEventListener("error", () => setConnectionState("SSE: Reconnecting…"));

  stream.addEventListener("connection-state", (event) => {
    const payload = JSON.parse(event.data);
    setConnectionState(`SSE: ${payload.state}`);
  });

  stream.addEventListener("employee-updated", (event) => {
    upsertEmployee(JSON.parse(event.data));
  });

  stream.addEventListener("snapshot", (event) => {
    JSON.parse(event.data).employees.forEach(upsertEmployee);
  });

  activeTransport = { type: "sse", close: () => stream.close() };
  setToggleActive("sse");
}

// ── WebSocket transport ──────────────────────────────────────────────────────

function connectWebSocket() {
  if (activeTransport) activeTransport.close();
  setConnectionState("WS: Connecting…");

  const wsUrl = `ws://${location.host}/ws`;
  const ws = new WebSocket(wsUrl);

  ws.addEventListener("open", () => setConnectionState("WS: Connected"));
  ws.addEventListener("error", () => setConnectionState("WS: Error"));
  ws.addEventListener("close", () => setConnectionState("WS: Disconnected"));

  ws.addEventListener("message", (event) => {
    const { type, data } = JSON.parse(event.data);

    if (type === "connection-state") {
      setConnectionState(`WS: ${data.state}`);
    } else if (type === "employee-updated") {
      upsertEmployee(data);
    } else if (type === "snapshot") {
      data.employees.forEach(upsertEmployee);
    }
  });

  activeTransport = { type: "ws", close: () => ws.close() };
  setToggleActive("ws");
}

function setToggleActive(type) {
  btnSse.classList.toggle("active", type === "sse");
  btnWs.classList.toggle("active", type === "ws");
}

// ── Form ─────────────────────────────────────────────────────────────────────

employeeForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = Object.fromEntries(new FormData(employeeForm).entries());
  const response = await fetch("/api/employees", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) { window.alert("Unable to add employee."); return; }

  employeeForm.reset();
  document.querySelector("#status").value = "Working";
});

btnSse.addEventListener("click", connectSSE);
btnWs.addEventListener("click", connectWebSocket);

// Boot with SSE
connectSSE();
