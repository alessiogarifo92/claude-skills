const view = document.getElementById("view");
let S = null;                 // last /api/state
let talk = [];                // chat shown on screen
let asking = false;
const busy = new Set();       // device ids with something running
const KIND = { tv: "TV", tablet: "Tablet", phone: "Telefono" };

// ---------- small helpers. Text always goes through textContent, never innerHTML.
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k in el && k !== "list") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat().filter((x) => x != null && x !== false));
  return el;
}
function icon(name) {
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg"), u = document.createElementNS(ns, "use");
  u.setAttribute("href", "#i-" + name); s.setAttribute("aria-hidden", "true"); s.append(u);
  return s;
}
async function api(path, body) {
  let r;
  try {
    r = await fetch("/api/" + path, body === undefined ? {} : { method: "POST", body: JSON.stringify(body) });
  } catch { throw new Error("Casa non è attiva. Riaprila dall'icona sulla schermata Home."); }
  if (r.status === 401) throw new Error("Accesso scaduto. Riapri l'app dall'icona Casa.");
  const data = await r.json();
  if (!r.ok) throw new Error(data.error);
  return data;
}
let toastTimer;
function toast(text) {
  const t = document.getElementById("toast");
  t.textContent = text; t.classList.add("on");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on"), Math.max(3000, text.length * 65));
}
function confirmStep(title, text, yes) {
  const d = document.getElementById("confirm");
  d.querySelector("h2").textContent = title; d.querySelector("p").textContent = text;
  d.querySelector(".main").textContent = yes; d.returnValue = "";
  d.showModal();
  return new Promise((done) => {
    d.onclick = (e) => { if (e.target.value) d.close(e.target.value); else if (e.target === d) d.close("no"); };
    d.onclose = () => done(d.returnValue === "yes");
  });
}
const go = (hash) => { location.hash = hash; };
const dev = (id) => S.devices.find((d) => d.id === id);
const gb = (kb) => (kb / 1048576).toLocaleString("it-IT", { maximumFractionDigits: 1 }) + " GB";
function ago(sec) {
  const m = Math.round((Date.now() / 1000 - sec) / 60);
  if (m < 2) return "adesso";
  if (m < 60) return `${m} minuti fa`;
  if (m < 1440) return m < 120 ? "un'ora fa" : `${Math.round(m / 60)} ore fa`;
  return m < 2880 ? "ieri" : `${Math.round(m / 1440)} giorni fa`;
}
// org.videolan.vlc -> "vlc": adb does not give app names, so show the most telling part.
const NAMES = { "com.netflix.ninja": "Netflix", "com.netflix.mediaclient": "Netflix", "com.disney.disneyplus": "Disney+", "com.spotify.music": "Spotify", "com.spotify.tv.android": "Spotify", "com.whatsapp": "WhatsApp", "com.crunchyroll.crunchyroid": "Crunchyroll", "it.rainet.androidtv": "RaiPlay", "com.amazon.amazonvideo.livingroom": "Prime Video", "com.instagram.android": "Instagram" };
function appName(p) {
  if (NAMES[p]) return NAMES[p];
  const dull = /^(com|org|net|it|nl|io|tv|app|apps|android|androidtv|mobile|client|main|free|lite)$/;
  const best = p.split(".").filter((x) => !dull.test(x)).pop() || p;
  return best[0].toUpperCase() + best.slice(1).replaceAll("_", " ");
}

// ---------- operations
async function refresh(draw = true) {
  try { S = await api("state"); } catch (e) { if (!S) return fatal(e.message); toast(e.message); return; }
  if (draw) render();
}
async function work(id, fn) {
  if (busy.has(id)) return;
  busy.add(id); render();
  try { const text = await fn(); if (text) toast(text); }
  catch (e) { toast(e.message); }
  finally { busy.delete(id); await refresh(); }
}
const scan = (id) => work(id, async () => { await api(`devices/${id}/scan`, {}); });
async function act(id, action, pkg) {
  const a = S.actions[action], d = dev(id);
  if (!(await confirmStep(`${a.label}${pkg ? ": " + appName(pkg) : ""}`, `${d.name}. ${a.note}`, a.label))) return;
  await work(id, async () => {
    const { text } = await api(`devices/${id}/action`, { action, package: pkg });
    if (action !== "reboot") await api(`devices/${id}/scan`, {});
    appsCache.delete(id);
    return text;
  });
}

