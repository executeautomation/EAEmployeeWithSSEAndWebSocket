/**
 * demo-client.js
 * Connects to SSE, WebSocket, and polls /api/state so you can observe
 * all three channels in one terminal while using the app in the browser.
 *
 * Usage:  node demo-client.js [base-url]
 * Defaults to http://localhost:3000
 */

const http = require("node:http");
const { EventEmitter } = require("node:events");
const WebSocket = require("ws");

const BASE = (process.argv[2] || "http://localhost:3000").replace(/\/$/, "");
const WS_BASE = BASE.replace(/^http/, "ws");

// ── ANSI colours ─────────────────────────────────────────────────────────────
const c = {
  reset:  "\x1b[0m",
  bold:   "\x1b[1m",
  dim:    "\x1b[2m",
  cyan:   "\x1b[36m",
  yellow: "\x1b[33m",
  green:  "\x1b[32m",
  red:    "\x1b[31m",
  blue:   "\x1b[34m",
  magenta:"\x1b[35m",
  white:  "\x1b[37m",
};

function tag(label, color) {
  return `${color}${c.bold}[${label.padEnd(6)}]${c.reset}`;
}

function ts() {
  return `${c.dim}${new Date().toLocaleTimeString()}${c.reset}`;
}

function line(label, color, msg) {
  console.log(`${ts()} ${tag(label, color)} ${msg}`);
}

// ── Banner ────────────────────────────────────────────────────────────────────
console.log();
console.log(`${c.bold}${c.white}╔${"═".repeat(50)}╗${c.reset}`);
console.log(`${c.bold}${c.white}║${"  Employee Pulse — Demo Client".padEnd(50)}║${c.reset}`);
console.log(`${c.bold}${c.white}╚${"═".repeat(50)}╝${c.reset}`);
console.log(`${c.dim}  Connecting to: ${BASE}${c.reset}`);
console.log(`${c.dim}  ${"─".repeat(48)}${c.reset}`);
console.log(`${c.cyan}${c.bold}  [SSE   ]${c.reset}${c.dim}  → ${BASE}/api/events${c.reset}`);
console.log(`${c.yellow}${c.bold}  [WS    ]${c.reset}${c.dim}  → ${WS_BASE}/ws${c.reset}`);
console.log(`${c.green}${c.bold}  [STATE ]${c.reset}${c.dim}  → ${BASE}/api/state  (every 4 s)${c.reset}`);
console.log(`${c.dim}  ${"─".repeat(48)}${c.reset}`);
console.log();

// ── SSE client ────────────────────────────────────────────────────────────────
function startSse() {
  let buffer = "";

  function emitBlock(block) {
    const lines = block.split("\n");
    let type = "message";
    const dataLines = [];
    for (const l of lines) {
      if (l.startsWith("event:")) type = l.slice(6).trim();
      else if (l.startsWith("data:")) dataLines.push(l.slice(5).trim());
    }
    if (!dataLines.length) return;

    let data;
    try { data = JSON.parse(dataLines.join("\n")); } catch { return; }

    switch (type) {
      case "connection-state":
        line("SSE", c.cyan, `${c.green}connected${c.reset} as ${c.bold}${data.label}${c.reset} (id=${data.clientId})`);
        break;
      case "snapshot":
        line("SSE", c.cyan, `snapshot — ${c.bold}${data.employees.length}${c.reset} employees, ${c.bold}${data.connectionCount}${c.reset} connections`);
        break;
      case "employee-updated":
        line("SSE", c.cyan,
          `employee-updated  ${c.bold}${data.name}${c.reset} ` +
          `| ${c.dim}role:${c.reset} ${data.role} ` +
          `| ${c.dim}status:${c.reset} ${statusColour(data.status)}`);
        break;
      default:
        line("SSE", c.cyan, `${type}: ${JSON.stringify(data)}`);
    }
  }

  const req = http.get(
    `${BASE}/api/events?clientName=demo-sse`,
    { headers: { Accept: "text/event-stream" } },
    (res) => {
      if (res.statusCode !== 200) {
        line("SSE", c.red, `unexpected status ${res.statusCode}`);
        return;
      }
      res.setEncoding("utf8");
      res.on("data", (chunk) => {
        buffer += chunk;
        const parts = buffer.split("\n\n");
        buffer = parts.pop();
        parts.forEach(emitBlock);
      });
      res.on("end", () => {
        line("SSE", c.red, "stream ended — retrying in 3 s…");
        setTimeout(startSse, 3000);
      });
    },
  );

  req.on("error", (err) => {
    line("SSE", c.red, `error: ${err.message} — retrying in 3 s…`);
    setTimeout(startSse, 3000);
  });
}

