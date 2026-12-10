// ==UserScript==
// @name         RedZone Action → Supabase (export bronze)
// @namespace    assistant-jeux
// @version      1.0.0
// @description  Capture passive de la page ouverte (RedZone Action) et envoi dans bronze.raw_pages (file persistante, envoi automatique). Aucune requête supplémentaire vers redzoneaction.org.
// @match        *://redzoneaction.org/*
// @match        *://*.redzoneaction.org/*
// @match        *://redzoneaction.com/*
// @match        *://*.redzoneaction.com/*
// @run-at       document-start
// @grant        unsafeWindow
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_deleteValue
// @grant        GM_listValues
// @grant        GM_registerMenuCommand
// @connect      supabase.co
// ==/UserScript==

// Jeu lite généré par pipelines/jeux_lite.py nouveau (gabarit tiré de sixzeroleague.js) : routes inconnues, tout est générique.
const REGLES_JEU = /(manual|handbook|guide|faq|help|wiki|rules|regles|règles|tutorial)/i;
const JEU = {
  game: 'redzoneaction',
  short: 'RA',
  color: '#c92a2a',
  secretKeys: /^(access_?token|refresh_?token|provider_?token|provider_?refresh_?token|id_?token|token|jwt|password|passwd|pwd|api_?key|secret|client_?secret|e-?mail|session_?id|csrf.*)$/i,
  skipUrl: /\/auth\/v1\/|\/auth\/(refresh|token|login|logout|signin|signup)\b|\/login\b|\/logout\b|\/_next\/|\/__nextjs|analytics|sentry|posthog|vercel-insights|google|doubleclick|facebook|hotjar|cloudflare|cdn-cgi/i,
  // Données = page affichée (texte, tables en lignes) ; le HTML n'est gardé que pour les pages de règles,
  // reconnues dans le chemin ET les paramètres (?page=help&subpage=rules) : le noyau ne passe que le chemin à test().
  dom: {
    auto: true,
    tables: 'rows',
    html: Object.assign(new RegExp(REGLES_JEU.source, 'i'), {
      test() {
        const u = (location.pathname || '') + (location.search || '');
        try { return REGLES_JEU.test(decodeURIComponent(u)); } catch (e) { return REGLES_JEU.test(u); }
      },
    }),
  },
  // Type générique tiré du chemin (identifiants remplacés par « id ») et des paramètres page, view, tab, subpage.
  pageType(href, origin) {
    const u = new URL(href, origin);
    const parts = u.pathname.split('/').filter(Boolean)
      .map((x) => (/^\d+$|^[0-9a-f-]{8,}$/i.test(x) ? 'id' : x.toLowerCase().replace(/\.(php|aspx?|html?)$/, '')));
    const base = parts.length ? parts.slice(0, 3).join('_') : 'home';
    const q = ['page', 'view', 'tab', 'subpage'].map((k) => u.searchParams.get(k)).filter(Boolean).join('_');
    return (q ? `${base}_${q}` : base).slice(0, 80);
  },
};