// ---------- screens
const top = (title, back, extra) => h("header", { className: "top" },
  back && h("button", { className: "icon", "aria-label": "Indietro", onclick: () => history.length > 1 ? history.back() : go("") }, icon("back")),
  h("h1", {}, title), extra);

function status(d) {
  if (busy.has(d.id)) return "Controllo in corso";
  if (!d.online) return "Scollegato";
  if (!d.scan) return "Da controllare";
  const warn = d.scan.findings.filter((f) => f.level === "warn").length;
  if (warn) return warn === 1 ? "1 cosa da sistemare" : `${warn} cose da sistemare`;
  return d.scan.findings.length ? "Bene, un consiglio" : "Tutto bene";
}
function silhouette(d) {
  return h("button", { className: `dev ${d.kind}${d.online ? "" : " off"}${busy.has(d.id) ? " busy" : ""}`, onclick: () => go("d/" + d.id) },
    h("span", { className: "screen" }, h("b", {}, d.name),
      h("small", {}, status(d), d.online && d.scan?.disk_free && d.kind !== "phone" ? h("span", {}, h("br"), gb(d.scan.disk_free) + " liberi") : null)));
}
function askBar(device) {
  const input = h("input", { name: "q", placeholder: device ? `Chiedi a Claude: ${device.name}` : "Chiedi a Claude", "aria-label": "Domanda per Claude", autocomplete: "off", enterKeyHint: "send", maxLength: 4000 });
  return h("div", { className: "ask" }, h("form", { onsubmit: (e) => { e.preventDefault(); if (input.value.trim() && !asking) { ask(input.value.trim(), device?.id); input.value = ""; } } },
    input, h("button", { className: "main", "aria-label": "Invia", disabled: asking }, icon("send"))));
}
function proposalNotes(only) {
  const rows = S.proposals.filter((p) => !only || p.device === only);
  if (!rows.length) return null;
  const answer = async (p, approve) => {
    if (approve && p.action === "reboot" && !(await confirmStep("Riavvia", `${p.name}. ${S.actions.reboot.note}`, "Riavvia"))) return;
    S.proposals = S.proposals.filter((x) => x.id !== p.id);
    await work(p.device, async () => (await api("proposals/" + p.id, { approve })).text);
  };
  return h("section", {}, h("h2", {}, "Claude propone"), rows.map((p) => h("div", { className: "note" },
    h("b", {}, `${S.actions[p.action].label}${p.package ? " " + appName(p.package) : ""}, ${p.name}`), h("p", {}, p.reason), h("p", { className: "soft" }, S.actions[p.action].note),
    h("div", { className: "row" }, h("button", { className: "main", onclick: () => answer(p, true) }, "Esegui"), h("button", { className: "quiet", onclick: () => answer(p, false) }, "Lascia com'è")))));
}

const noClaude = () => h("p", { className: "soft" }, "Non trovo Claude Code su questo telefono: i controlli funzionano, le domande no.");
const questions = (list) => h("div", { className: "chips" }, list.map((q) => h("button", { className: "link", disabled: asking, onclick: () => ask(q) }, q)));
const reopen = () => talk.length ? h("div", { className: "gap" }, h("button", { className: "quiet", onclick: () => go("chat") }, asking ? "Claude sta lavorando" : "Riapri la conversazione")) : null;

