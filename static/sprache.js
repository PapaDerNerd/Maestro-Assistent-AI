// Sprache der Oberfläche (seit v1.21).
// Die Oberfläche ist auf Deutsch geschrieben. Im Englisch-Modus übersetzt dieses Skript, was auf der Seite steht:
//  - Elemente, die nur Text und Auszeichnungen (b, i, br, span, a …) ohne id enthalten, als EINE Einheit,
//  - sonst jeden Textknoten einzeln,
//  - dazu die Attribute placeholder, title, aria-label,
//  - Meldungen in alert/confirm/prompt.
// Das Wörterbuch steht in static/sprache/en.js (SPR_EN: deutscher Text -> englischer Text, SPR_MUSTER: Muster mit
// Platzhaltern für Texte mit Zahlen oder Namen). Gleiche Regeln wie werkzeuge/texte_finden.py.
(function () {
  const INLINE = new Set(['B', 'I', 'EM', 'STRONG', 'BR', 'CODE', 'A', 'SPAN', 'SMALL', 'U', 'KBD', 'SUP']);
  const VOID = new Set(['BR', 'IMG', 'INPUT', 'HR', 'WBR']);
  const AUSLASSEN = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'PRE', 'INPUT']);
  const ATTRS = ['placeholder', 'title', 'aria-label'];
  const leer = s => String(s).replace(/\s+/g, ' ').trim();

  function bestimmen() {
    try {
      const p = new URLSearchParams(location.search).get('lang');
      if (p === 'en' || p === 'de') return p;
      return localStorage.getItem('spracheAktiv') || 'de';
    } catch (e) { return 'de'; }
  }

  const SPR = window.SPR = { aktiv: bestimmen(), en: window.SPR_EN || {}, muster: [] };
  (window.SPR_MUSTER || []).forEach(([m, e]) => { try { SPR.muster.push([new RegExp('^' + m + '$'), e]); } catch (x) {} });

  function nachschlagen(k) {
    if (!k) return null;
    const d = SPR.en[k];
    if (d !== undefined && d !== '') return d;
    for (const [re, e] of SPR.muster) {
      const m = k.match(re);
      if (!m) continue;
      const erg = e.replace(/\$(\d)/g, (_, i) => {
        const teil = m[+i] || '';
        const u = nachschlagen(leer(teil));   // Platzhalter, die selbst ein bekannter Text sind, mit übersetzen
        if (u !== null && !/</.test(u)) return teil.match(/^\s*/)[0] + u + teil.match(/\s*$/)[0];
        if (/, /.test(teil)) return teil.split(', ').map(x => { const v = nachschlagen(leer(x)); return v !== null && !/</.test(v) ? v : x; }).join(', ');
        return teil;
      });
      if (erg !== k) return erg;   // nichts übersetzt (z. B. allgemeines Muster) -> nächstes Muster probieren
    }
    return null;
  }

  // t(): einen Text aus dem Skript übersetzen (unverändert, wenn Deutsch aktiv oder unbekannt)
  window.t = function (s) {
    if (SPR.aktiv !== 'en' || s == null) return s;
    s = String(s);
    const ganz = s.includes('\n') ? (nachschlagen(s) ?? nachschlagen(leer(s))) : nachschlagen(leer(s));
    if (ganz !== null) return ganz;
    if (s.includes('\n')) return s.split('\n').map(z => { const u = nachschlagen(leer(z)); return u !== null ? u : z; }).join('\n');
    return s;
  };

  function istEinheit(el) {
    let element = false;
    const ok = n => {
      if (n.nodeType === 3) return true;
      if (n.nodeType !== 1) return true;
      if (!INLINE.has(n.tagName) || n.id) return false;
      element = true;
      for (const c of n.childNodes) if (!ok(c)) return false;
      return true;
    };
    for (const c of el.childNodes) if (!ok(c)) return false;
    return element;
  }

  function kanon(n) {
    if (n.nodeType === 3) return n.data;
    if (n.nodeType !== 1) return '';
    const tag = n.tagName.toLowerCase();
    if (VOID.has(n.tagName)) return '<' + tag + '>';
    let s = '';
    for (const c of n.childNodes) s += kanon(c);
    return '<' + tag + '>' + s + '</' + tag + '>';
  }

  // Englische Einheit einsetzen; Attribute (class, href, style …) der Original-Tags der Reihe nach übernehmen
  function einsetzen(el, html) {
    const alt = [...el.querySelectorAll('*')];
    el.innerHTML = html;
    const neu = [...el.querySelectorAll('*')];
    const proTag = {};
    alt.forEach(a => (proTag[a.tagName] = proTag[a.tagName] || []).push(a));
    const zaehler = {};
    neu.forEach(n => {
      const i = zaehler[n.tagName] = (zaehler[n.tagName] || 0);
      zaehler[n.tagName]++;
      const a = (proTag[n.tagName] || [])[i];
      if (a) for (const at of a.attributes) if (!n.hasAttribute(at.name)) n.setAttribute(at.name, at.value);
    });
  }

  function attribute(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute && el.getAttribute(a);
      if (v && /[A-Za-zÄÖÜäöüß]/.test(v)) {
        const u = nachschlagen(leer(v));
        if (u !== null && u !== v) el.setAttribute(a, u);
      }
    }
  }

  function textknoten(n) {
    const k = leer(n.data);
    if (!k || !/[A-Za-zÄÖÜäöüß]/.test(k)) return;
    let u = nachschlagen(k);
    if (u === null && /\n/.test(n.data.trim())) {   // mehrzeilig (z. B. Fortschritts-Protokoll): Zeile für Zeile
      const neu = n.data.split('\n').map(z => {   // Zeilen beginnen oft mit der Uhrzeit „12:03:01 “
        const [, vorne, rest] = z.match(/^(\s*(?:\d\d:\d\d:\d\d )?)([\s\S]*)$/);
        const v = nachschlagen(leer(rest)); return v !== null ? vorne + v : z; }).join('\n');
      if (neu !== n.data) n.data = neu;
      return;
    }
    if (u === null || u === k) return;
    const vorne = n.data.match(/^\s*/)[0], hinten = n.data.match(/\s*$/)[0];
    n.data = vorne + u + hinten;
  }

  function uebersetzen(knoten, vonOben) {
    if (SPR.aktiv !== 'en' || !knoten) return;
    if (knoten.nodeType === 3) {
      const p = knoten.parentElement;
      if (!vonOben && p && istEinheit(p) && !p.closest('[data-roh]')) return uebersetzen(p);
      if (!p || !p.closest('textarea,script,style,pre,[data-roh]')) textknoten(knoten);
      return;
    }
    if (knoten.nodeType !== 1) return;
    if (AUSLASSEN.has(knoten.tagName) || knoten.hasAttribute('data-roh')) { attribute(knoten); return; }
    attribute(knoten);
    if (istEinheit(knoten)) {
      const k = leer([...knoten.childNodes].map(kanon).join(''));
      const u = nachschlagen(k);
      if (u !== null && u !== k) { einsetzen(knoten, u); return; }
    }
    for (const c of [...knoten.childNodes]) uebersetzen(c, true);
  }
  SPR.uebersetzen = uebersetzen;

  function start() {
    document.documentElement.lang = SPR.aktiv;
    if (SPR.aktiv !== 'en') return;
    document.title = t(document.title);
    uebersetzen(document.body);
    new MutationObserver(liste => {
      for (const m of liste) {
        if (m.type === 'attributes') { attribute(m.target); continue; }
        if (m.type === 'characterData') { textknoten(m.target); continue; }
        m.addedNodes.forEach(n => uebersetzen(n));
        if (m.target.nodeType === 1 && istEinheit(m.target)) uebersetzen(m.target);
      }
    }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ATTRS, characterData: true });
    const a = window.alert, c = window.confirm, p = window.prompt;
    window.alert = s => a.call(window, t(s));
    window.confirm = s => c.call(window, t(s));
    window.prompt = (s, v) => p.call(window, t(s), v);
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);   // vor dem Hauptskript, damit z. B. das Kürzen der Hinweise schon englischen Text sieht

  // Vom Server gemeldete Sprache übernehmen; ändert sie sich, Seite einmal neu laden
  SPR.setzen = function (sprache) {
    sprache = sprache === 'en' ? 'en' : 'de';
    let url = null;
    try { url = new URLSearchParams(location.search).get('lang'); } catch (e) {}
    try { localStorage.setItem('spracheAktiv', sprache); } catch (e) {}
    if (!url && sprache !== SPR.aktiv) location.reload();
  };
})();