// ── WebSocket client ──────────────────────────────────────────────────────────
function startWs() {
  const ws = new WebSocket(`${WS_BASE}/ws?clientName=demo-ws`);

  ws.on("open", () => {
    // connection-state event will confirm; just mark transport open
  });

  ws.on("message", (raw) => {
    let msg;
    try { msg = JSON.parse(raw.toString()); } catch { return; }
    const { type, data } = msg;

    switch (type) {
      case "connection-state":
        line("WS", c.yellow, `${c.green}connected${c.reset} as ${c.bold}${data.label}${c.reset} (id=${data.clientId}, transport=${data.transport})`);
        break;
      case "snapshot":
        line("WS", c.yellow, `snapshot — ${c.bold}${data.employees.length}${c.reset} employees, ${c.bold}${data.connectionCount}${c.reset} connections`);
        break;
      case "employee-updated":
        line("WS", c.yellow,
          `employee-updated  ${c.bold}${data.name}${c.reset} ` +
          `| ${c.dim}role:${c.reset} ${data.role} ` +
          `| ${c.dim}status:${c.reset} ${statusColour(data.status)}`);
        break;
      default:
        line("WS", c.yellow, `${type}: ${JSON.stringify(data)}`);
    }
  });

  ws.on("error", (err) => {
    line("WS", c.red, `error: ${err.message}`);
  });

  ws.on("close", () => {
    line("WS", c.red, "disconnected — retrying in 3 s…");
    setTimeout(startWs, 3000);
  });
}

// ── State poller ──────────────────────────────────────────────────────────────
function pollState() {
  http.get(`${BASE}/api/state`, { headers: { Accept: "application/json" } }, (res) => {
    let body = "";
    res.setEncoding("utf8");
    res.on("data", (d) => { body += d; });
    res.on("end", () => {
      let data;
      try { data = JSON.parse(body); } catch { return; }

      const empList = data.employees.length
        ? data.employees.map((e) => `${c.bold}${e.name}${c.reset}(${statusColour(e.status)})`).join(", ")
        : `${c.dim}none${c.reset}`;

      const connList = data.connections.length
        ? data.connections.map((conn) =>
            `${c.bold}${conn.label}${c.reset}/${c.dim}${conn.transport || "?"}${c.reset}`
          ).join(", ")
        : `${c.dim}none${c.reset}`;

      line("STATE", c.green,
        `connections: ${c.bold}${data.connectionCount}${c.reset} [${connList}]  ` +
        `employees: ${c.bold}${data.employees.length}${c.reset} [${empList}]`);
    });
  }).on("error", (err) => {
    line("STATE", c.red, `poll error: ${err.message}`);
  });
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function statusColour(status) {
  const map = { Working: c.green, Away: c.yellow, Offline: c.red };
  return `${map[status] || ""}${status}${c.reset}`;
}

// ── Boot ──────────────────────────────────────────────────────────────────────
startSse();
startWs();
pollState();
setInterval(pollState, 4000);

process.on("SIGINT", () => {
  console.log(`\n${c.dim}Demo client stopped.${c.reset}\n`);
  process.exit(0);
});