function home() {
  const tvs = S.devices.filter((d) => d.kind === "tv"), rest = S.devices.filter((d) => d.kind !== "tv");
  const shelves = [...tvs.map((d) => [d])];
  for (let i = 0; i < rest.length; i += 2) shelves.push(rest.slice(i, i + 2));
  const off = S.devices.filter((d) => !d.online), on = S.devices.filter((d) => d.online);
  if (!S.devices.length) return [top("Casa"), h("p", { className: "soft" }, "Collega la TV o il tablet: poi li controlli e li sistemi da qui."),
    h("div", { className: "shelf" }, h("button", { className: "dev tv off", onclick: () => go("add") }, h("span", { className: "screen" }, h("b", {}, "La tua TV"), h("small", {}, "Non ancora collegata")))),
    h("div", { className: "gap" }, h("button", { className: "main wide", onclick: () => go("add") }, "Collega un dispositivo")), S.problem && h("p", { className: "warn" }, S.problem),
    S.claude ? h("section", {}, h("h2", {}, "Puoi già chiedere"), questions(["Come accendo Debug wireless sulla TV?", "Cosa puoi fare per me?"])) : h("div", { className: "gap" }, noClaude()), reopen(), S.claude && askBar()];
  return [top("Casa", false, h("button", { className: "icon", "aria-label": "Collega un dispositivo", onclick: () => go("add") }, icon("plus"))),
    S.problem && h("p", { className: "warn" }, S.problem),
    shelves.map((row) => h("div", { className: "shelf" }, row.map(silhouette))),
    h("div", { className: "row gap" },
      on.length ? h("button", { className: "main", disabled: busy.size > 0, onclick: () => on.forEach((d) => scan(d.id)) }, "Controlla tutto") : null,
      off.length ? h("button", { className: on.length ? "quiet" : "main", disabled: busy.size > 0, onclick: () => off.forEach((d) => work(d.id, async () => { await api(`devices/${d.id}/connect`, {}); })) }, "Ricollega") : null),
    proposalNotes(),
    S.claude ? h("section", {}, h("h2", {}, "Puoi chiedere"), questions([tvs[0] && "Perché la TV è lenta?", "Quali app non uso da mesi?", "Cosa occupa più spazio?"].filter(Boolean)))
      : noClaude(),
    reopen(),
    S.history.length ? h("section", {}, h("h2", {}, "Ultime modifiche"), historyList(S.history.slice(0, 5))) : null,
    S.claude && askBar()];
}
function historyList(rows) {
  return h("ul", { className: "list" }, rows.map((r) => h("li", {}, h("div", {}, h("b", {}, S.actions[r.action]?.label || r.action), h("div", { className: "soft" }, `${r.name}, ${ago(r.at)}${r.ok ? "" : ", non riuscita"}. ${r.undo?.package ? appName(r.undo.package) : r.detail}`)),
    r.undo && dev(r.device) ? h("button", { className: "quiet", onclick: () => act(r.device, r.undo.action, r.undo.package) }, "Annulla") : null)));
}

