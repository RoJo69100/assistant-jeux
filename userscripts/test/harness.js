// Banc d'essai du noyau de collecte : exécute un userscript GÉNÉRÉ (userscripts/<jeu>.user.js) dans un navigateur factice
// (stockage GM partagé entre « rechargements », horloge factice, serveur factice). Utilisé par pipelines/test_userscripts.py.
'use strict';
const fs = require('fs');
const path = require('path');

const RACINE = path.resolve(__dirname, '..');

function fauxElement() {
  const el = {
    style: {}, children: [], textContent: '', title: '',
    append(...c) { el.children.push(...c); }, appendChild(c) { el.children.push(c); return c; },
    addEventListener() {}, contains() { return false; }, querySelectorAll() { return []; }, querySelector() { return null; },
    innerText: '', outerHTML: '<div></div>',
  };
  return el;
}

// opts : { jeu, store (Map partagée), url, respond(details) -> {status, text}, texteCapture, htmlCapture }
function creerEnv(opts) {
  const store = opts.store || new Map();
  const timers = [];
  let now = 0;
  let nextId = 1;
  const calls = [];
  const handlers = { document: {}, window: {} };
  const url = new URL(opts.url);
  const body = fauxElement();
  body.innerText = opts.texteCapture || 'x'.repeat(300);
  body.outerHTML = opts.htmlCapture || '<body>' + body.innerText + '</body>';
  const document = {
    body, title: 'Page', visibilityState: 'visible',
    createElement: () => fauxElement(),
    querySelector: (s) => (s === 'main' ? null : body),
    querySelectorAll: () => [],
    addEventListener: (t, f) => { (handlers.document[t] = handlers.document[t] || []).push(f); },
  };
  const location = { href: url.href, origin: url.origin, pathname: url.pathname };
  const fetchFaux = () => Promise.resolve({ headers: { get: () => 'application/json' }, clone() { return this; }, text: () => Promise.resolve('{}'), status: 200 });
  const unsafeWindow = {
    fetch: fetchFaux,
    XMLHttpRequest: { prototype: { open() {}, send() {} } },
    history: { pushState() {}, replaceState() {} },
    addEventListener: (t, f) => { (handlers.window[t] = handlers.window[t] || []).push(f); },
  };
  // 30/12 : Firefox, script lancé à part de la page. La page ne peut ni appeler une fonction du script qui n'est pas exportée, ni lire
  // une liste d'arguments du script (orig.apply(this, arguments) échoue) : mêmes refus que le navigateur.
  const exportees = new Set();
  const refus = () => { throw new Error('Permission denied to access object'); };
  const recu = [];
  if (opts.mondeIsole) {
    const dePage = (nom, rendu) => { const f = function (...a) { recu.push([nom, this === undefined ? 'undefined' : 'objet', a.length]); return rendu(...a); }; f.apply = refus; f.call = refus; return f; };
    const promesse = (v) => ({ then: (ok, ko) => { if (!exportees.has(ok) || !exportees.has(ko)) refus(); Promise.resolve().then(() => ok(v)); } });
    const reponseFetch = { headers: { get: () => 'application/json' }, clone() { return this; }, text: () => promesse('{"i":"fetch"}'), status: 200 };
    unsafeWindow.fetch = dePage('fetch', () => promesse(reponseFetch));
    unsafeWindow.XMLHttpRequest.prototype = { open: dePage('open', () => 'ouvert'), send: dePage('send', () => 'parti') };
    unsafeWindow.history = { pushState: dePage('pushState', () => 'ok'), replaceState: dePage('replaceState', () => 'ok') };
    const ecouter = unsafeWindow.addEventListener;
    unsafeWindow.addEventListener = (t, f) => { if (!exportees.has(f)) refus(); ecouter(t, f); };
  }
  const duSite = (f) => { if (opts.mondeIsole && !exportees.has(f)) refus(); return f; };   // appel fait par le code du site
  const windowFaux = { top: null, self: null };
  windowFaux.top = windowFaux; windowFaux.self = windowFaux;

  // 11/12 : horloge factice aussi pour Date (bail inter-onglets du noyau) ; départ commun à tous les environnements
  const DEBUT = Date.UTC(2026, 11, 11, 12, 0, 0);
  class FauxDate extends Date {
    constructor(...a) { if (a.length) super(...a); else super(DEBUT + now); }
    static now() { return DEBUT + now; }
  }
  const session = opts.session || new Map();   // sessionStorage : propre à un onglet, gardé au rechargement de la page
  const sandbox = {
    sessionStorage: { getItem: (k) => (session.has(k) ? session.get(k) : null), setItem: (k, v) => { session.set(k, String(v)); } },
    Date: FauxDate,
    unsafeWindow, window: windowFaux, document, location, URL, console, prompt: () => null, alert() {},
    MutationObserver: class { observe() {} },
    setTimeout: (fn, ms) => { const id = nextId++; timers.push({ id, at: now + (ms || 0), fn }); return id; },
    clearTimeout: (id) => { const i = timers.findIndex((t) => t.id === id); if (i >= 0) timers.splice(i, 1); },
    GM_getValue: (k, d) => (store.has(k) ? store.get(k) : d),
    GM_setValue: (k, v) => { store.set(k, v); },
    GM_deleteValue: (k) => { store.delete(k); },
    GM_listValues: () => [...store.keys()],
    GM_registerMenuCommand: () => {},
    GM_xmlhttpRequest: (d) => {
      calls.push(d);
      const r = (opts.respond || (() => ({ status: 200, text: '1' })))(d);
      Promise.resolve().then(() => {   // 11/12 : r.delai → délai dépassé ; r.attente → aucune réponse (appel en cours)
        if (r.attente) return;
        if (r.erreur) d.onerror(); else if (r.delai) d.ontimeout(); else d.onload({ status: r.status, responseText: r.text });
      });
    },
    __TEST_EXPORT__: {},
  };
  if (opts.mondeIsole) sandbox.exportFunction = (f) => { const g = function (...a) { return f.apply(this, a); }; exportees.add(g); return g; };
  if (!store.has('supabaseUrl') && opts.configurer !== false) {
    store.set('supabaseUrl', 'https://exemple.supabase.co');
    store.set('supabaseKey', 'sb_publishable_test');
    store.set('ingestToken', 'jeton-test');
  }
  const code = fs.readFileSync(path.join(RACINE, `${opts.jeu}.user.js`), 'utf8');
  const noms = Object.keys(sandbox);
  new Function(...noms, code)(...noms.map((n) => sandbox[n]));

  const settle = async () => { for (let i = 0; i < 8; i++) await new Promise((r) => setImmediate(r)); };
  return {
    page: unsafeWindow, duSite, exportees, recu, core: sandbox.__TEST_EXPORT__, store, calls, document, body, handlers, settle,
    bouton: () => sandbox.__TEST_EXPORT__.ui().btn,
    async advance(ms) {
      const fin = now + ms;
      for (;;) {
        timers.sort((a, b) => a.at - b.at);
        const t = timers[0];
        if (!t || t.at > fin) break;
        timers.shift(); now = t.at; t.fn();
        await settle();
      }
      now = fin;
      await settle();
    },
    async fire(type) {
      for (const f of handlers.document[type] || []) f();
      for (const f of handlers.window[type] || []) f();
      await settle();
    },
    corps: (i = 0) => JSON.parse(calls[i].data),
  };
}

const reponse = (i, texte) => JSON.stringify({ n: i, texte });
module.exports = { creerEnv, reponse, RACINE };
