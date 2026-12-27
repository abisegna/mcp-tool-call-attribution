// Registro PRIVATO lato applicazione (solo verita di riferimento): lega la richiesta HTTP in ingresso alle tools/call in uscita.
const { AsyncLocalStorage } = require('node:async_hooks');
const fs = require('node:fs');
const http = require('node:http');
const als = new AsyncLocalStorage();
let seq = 0;
const OUT = process.env.LAB_TASK_REGISTER || '/labreg/app_register.jsonl';
const log = o => { try { fs.appendFileSync(OUT, JSON.stringify({ t: Date.now() / 1000, pid: process.pid, ...o }) + '\n'); } catch {} };
const emit = http.Server.prototype.emit;
http.Server.prototype.emit = function (ev, req, res) {
  if (ev !== 'request' || !/\/(chat|conversation|prediction)/.test(req.url || '') || req.method !== 'POST') return emit.apply(this, arguments);
  const store = { inbound: ++seq, url: req.url, session: null, peer_port: req.socket && req.socket.remotePort };
  const push = req.push;
  let body = '';
  req.push = function (chunk, enc) {
    if (chunk) body += chunk.toString();
    else { try { const j = JSON.parse(body); store.session = j.sessionId || j.chatId || null; } catch {}
      if (!store.session) store.session = (/\/conversation\/([0-9a-f]{24})/.exec(req.url) || [])[1] || null; log({ event: 'task_received', ...store }); }
    return push.call(this, chunk, enc);
  };
  return als.run(store, () => emit.apply(this, arguments));
};
// Indipendente dalla libreria HTTP: il client MCP serializza la richiesta nel contesto asincrono del task che la emette
// e decodifica la risposta con JSON.parse (SSE); quest'ultima e l'evento locale di ricezione e decodifica.
const sent = new Map();
const realStringify = JSON.stringify;
JSON.stringify = function (value) {
  const out = realStringify.apply(this, arguments);
  try {
    if (value && typeof value === 'object' && value.jsonrpc === '2.0' && value.method === 'tools/call') {
      const s = als.getStore();
      const rec = { inbound: s ? s.inbound : null, session: s ? s.session : null, rpc_id: value.id, tool: value.params && value.params.name, args: value.params && value.params.arguments };
      const k = String(value.id);
      if (!sent.has(k)) sent.set(k, []);
      sent.get(k).push(rec);
      log({ event: 'tool_send', ...rec });
    }
  } catch {}
  return out;
};
const realParse = JSON.parse;
JSON.parse = function () {
  const v = realParse.apply(this, arguments);
  try {
    if (v && typeof v === 'object' && v.jsonrpc === '2.0' && ('result' in v || 'error' in v)) {
      const q = sent.get(String(v.id));
      if (q && q.length) { const r = q.shift(); log({ event: 'response_decoded_by_client', inbound: r.inbound, session: r.session, rpc_id: r.rpc_id, has_error: 'error' in v, is_error: !!(v.result && v.result.isError) }); }
    }
  } catch {}
  return v;
};
// Riferimento privato per chiamata: porta locale del socket su cui la richiesta MCP viene realmente inviata. Nulla cambia sul filo.
const dc = require('node:diagnostics_channel');
const isMcp = p => String(p) === '9700' || String(p) === '9710';
const who = () => { const s = als.getStore(); return { inbound: s ? s.inbound : null, session: s ? s.session : null }; };
const pending = new WeakMap();
dc.subscribe('undici:request:create', ({ request }) => {
  try { if (isMcp(new URL(request.origin).port)) pending.set(request, { ...who(), method: request.method, lib: 'undici' }); } catch {}
});
dc.subscribe('undici:client:sendHeaders', ({ request, socket }) => {
  const r = pending.get(request);
  if (r) {
    let sid = null; const h = request.headers;
    if (Array.isArray(h)) { for (let i = 0; i < h.length; i += 2) if (String(h[i]).toLowerCase() === 'mcp-session-id') sid = String(h[i + 1]); }
    else sid = (/mcp-session-id:\s*([^\r\n]+)/i.exec(String(h)) || [])[1] || null;
    log({ event: 'http_send', ...r, local_port: socket.localPort, mcp_session: sid });
  }
});
dc.subscribe('http.client.request.start', ({ request }) => {
  try {
    const port = String(request.getHeader('host') || '').split(':')[1];
    if (!isMcp(port)) return;
    const r = { ...who(), method: request.method, lib: 'http' };
    const emitSend = sock => { const go = () => log({ event: 'http_send', ...r, local_port: sock.localPort, mcp_session: request.getHeader('mcp-session-id') || null }); sock.connecting ? sock.once('connect', go) : go(); };
    request.socket ? emitSend(request.socket) : request.once('socket', emitSend);
  } catch {}
});
log({ event: 'hook_loaded' });