const appsCache = new Map();
function device(id) {
  const d = dev(id);
  if (!d) return [top("Dispositivo", true), h("p", {}, "Non c'è più.")];
  const s = d.scan, running = busy.has(id);
  const fact = (k, v) => v == null ? [] : [h("dt", {}, k), h("dd", {}, v)];
  const buttons = Object.entries(S.actions).filter(([k, a]) => !a.app && k !== "normal_animations" && !s?.findings.some((f) => f.action === k) && !(d.host && (k === "reboot" || k === "free_memory")));
  return [top(d.name, true),
    h("p", { className: "soft" }, running ? "Ci sto lavorando…" : d.online ? (s ? `Controllato ${ago(s.at)}` : "Collegato, mai controllato") : "Scollegato. Accendilo e controlla che Debug wireless sia attivo: si spegne a ogni riavvio."),
    h("div", { className: "row gap" }, h("button", { className: "main", disabled: running, onclick: () => scan(id) }, d.online ? "Controlla adesso" : "Ricollega e controlla")),
    proposalNotes(id),
    s && [h("h2", {}, s.findings.length ? "Da fare" : "Tutto bene"),
      s.findings.length ? h("ul", { className: "list" }, s.findings.map((f) => h("li", {}, h("div", { className: f.level === "warn" ? "warn" : "" }, f.text),
        f.action && !(d.host && (f.action === "reboot" || f.action === "free_memory")) ? h("button", { className: "quiet", disabled: running, onclick: () => act(id, f.action) }, S.actions[f.action].label) : null))) : h("p", {}, "Nessun problema trovato in questo controllo."),
      h("dl", { className: "facts" }, fact("Modello", s.model), fact("Android", s.android), fact("Spazio", s.disk_free && `${gb(s.disk_free)} liberi su ${gb(s.disk_total)}`),
        fact("Memoria", s.mem_free && `${gb(s.mem_free)} liberi su ${gb(s.mem_total)}`), fact("Batteria", s.battery && `${s.battery}%${s.battery_temp ? `, ${Math.round(s.battery_temp)} °C` : ""}`), fact("Acceso da", s.uptime_days < 1 ? "meno di un giorno" : `${Math.round(s.uptime_days)} giorni`), fact("App", `${s.apps} installate da te`))],
    h("h2", {}, "Pulizia"),
    h("ul", { className: "list" }, buttons.map(([k, a]) => h("li", {}, h("div", {}, h("b", {}, a.label), h("div", { className: "soft" }, a.note)), h("button", { className: "quiet", disabled: running, onclick: () => act(id, k) }, "Avvia"))),
      h("li", {}, h("div", {}, h("b", {}, "App"), h("div", { className: "soft" }, "Vedi quali non usi e mettile a riposo.")), h("button", { className: "quiet", onclick: () => go("apps/" + id) }, "Vedi"))),
    h("div", { className: "gap" }, h("button", { className: "link", onclick: async () => { if (await confirmStep("Rimuovi " + d.name, "Lo tolgo da questa app. Sul dispositivo non cambia nulla.", "Rimuovi")) { try { await api(`devices/${id}/remove`, {}); } catch (e) { toast(e.message); } go(""); refresh(); } } }, "Rimuovi dall'app")),
    S.claude && askBar(d)];
}

function apps(id) {
  const d = dev(id), rows = appsCache.get(id);
  if (!d) return device(id);
  if (!rows) {
    api(`devices/${id}/apps`, {}).then((r) => { appsCache.set(id, r.apps); render(); }, (e) => { toast(e.message); go("d/" + id); });
    return [top(`App su ${d.name}`, true), h("p", { className: "soft" }, "Leggo le app…")];
  }
  const line = (a) => h("li", {}, h("div", {}, h("b", {}, appName(a.package)), h("div", { className: "soft" }, a.off ? "A riposo" : a.days == null ? "Ultimo uso sconosciuto" : a.days < 1 ? "Usata oggi" : a.days === 1 ? "Usata ieri" : `Non usata da ${a.days} giorni`), h("div", { className: "soft" }, a.package)),
    a.protected ? h("span", { className: "soft" }, "Protetta") : h("button", { className: "quiet", disabled: busy.has(id), onclick: () => act(id, a.off ? "enable_app" : "disable_app", a.package) }, a.off ? "Riattiva" : "A riposo"));
  return [top(`App su ${d.name}`, true), h("p", { className: "soft" }, "Prima quelle che non usi da più tempo. A riposo vuol dire spenta: dati e accessi restano."), h("br"), rows.length ? h("ul", { className: "list" }, rows.map(line)) : h("p", {}, "Nessuna app installata da te.")];
}

