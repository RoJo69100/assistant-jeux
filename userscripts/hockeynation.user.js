// ==UserScript==
// @name         Hockey Nation → Supabase (export bronze)
// @namespace    assistant-jeux
// @version      1.1.4
// @description  Capture passive des données chargées par la page ouverte et envoi dans bronze.raw_pages (file persistante, envoi automatique). Aucune requête supplémentaire vers hockey-nation.com.
// @match        https://hockey-nation.com/*
// @match        https://www.hockey-nation.com/*
// @run-at       document-start
// @grant        unsafeWindow
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_deleteValue
// @grant        GM_listValues
// @grant        GM_registerMenuCommand
// @connect      supabase.co
// @updateURL    https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/hockeynation.user.js
// @downloadURL  https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/hockeynation.user.js
// ==/UserScript==
// GÉNÉRÉ par pipelines/build_userscripts.py depuis userscripts/core.js et userscripts/jeux/hockeynation.js : ne pas modifier ce fichier.

(function () {
  'use strict';

// ---------- Recherches paginées (Coach Center, agents libres, Trade Center) ----------
// Une page cliquée trop vite peut être annulée par le site avant d'arriver : on note les pages reçues
// par recherche (route + tri) et on signale les trous, pour que l'utilisateur y revienne.
const HN_PAGED = /\/api\/(coach-center|free-agent-center|trade-center)\/search\b/;
const HN_LABEL = { 'coach-center': 'Coach Center', 'free-agent-center': 'Agents libres', 'trade-center': 'Trade Center' };
const hnPaged = {};  // clé → { label, pages: Set }

const JEU = {
  game: 'hockeynation',
  short: 'HN',
  color: '#e8590c',
  // + e-mails des autres managers (ownerUsername)
  secretKeys: /^(access_?token|refresh_?token|provider_?token|provider_?refresh_?token|id_?token|token|jwt|password|api_?key|secret|client_?secret|e-?mail|owner_?username)$/i,
  skipUrl: /\/auth\/v1\/|\/auth\/(refresh|token|login|logout|signin|signup)\b|\/_next\/|\/__nextjs|analytics|sentry|posthog|vercel-insights|google/i,
  // Données = réponses JSON ; le HTML n'est gardé que pour le wiki, l'aide, les prix et l'historique des versions.
  // 11/12 : plus de copie automatique de la page d'un match (/game/<id>) : aucun lecteur en base (silver.hn_api ne lit que les
  // captures api, aucune ligne hockeynation « dom: » dans core.page_reader) ; 355 copies, 0,65 Mo sur 30 jours
  // (docs/etudes/2026-12-11-lenteur-base.md, 0.6). Les réponses api du match restent capturées ; le bouton copie toujours la page.
  dom: { auto: /^(?!\/game\/[^/]+\/?$)/, tables: 'rows', html: /wiki|help|rules|faq|guide|version-history|awards/i },
  // Routes du site encore inconnues : type générique tiré du chemin (identifiants remplacés par « id »).
  pageType(href, origin) {
    const u = new URL(href, origin);
    const parts = u.pathname.split('/').filter(Boolean)
      .map((x) => (/^\d+$|^[0-9a-f-]{8,}$/i.test(x) ? 'id' : x.toLowerCase().replace(/\.(php|aspx?|html?)$/, '')));
    const base = parts.length ? parts.slice(0, 3).join('_') : 'home';
    const q = ['page', 'view', 'tab', 'subpage'].map((k) => u.searchParams.get(k)).filter(Boolean).join('_');
    return (q ? `${base}_${q}` : base).slice(0, 80);
  },
  onApi(abs) {
    const m = abs.match(HN_PAGED);
    if (!m) return;
    const u = new URL(abs);
    const n = Number(u.searchParams.get('page') || 1);
    u.searchParams.delete('page');
    const key = u.pathname + '?' + u.searchParams.toString();
    const p = hnPaged[key] || (hnPaged[key] = { label: `${HN_LABEL[m[1]]} (${u.searchParams.get('sort') || 'défaut'})`, pages: new Set() });
    p.pages.add(n);
  },
  pagedStatus() {
    return Object.values(hnPaged).map((p) => {
      const max = Math.max(...p.pages);
      const missing = [];
      for (let i = 1; i <= max; i++) if (!p.pages.has(i)) missing.push(i);
      return { text: `${p.label} : ${p.pages.size} pages${missing.length ? `, manquent ${missing.join(', ')}` : ', complet'}`, missing };
    });
  },
};

// Noyau commun des userscripts de collecte (refonte v3, brique « collecte »).
// Ce fichier n'est PAS un userscript : pipelines/build_userscripts.py le colle après userscripts/jeux/<jeu>.js
// (qui définit la constante JEU) dans une seule fonction : un fichier par jeu, aucune dépendance externe.
//
// Règle 1 : collecte passive. Lecture des réponses JSON que le site charge déjà (mode api) et de la page
// affichée (mode dom) ; aucune requête vers le jeu. Seule requête sortante : l'envoi vers Supabase.
//
// File persistante : une clé GM_setValue par capture (« cap:<date><n><hasard>:<taille> »). Une capture n'est
// supprimée qu'après la réponse 2xx de ingest_raw_pages ; tout échec la laisse en place et déclenche un nouvel essai.
// 11/12 : sur panne passagère (5xx, délai, réseau) le paquet suivant est coupé en deux et l'attente croît (30 s → 5 min, gigue) ;
// un bail de 90 s dans le stockage GM fait qu'un seul onglet du jeu envoie à la fois.
// Les renvois sont sans risque : ingest_raw_pages ignore les doublons (on conflict do nothing).

if (window.top !== window.self) return;   // pas dans les iframes

const GAME = JEU.game;
const CLIENT = GAME + '.user.js@1.1.4';
const O = Object.assign({
  autoCount: 20,            // envoi dès 20 captures en attente
  idleMs: 60000,            // ... ou 60 s après la dernière capture
  maxBodyChars: 3_000_000,  // réponse JSON plus grosse : ignorée
  maxHtmlChars: 1_500_000,
  chunkItems: 30,           // captures par appel
  chunkChars: 1_500_000,    // caractères par appel (un appel contient toujours au moins une capture)
  maxQueueItems: 400,       // au-delà : les plus anciennes sautent, et le bouton le dit
  maxQueueChars: 40_000_000,
  domMinText: 200,
  domDebounceMs: 1500,
  retryMs: [30000, 60000, 120000, 300000],
}, JEU.opts || {});
const DOM = Object.assign({ auto: true, tables: 'rows', html: false, caption: false, linkSelector: null, fields: null }, JEU.dom || {});
const PREFIX = 'cap:';
const CLOUDFLARE_TITLE = /Just a moment|Un instant/i;
const CLOUDFLARE_TEXT = /Ray ID:[\s\S]*Cloudflare/i;

const page = unsafeWindow;
// 30/12 (Six Zero League cassé sous Firefox) : quand la sécurité d'un site interdit l'injection dans sa page, Firefox lance le script
// à part. Une fonction posée telle quelle y est interdite au site (« Permission denied ») : ses chargements et ses liens cassent.
// exportFunction la rend appelable ; Reflect.apply lit nos arguments de notre côté ; une capture ratée ne gêne jamais le site.
const isolated = typeof exportFunction === 'function';
const share = (fn) => (isolated ? exportFunction(fn, page) : fn);
const callPage = (fn, self, args) => Reflect.apply(fn, self, args);
const hook = (install) => { try { install(); } catch (e) { console.warn('[assistant-jeux] page laissée intacte :', e && e.message); } };
let ui = null;

// ---------- Configuration (menu Tampermonkey) ----------
const cfg = () => ({
  url: (GM_getValue('supabaseUrl', '') || '').replace(/\/+$/, ''),
  key: GM_getValue('supabaseKey', ''),
  token: GM_getValue('ingestToken', ''),
});
const autoOn = () => GM_getValue('auto', true);
const num = (k) => Number(GM_getValue(k, 0)) || 0;

GM_registerMenuCommand('Configurer Supabase', () => {
  const c = cfg();
  const url = prompt('URL Supabase (https://xxxx.supabase.co)', c.url);
  if (url === null) return;
  const key = prompt('Clé publishable (sb_publishable_…) ou anon', c.key);
  if (key === null) return;
  const token = prompt("Jeton d'ingestion (INGEST_TOKEN)", c.token);
  if (token === null) return;
  GM_setValue('supabaseUrl', url.trim());
  GM_setValue('supabaseKey', key.trim());
  GM_setValue('ingestToken', token.trim());
  toast('Configuration enregistrée');
});
GM_registerMenuCommand('Exporter maintenant', () => exportNow());
GM_registerMenuCommand('Copie automatique des pages : activer / couper', () => {
  GM_setValue('auto', !autoOn());
  toast(`Copie automatique des pages : ${autoOn() ? 'activée' : 'coupée (seul le bouton copie la page)'}`);
  refresh();
});
GM_registerMenuCommand('Taille de la file en attente', () => {
  const s = queueStats();
  toast(`${s.n} en attente, ${(s.chars / 1e6).toFixed(2)} M caractères ; perdues ${num('dropped')}, rejetées ${num('rejected')}`);
});
GM_registerMenuCommand('Vider la file en attente', () => {
  for (const k of listKeys()) GM_deleteValue(k);
  GM_setValue('dropped', 0);
  GM_setValue('rejected', 0);
  refresh();
});

// ---------- File persistante ----------
let seq = 0;
const listKeys = () => GM_listValues().filter((k) => k.startsWith(PREFIX)).sort();
const sizeOf = (k) => Number(k.slice(k.lastIndexOf(':') + 1)) || 0;
const newKey = (size) => PREFIX + Date.now().toString(36).padStart(9, '0') + (++seq).toString(36).padStart(4, '0')
  + Math.random().toString(36).slice(2, 6) + ':' + size;

function queueStats() {
  const keys = listKeys();
  return { n: keys.length, chars: keys.reduce((t, k) => t + sizeOf(k), 0) };
}

// Reprise d'une ancienne file (versions 0.1.x de DerbyManager et Hardwood : tableau sous la clé « queue »).
function migrateOldQueue() {
  try {
    const old = GM_getValue('queue', null);
    if (!Array.isArray(old)) return;
    for (const item of old) { const s = JSON.stringify(item); GM_setValue(newKey(s.length), s); }
    GM_deleteValue('queue');
  } catch (_) { /* ignoré */ }
}

function enforceCaps() {
  const keys = listKeys();
  let total = keys.reduce((t, k) => t + sizeOf(k), 0);
  let lost = 0;
  while (keys.length > 1 && (keys.length > O.maxQueueItems || total > O.maxQueueChars)) {
    const k = keys.shift();
    total -= sizeOf(k);
    GM_deleteValue(k);
    lost++;
  }
  if (lost) GM_setValue('dropped', num('dropped') + lost);
}

let idleTimer = 0;
function armIdle() {
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => flush('inactivité'), O.idleMs);
}

function enqueue(item) {
  const s = JSON.stringify(item);
  const key = newKey(s.length);
  GM_setValue(key, s);
  enforceCaps();
  armIdle();
  refresh();
  if (listKeys().length >= O.autoCount) flush('seuil');
  return key;
}

// ---------- Capture passive : réponses JSON (mode api) ----------
function scrub(v) {
  if (Array.isArray(v)) return v.map(scrub);
  if (v && typeof v === 'object') {
    const o = {};
    for (const [k, x] of Object.entries(v)) o[k] = JEU.secretKeys.test(k) ? '[retiré]' : scrub(x);
    return o;
  }
  return v;
}

const isOwnSupabase = (url) => { const own = cfg().url; return own && url.startsWith(own); };
const extra = () => (JEU.extraPayload ? JEU.extraPayload() : {});
const lastSeen = new Map();   // source_url -> empreinte de la dernière réponse (évite d'empiler la même réponse sondée en boucle)
function fingerprint(t) { let h = 5381; for (let i = 0; i < t.length; i++) h = ((h * 33) ^ t.charCodeAt(i)) >>> 0; return t.length + ':' + h; }

function record(url, method, status, text) {
  try {
    const abs = new URL(url, location.href).href;
    if (JEU.skipUrl.test(abs) || isOwnSupabase(abs)) return;
    if (status < 200 || status >= 300 || !text || text.length > O.maxBodyChars) return;
    const body = JSON.parse(text);
    const fp = fingerprint(text);
    if (lastSeen.get(abs) === fp) return;
    lastSeen.set(abs, fp);
    if (JEU.onApi) JEU.onApi(abs);
    enqueue({
      game: GAME, page_type: JEU.pageType(location.href, location.origin), page_url: location.href,
      source: 'api', source_url: abs, captured_at: new Date().toISOString(),
      payload: { ...extra(), method, status, body: scrub(body) }, client: CLIENT,
    });
  } catch (_) { /* pas du JSON : ignoré */ }
}

const isJson = (ct) => /json/i.test(ct || '');
hook(() => {
  const origFetch = page.fetch;
  if (!origFetch) return;
  page.fetch = share(function (input, init) {
    const p = callPage(origFetch, isolated ? page : this, arguments);
    try {
      p.then(share((res) => {
        try {
          if (!isJson(res.headers.get('content-type'))) return;
          const url = typeof input === 'string' ? input : (input && input.url) || String(input);
          const method = (init && init.method) || (input && input.method) || 'GET';
          res.clone().text().then(share((t) => record(url, method, res.status, t)), share(() => {}));
        } catch (_) { /* ignoré */ }
      }), share(() => {}));
    } catch (_) { /* capture ratée : la page garde sa réponse */ }
    return p;
  });
});
hook(() => {
  const XHR = page.XMLHttpRequest && page.XMLHttpRequest.prototype;
  if (!XHR) return;
  const origOpen = XHR.open;
  const origSend = XHR.send;
  const asked = new WeakMap();
  XHR.open = share(function (method, url) {
    try { asked.set(this, { method, url: String(url) }); } catch (_) { /* ignoré */ }
    return callPage(origOpen, this, arguments);
  });
  XHR.send = share(function () {
    const xhr = this;
    try {
      const q = asked.get(xhr);
      xhr.addEventListener('load', share(() => {
        try {
          if (!q || !isJson(xhr.getResponseHeader('content-type'))) return;
          const t = xhr.responseType === '' || xhr.responseType === 'text' ? xhr.responseText : JSON.stringify(xhr.response);
          record(q.url, q.method, xhr.status, t);
        } catch (_) { /* ignoré */ }
      }));
    } catch (_) { /* ignoré */ }
    return callPage(origSend, xhr, arguments);
  });
});

// ---------- Capture passive : page affichée (mode dom) ----------
const inPath = (rule, path) => rule === true || (rule instanceof RegExp && rule.test(path));

function tableData(t) {
  let headers; let rows;
  if (DOM.tables === 'thead') {
    headers = [...t.querySelectorAll('thead th, thead td')].map((c) => c.innerText.trim());
    rows = [...t.querySelectorAll('tbody tr')].map((r) => [...r.cells].map((c) => c.innerText.trim()));
  } else {
    const head = t.querySelector('thead tr') || t.querySelector('tr');
    headers = head ? [...head.cells].map((c) => c.innerText.trim()) : [];
    rows = [...t.querySelectorAll('tr')].filter((r) => r !== head).map((r) => [...r.cells].map((c) => c.innerText.trim()));
  }
  const o = {};
  if (DOM.caption) o.caption = (t.caption && t.caption.innerText.trim()) || null;
  o.headers = headers;
  o.rows = rows;
  if (DOM.linkSelector) {
    o.links = [...t.querySelectorAll(DOM.linkSelector)].map((a) => ({ text: a.innerText.trim(), href: a.getAttribute('href') }));
  }
  return o;
}

// Réglages (tactique, entraînement…) : ce qui est réglé, pas seulement affiché.
function fieldsData(root) {
  const F = DOM.fields;
  return [...root.querySelectorAll('select, input, textarea')]
    .filter((e) => !F.excludeTypes.test(e.type || '') && (e.name || e.id))
    .map((e) => {
      const sel = e.tagName === 'SELECT' ? e.selectedOptions[0] : null;
      const wrap = e.closest(F.wrapSelector);
      const f = {
        name: e.name || e.id,
        key: wrap && wrap !== e ? wrap.id : null,
        label: (e.labels && e.labels[0] && e.labels[0].innerText.trim()) || null,
        value: sel ? sel.value : (/checkbox|radio/i.test(e.type) ? (e.checked ? e.value || 'on' : null) : e.value),
        text: sel ? sel.innerText.trim() : undefined,
      };
      if (F.minMax) { f.min = e.min || undefined; f.max = e.max || undefined; }
      return f;
    })
    .filter((f) => f.value !== null && f.value !== '');
}

// Texte de la page sans le bouton du script.
function pageText(root) {
  if (ui) ui.box.style.display = 'none';
  const text = root.innerText || '';
  if (ui) ui.box.style.display = '';
  return text;
}

function domSnapshot() {
  const root = document.querySelector('main') || document.body;
  const tables = [...root.querySelectorAll('table')].map(tableData);
  const fields = DOM.fields ? fieldsData(root) : undefined;
  if (ui) ui.box.style.display = 'none';
  const text = root.innerText;
  const withHtml = inPath(DOM.html, location.pathname) && root.outerHTML.length <= O.maxHtmlChars;
  const html = withHtml ? root.outerHTML : null;
  if (ui) ui.box.style.display = '';
  const payload = { ...extra(), title: document.title, text, tables };
  if (DOM.fields) payload.fields = fields;
  if (DOM.html) payload.html = html;
  return {
    game: GAME, page_type: JEU.pageType(location.href, location.origin), page_url: location.href,
    source: 'dom', source_url: null, captured_at: new Date().toISOString(), payload, client: CLIENT,
  };
}

let lastDomKey = '';
const domKeys = new Map();   // page_url -> clé de la copie en attente (une copie par page : la dernière)
function autoSnapshot(force) {
  if (!force && (!autoOn() || !inPath(DOM.auto, location.pathname))) return;
  if (JEU.skipPage && JEU.skipPage.test(location.pathname)) return;
  const root = document.querySelector('main') || document.body;
  if (!root) return;
  const text = pageText(root);
  if (text.length < (DOM.minText || O.domMinText) || CLOUDFLARE_TITLE.test(document.title) || CLOUDFLARE_TEXT.test(text)) return;
  // 22/12 : page à onglets sans adresse propre (stats Q1 à Q4 d’un match) : chaque état est gardé, comparé sur le texte entier
  // (deux quarts peuvent avoir la même longueur). Sinon une copie par page : la dernière.
  const all = inPath(DOM.keepAll, location.pathname);
  const key = location.href + '|' + (all ? text : text.length);
  if (!force && key === lastDomKey) return;
  lastDomKey = key;
  const prev = !all && domKeys.get(location.href);
  if (prev) GM_deleteValue(prev);
  domKeys.set(location.href, enqueue(domSnapshot()));
}

let domTimer = 0;
function scheduleDom() {
  clearTimeout(domTimer);
  domTimer = setTimeout(() => autoSnapshot(false), inPath(DOM.keepAll, location.pathname) ? 300 : O.domDebounceMs);
}
function watchDom() {
  new MutationObserver((muts) => {
    if (ui && muts.every((m) => ui.box.contains(m.target))) return;   // le bouton qui change ne déclenche pas de copie
    scheduleDom();
  }).observe(document, { childList: true, subtree: true, characterData: true });
  for (const m of ['pushState', 'replaceState']) {
    hook(() => {
      const orig = page.history[m];
      page.history[m] = share(function () {
        const r = callPage(orig, this, arguments);
        setTimeout(refresh, 0);
        scheduleDom();
        return r;
      });
    });
  }
  page.addEventListener('popstate', share(() => { refresh(); scheduleDom(); }));
  scheduleDom();
}

// ---------- Envoi vers Supabase ----------
function post(body) {
  const c = cfg();
  const headers = { 'Content-Type': 'application/json', apikey: c.key };
  if (c.key.startsWith('eyJ')) headers.Authorization = `Bearer ${c.key}`;   // ancienne clé anon (JWT)
  return new Promise((resolve, reject) => {
    GM_xmlhttpRequest({
      method: 'POST', url: `${c.url}/rest/v1/rpc/ingest_raw_pages`, headers, data: body, timeout: 60000,
      onload: (r) => {
        if (r.status >= 200 && r.status < 300) { resolve(Number(r.responseText) || 0); return; }
        const e = new Error(`HTTP ${r.status} : ${String(r.responseText || '').slice(0, 200)}`);
        e.status = r.status;
        reject(e);
      },
      onerror: () => reject(new Error('réseau')),
      ontimeout: () => reject(new Error('délai dépassé')),
    });
  });
}

let busy = false;
let again = false;
let lastError = null;
let fails = 0;
let chunkLimit = O.chunkItems;
let charLimit = O.chunkChars;
let retryTimer = 0;
const rejects = {};

const isAuthError = (e) => e.status === 401 || e.status === 403 || /jeton|28000/i.test(e.message || '');
// 11/12 : panne passagère (5xx, 408, 429, délai dépassé, coupure réseau) : paquet coupé en deux et attente, jamais d'écart de capture
const isTransient = (e) => !e.status || e.status >= 500 || e.status === 408 || e.status === 429;
const jitter = (ms) => Math.round(ms * (0.8 + 0.2 * Math.random()));   // gigue vers le bas : jamais plus que retryMs

// Bail inter-onglets (11/12) : un seul onglet du jeu envoie à la fois (stockage GM commun aux onglets du même script).
// Au mieux : deux onglets peuvent se croiser à l'écriture ; les renvois restent sans risque (doublons ignorés par la RPC).
// 28/12 : l'identifiant survit au rechargement (sessionStorage), sinon un envoi coupé par la navigation laisse un bail
// que la page suivante du même onglet prend pour celui d'un autre (« Envoi en cours dans un autre onglet »).
function tabId() {
  const fresh = Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
  try {
    const key = `bail-onglet-${GAME}`;
    const seen = sessionStorage.getItem(key);
    if (seen) return seen;
    sessionStorage.setItem(key, fresh);
  } catch (_) { /* stockage refusé par le site */ }
  return fresh;
}
const TAB = tabId();
const LEASE_MS = 90000;
function takeLease() {   // null si le bail est pris par cet onglet ; sinon le bail de l'autre onglet
  const b = GM_getValue('bail', null);
  if (b && b.id !== TAB && b.until > Date.now()) return b;
  GM_setValue('bail', { id: TAB, until: Date.now() + LEASE_MS });
  const c = GM_getValue('bail', null);
  return c && c.id === TAB ? null : c;
}
const renewLease = () => GM_setValue('bail', { id: TAB, until: Date.now() + LEASE_MS });
function releaseLease() {
  const b = GM_getValue('bail', null);
  if (b && b.id === TAB) GM_deleteValue('bail');
}

function nextChunk(keys) {
  const out = [];
  let chars = 0;
  for (const k of keys) {
    if (out.length >= chunkLimit) break;
    const raw = GM_getValue(k, null);
    if (typeof raw !== 'string') { GM_deleteValue(k); continue; }
    if (out.length && chars + raw.length > charLimit) break;
    out.push({ key: k, raw });
    chars += raw.length;
  }
  return out;
}

// Envoie tout ce qui est en attente. Chaque capture est supprimée seulement après la réponse 2xx de son paquet.
async function flush(reason) {
  if (busy) { again = true; return { sent: 0, inserted: 0, error: null, busy: true }; }
  const c = cfg();
  if (!c.url || !c.key || !c.token) {
    lastError = 'configuration Supabase manquante';
    refresh();
    return { sent: 0, inserted: 0, error: lastError };
  }
  if (!listKeys().length) return { sent: 0, inserted: 0, error: null };
  const other = takeLease();
  if (other) {   // un autre onglet envoie : nouvel essai à la fin de son bail (la file est commune)
    clearTimeout(retryTimer);
    retryTimer = setTimeout(() => flush('bail libéré'), Math.max(1000, other.until - Date.now()) + jitter(5000));
    return { sent: 0, inserted: 0, error: null, busy: true, bail: true };
  }
  busy = true;
  clearTimeout(retryTimer);
  let sent = 0;
  let inserted = 0;
  try {
    for (;;) {
      const chunk = nextChunk(listKeys());
      if (!chunk.length) break;
      const body = `{"p_token":${JSON.stringify(c.token)},"p_items":[${chunk.map((x) => x.raw).join(',')}]}`;
      try {
        inserted += await post(body);
      } catch (e) {
        const transient = isTransient(e);
        const refus = !transient && e.status >= 400 && e.status < 500 && !isAuthError(e);
        if (refus && chunk.length > 1) {   // paquet refusé (trop gros, une capture invalide…) : coupé en deux, réessayé tout de suite
          chunkLimit = Math.max(1, Math.floor(chunk.length / 2));
          continue;
        }
        if (transient) {   // 11/12 : base lente ou réseau coupé : le paquet suivant est deux fois plus petit, après attente
          chunkLimit = Math.max(1, Math.floor(chunk.length / 2));
          charLimit = Math.max(1, Math.floor(Math.min(charLimit, chunk.reduce((t, x) => t + x.raw.length, 0)) / 2));
        }
        lastError = e.message;
        fails++;
        if (refus) {   // une capture seule refusée : écartée au bout de 5 essais, et comptée
          const k = chunk[0].key;
          rejects[k] = (rejects[k] || 0) + 1;
          if (rejects[k] >= 5) { GM_deleteValue(k); GM_setValue('rejected', num('rejected') + 1); }
        }
        const wait = jitter(O.retryMs[Math.min(fails - 1, O.retryMs.length - 1)]);
        retryTimer = setTimeout(() => flush('nouvel essai'), wait);
        return { sent, inserted, error: lastError };
      }
      for (const x of chunk) GM_deleteValue(x.key);
      renewLease();
      sent += chunk.length;
      lastError = null;
      fails = 0;
      GM_setValue('lastSend', new Date().toISOString());
      refresh();   // 30/12 (FMP) : le compteur descend paquet par paquet, il restait figé jusqu'à la fin de l'envoi
    }
    chunkLimit = O.chunkItems;   // file vidée : taille de paquet normale au prochain envoi
    charLimit = O.chunkChars;
    return { sent, inserted, error: null };
  } finally {
    busy = false;
    releaseLease();
    refresh();
    if (again) { again = false; setTimeout(() => flush('suite'), 0); }
  }
}

async function exportNow() {
  autoSnapshot(true);   // la page affichée, à jour
  const r = await flush('manuel');
  const holes = JEU.pagedStatus ? JEU.pagedStatus().filter((s) => s.missing.length).length > 0 : false;
  if (r.error) toast(`Échec : ${r.error} (${listKeys().length} en attente, nouvel essai automatique)`, true);
  else if (r.bail) toast(`Envoi en cours dans un autre onglet (${listKeys().length} en attente) : nouvel essai ici dans 90 s au plus`);
  else {
    const st = JEU.pagedStatus ? JEU.pagedStatus() : [];
    toast(`Exporté : ${r.sent} captures (${r.inserted} nouvelles)` + (st.length ? ' — ' + st.map((s) => s.text).join(' ; ') : ''), holes);
  }
  return r;
}

// Fermeture ou masquage de l'onglet : dernière copie de la page, puis envoi (ce qui ne part pas reste en file).
function leaving() {
  try { autoSnapshot(false); } catch (_) { /* ignoré */ }
  flush('fermeture');
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') leaving(); });
// La page s'en va : le bail est rendu, l'envoi coupé sera repris par la suivante (doublons ignorés par la RPC).
page.addEventListener('pagehide', share(() => { leaving(); releaseLease(); }));

// ---------- Interface ----------
const hhmm = (iso) => (iso ? new Date(iso).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Paris' }) : 'jamais');

function refresh() {
  if (!ui) return;
  const n = listKeys().length;
  const dropped = num('dropped');
  const st = JEU.pagedStatus ? JEU.pagedStatus() : [];
  const holes = st.some((s) => s.missing.length);
  const label = JEU.label ? JEU.label() : JEU.short;
  ui.btn.textContent = `⇪ ${label} · ${n} en attente · dernier envoi ${hhmm(GM_getValue('lastSend', ''))}`
    + (dropped ? ` · ${dropped} perdue(s)` : '') + (holes ? ' ⚠' : '');
  ui.btn.style.background = lastError || holes ? '#b42318' : dropped ? '#b54708' : (autoOn() ? (JEU.color || '#2b8a3e') : '#8a6d2b');
  ui.btn.title = `${JEU.pageType(location.href, location.origin)} — ${n} capture(s) en attente`
    + (lastError ? `\nÉchec d'envoi : ${lastError}` : '') + (dropped ? `\n${dropped} capture(s) perdue(s) (file pleine)` : '')
    + (st.length ? '\n' + st.map((s) => s.text).join('\n') : '') + (autoOn() ? '' : '\n(copie automatique coupée)');
}

function toast(msg, err) {
  if (!ui) { console.log(`[${GAME} export]`, msg); return; }
  ui.msg.textContent = msg;
  ui.msg.style.background = err ? '#b42318' : '#1f6f43';
  ui.msg.style.display = 'block';
  clearTimeout(ui.t);
  ui.t = setTimeout(() => { ui.msg.style.display = 'none'; }, 4000);
}

function mount() {
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;right:12px;bottom:12px;z-index:2147483647;font:13px system-ui;display:flex;flex-direction:column;align-items:flex-end;gap:6px';
  const msg = document.createElement('div');
  msg.style.cssText = 'display:none;color:#fff;padding:6px 10px;border-radius:6px;max-width:320px';
  const btn = document.createElement('button');
  btn.style.cssText = 'cursor:pointer;border:0;border-radius:6px;padding:8px 12px;color:#fff;font-weight:600;box-shadow:0 2px 6px #0006';
  btn.addEventListener('click', () => exportNow());
  box.append(msg, btn);
  document.body.appendChild(box);
  ui = { box, msg, btn, t: 0 };
  refresh();
  watchDom();
}

migrateOldQueue();
if (document.body) mount();
else document.addEventListener('DOMContentLoaded', mount);
setTimeout(() => { if (listKeys().length) flush('reprise'); }, 3000);   // file laissée par un onglet fermé

if (typeof __TEST_EXPORT__ !== 'undefined') {   // crochet des tests (pipelines/test_userscripts.py) ; absent en navigateur
  Object.assign(__TEST_EXPORT__, { flush, enqueue, listKeys, queueStats, exportNow, autoSnapshot, record, refresh, mount, ui: () => ui, options: O });
}
})();
