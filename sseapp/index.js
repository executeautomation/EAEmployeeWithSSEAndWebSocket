const http = require("node:http");
const { createEmployeeApp } = require("./src/createEmployeeApp");

const port = Number(process.env.PORT || 3000);
const { app, attachWebSocket } = createEmployeeApp();
const server = http.createServer(app);
attachWebSocket(server);

server.listen(port, () => {
  console.log(`Employee app listening on http://localhost:${port}`);
  console.log(`  SSE  → http://localhost:${port}/api/events`);
  console.log(`  WS   → ws://localhost:${port}/ws`);
});