// ---------- add a device
let wiz = null, poll = null;
const GUIDE = {
  tv: { name: "TV", title: "TV con Google TV o Android TV", hint: "Xiaomi, Sony, TCL, Philips…", dev: ["Apri Impostazioni, poi Sistema, poi Informazioni.", "Vai su Build del sistema operativo Android TV e premi OK 7 volte.", "Torna in Sistema e apri Opzioni sviluppatore."] },
  tablet: { name: "Tablet", title: "Tablet Samsung", hint: "Galaxy Tab", dev: ["Apri Impostazioni, poi Info sul tablet, poi Informazioni software.", "Tocca Numero build 7 volte.", "Torna in Impostazioni e apri Opzioni sviluppatore, in fondo."] },
  phone: { name: "Telefono", title: "Telefono Android", hint: "Samsung e altri", dev: ["Apri Impostazioni, poi Info sul telefono, poi Informazioni software.", "Tocca Numero build 7 volte.", "Torna in Impostazioni e apri Opzioni sviluppatore, in fondo."] },
};
function add() {
  if (!wiz) return [top("Cosa colleghi?", true), h("div", { className: "kinds" }, Object.entries(GUIDE).map(([k, g]) => h("button", { onclick: () => { wiz = { kind: k, step: 1 }; render(); } }, h("span", {}, h("b", {}, g.title), h("span", { className: "soft" }, g.hint)), icon("next")))),
    h("h2", {}, "Altri apparecchi"), h("p", { className: "soft" }, "TV Samsung e LG, elettrodomestici SmartThings, iPhone e iPad non si possono ancora collegare: non usano Android.")];
  const g = GUIDE[wiz.kind];
  if (wiz.step === 1) return [top("Attiva il collegamento", true), h("p", { className: "soft" }, "Fallo sul dispositivo, collegato allo stesso Wi-Fi del telefono."),
    h("ol", { className: "steps" }, [...g.dev, "Accendi Debug wireless e conferma con Consenti."].map((x) => h("li", {}, x))),
    h("button", { className: "main wide", onclick: () => { wiz.step = 2; render(); } }, "Fatto, avanti"),
    h("button", { className: "link", onclick: () => { wiz.step = 3; render(); } }, "Era già collegato a questo telefono")];
  const name = h("input", { name: "name", value: wiz.name ?? g.name, maxLength: 30, required: true, autocomplete: "off", oninput: (e) => { wiz.name = e.target.value; } });
  const field = (key, props) => h("input", { name: key, value: wiz[key] ?? "", autocomplete: "off", oninput: (e) => { wiz[key] = e.target.value; }, ...props });
  const submit = (path, body) => async (e) => {
    e.preventDefault(); if (wiz.busy) return;
    wiz.busy = true; render();
    try { const { id } = await api(path, body()); wiz = null; await refresh(false); history.replaceState(null, "", "#d/" + id); scan(id); }
    catch (err) { if (wiz) wiz.busy = false; toast(err.message); await refresh(); }
  };
  if (wiz.step === 3) return [top("Già collegato", true), h("p", { className: "soft" }, "Leggi il numero in Debug wireless, sotto Indirizzo IP e porta. Serve solo la parte prima dei due punti."),
    h("form", { onsubmit: submit("add", () => ({ kind: wiz.kind, name: name.value, ip: (wiz.ip || "").split(":")[0].trim() })) }, h("label", {}, "Nome", name), h("label", {}, "Indirizzo IP", field("ip", { placeholder: "192.168.1.95", inputMode: "decimal", required: true })),
      h("button", { className: "main wide", disabled: wiz.busy }, wiz.busy ? "Lo cerco, può volerci un minuto…" : "Collega"))];
  const f = wiz.found;
  return [top("Scrivi il codice", true),
    h("ol", { className: "steps" }, h("li", {}, "In Debug wireless tocca Associa dispositivo con codice di associazione."), h("li", {}, "Lascia aperta quella schermata e copia qui il codice di 6 cifre.")),
    h("form", { onsubmit: submit("pair", () => { const [ip, port] = f ? [f.ip, f.port] : (wiz.addr || "").trim().split(":"); return { kind: wiz.kind, name: name.value, ip, port, code: (wiz.code || "").replace(/\D/g, "") }; }) },
      h("label", {}, "Codice", field("code", { className: "code", inputMode: "numeric", maxLength: 7, required: true, placeholder: "000000" })),
      f ? h("p", {}, h("br"), h("b", {}, "Dispositivo trovato: "), f.ip) : [h("label", {}, "Indirizzo IP e porta", field("addr", { placeholder: "192.168.1.95:41235", required: true })), h("p", { className: "soft" }, "Lo leggi sotto il codice. Se lo trovo da solo, questo campo sparisce.")],
      h("label", {}, "Nome", name),
      h("button", { className: "main wide", disabled: wiz.busy }, wiz.busy ? "Collego…" : "Collega"))];
}
async function look() {
  if (!wiz || wiz.step !== 2 || wiz.busy) return;
  try {
    const { found } = await api("discover"), hit = found.filter((x) => x.kind === "pairing");
    const next = hit.length === 1 ? hit[0] : null; // two at once: let the user say which
    if (wiz && !wiz.busy && next?.port !== wiz.found?.port) { wiz.found = next; render(); }
  } catch { /* the manual address still works */ }
}

