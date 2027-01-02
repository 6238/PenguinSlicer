// The engine reaches no network: every request goes to the front server as a message
// (seams/transport.js). Loaded before anything else by main.js and by each thread of the geometry
// pool, this takes away what Node gives every program to reach it with. No file the engine loads
// imports a module that could (tests/engine/no-network.test.js).
for (const name of ['fetch', 'WebSocket', 'EventSource']) delete globalThis[name];