// ---------- chat
async function ask(q, id) {
  asking = true;
  talk.push({ who: "me", text: q }, { who: "step", text: "Claude si mette al lavoro", now: true });
  if (location.hash !== "#chat") go("chat"); else render();
  const push = (m) => { talk = talk.filter((x) => !x.now); talk.push(m); if (location.hash === "#chat") { render(); scrollTo(0, document.body.scrollHeight); } };
  try {
    const r = await fetch("/api/chat", { method: "POST", body: JSON.stringify({ message: q, device: id }) });
    if (!r.ok) throw new Error((await r.json()).error);
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
    for (let buf = ""; ;) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += value; const lines = buf.split("\n"); buf = lines.pop();
      for (const l of lines) { const e = JSON.parse(l); push(e.type === "step" ? { who: "step", text: e.text, now: true } : { who: e.type === "error" ? "error" : "claude", text: e.text }); }
    }
  } catch (e) { push({ who: "error", text: e.message || "Collegamento interrotto." }); }
  asking = false; talk = talk.filter((x) => !x.now);
  await refresh();
}
function chat() {
  const cls = { me: "me", claude: "claude", step: "step", error: "warn" };
  return [top("Claude", true, S.chatting && !asking ? h("button", { className: "link", onclick: async () => { try { await api("chat/reset", {}); talk = []; refresh(); } catch (e) { toast(e.message); } } }, "Ricomincia") : null),
    talk.length ? h("div", { className: "talk", role: "log" }, talk.map((m) => h("div", { className: cls[m.who] + (m.now ? " now" : "") }, m.text.replaceAll("**", "")))) : h("p", { className: "soft" }, "Descrivi il problema come lo vedi. Claude controlla i dispositivi e, se c'è qualcosa da cambiare, te lo propone: decidi tu."),
    !asking && proposalNotes(), askBar()];
}

// ---------- routing
function fatal(text) { view.replaceChildren(h("h1", {}, "Casa"), h("p", {}, text), h("br"), h("button", { className: "main", onclick: () => location.reload() }, "Riprova")); }
let shown = "";
function render() {
  if (!S) return;
  const [page, id] = location.hash.slice(1).split("/");
  const keep = document.activeElement?.name, at = document.activeElement?.selectionStart, draft = keep === "q" ? document.activeElement.value : null;
  const screens = { d: device, apps, add, chat }, nodes = (screens[page] || home)(id);
  if (page !== "add") { wiz = null; }
  view.className = page ? "sub" : "";
  view.replaceChildren(...nodes.flat(3).filter(Boolean));
  if (shown !== location.hash) { scrollTo(0, 0); if (shown) view.focus({ preventScroll: true }); shown = location.hash; }
  else if (keep) { const el = view.querySelector(`[name="${keep}"]`); if (el) { if (draft != null) el.value = draft; el.focus({ preventScroll: true }); el.setSelectionRange?.(at, at); } }
  clearInterval(poll);
  if (page === "add" && wiz?.step === 2) { poll = setInterval(look, 4000); if (!wiz.looked) { wiz.looked = true; look(); } }
}
addEventListener("hashchange", render);
document.addEventListener("visibilitychange", () => { if (!document.hidden && !busy.size && !asking && !wiz) refresh(); });
refresh();
