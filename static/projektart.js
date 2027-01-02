// Seite 1 je Projektart (2.5.0). Die Karten setzen nur die bekannten Felder art, videoart und besetzungsart.
// Selten Gebrauchtes liegt unter „Mehr Einstellungen“. Weicht dort etwas vom Standard ab, steht es schon in der Kopfzeile.
const seite1 = (() => {
  const T = (de,en) => uiText(de,en);
  const ARTEN = {
    solo: {bild:'🎤', name:['Musikvideo Solo','Solo music video'], text:['Ein Sänger oder eine Sängerin','One singer'], felder:['musikvideo','geschichte','solo']},
    band: {bild:'🎸', name:['Musikvideo Band','Band music video'], text:['Mehrere Figuren oder Musiker','Several characters or musicians'], felder:['musikvideo','geschichte','band']},
    buehne: {bild:'🎭', name:['Bühnenauftritt','Stage performance'], text:['Ein Auftritt vor Gästen','A performance for guests'], felder:['musikvideo','buehne','']},
    film: {bild:'🎬', name:['Kurzfilm','Short film'], text:['Eine Geschichte mit Dialogen','A story with dialogue'], felder:['kurzfilm','geschichte','']},
    serie: {bild:'📺', name:['Serie','Series'], text:['Kommt noch: neue Folgen mit festen Figuren','Coming later: new episodes with fixed characters']},
  };
  const INSTRUMENTE = [['Akustikgitarre','acoustic guitar',/akustik|acoustic/i],['E-Bass','electric bass',/bass/i],['Schlagzeug','drums',/schlagzeug|drum/i],['E-Gitarre','electric guitar',/gitar|guitar/i],
    ['Klavier','piano',/klavier|piano|keyboard/i],['Geige','violin',/geige|violin/i],['Saxofon','saxophone',/saxo/i],['Akkordeon','accordion',/akkordeon|accordion/i]];
  const SPIELT = /,?\s*\b(?:spielt|plays)\s+(?:(?:die|das|den|the|an?)\s+)?([\p{L}-]+(?:\s(?:bass|guitar))?)/iu;
  let fertig = false;   // Beim Laden ruft das Hauptskript artUmschalten() auf, bevor alle seine Teile da sind
  const figuren = () => Object.values(GEWAEHLT || {}).filter(g => g.rolle === 'character');

  function typ() {
    if (projektArt() === 'kurzfilm') return 'film';
    if ($('videoart').value === 'buehne') return 'buehne';
    return $('besetzungsart').value || (figuren().length > 1 ? 'band' : 'solo');   // Projekte vor 2.5.0
  }
  const artName = () => { const a = ARTEN[typ()]; return a.bild + ' ' + T(...a.name); };

  function waehlen(k) {
    const [art, video, besetzung] = ARTEN[k].felder;
    document.querySelector(`input[name="art"][value="${art}"]`).checked = true;
    $('videoart').value = video; $('besetzungsart').value = besetzung;
    artUmschalten(); besetzungZeigen(); projGeaendert(); bau?.zeigen();
    $('kArt').dispatchEvent(new Event('change', {bubbles:true}));   // Freigabe und Zusammenfassung prüfen sich neu
  }

  function zeigen() {
    if (!fertig) return;
    const jetzt = typ(), box = $('artKarten');
    if (!box.children.length) for (const [k, a] of Object.entries(ARTEN)) {
      const b = document.createElement('button'); b.type = 'button'; b.dataset.typ = k; b.disabled = !a.felder;
      const n = document.createElement('b'), s = document.createElement('small');
      n.textContent = a.bild + ' ' + T(...a.name); s.textContent = T(...a.text); b.append(n, s);
      if (a.felder) b.onclick = () => waehlen(k);
      box.append(b);
    }
    for (const b of box.children) b.setAttribute('aria-pressed', b.dataset.typ === jetzt);
    $('kBesetzungTitel').textContent = {solo:T('Wer singt?','Who sings?'), band:T('Wer spielt mit?','Who is in it?'), buehne:T('Wer steht auf der Bühne?','Who is on stage?'), film:T('Figuren und Stimmen','Characters and voices')}[jetzt];
    mehrZeigen();
  }

  // --- Musikstil als Auswahl beim Song, gleiche Daten wie die Stil-Knöpfe
  function stilKurz() {
    const s = stilWert(), sel = $('stilKurz'), ids = STIL_MUSIK.map(x => x[0]), musik = s.genres.filter(g => ids.includes(g));
    const eintrag = (wert, text) => { const o = document.createElement('option'); o.value = wert; o.textContent = text; return o; };
    const name = id => { const x = STIL_MUSIK.find(y => y[0] === id); return x[1] + ' ' + t(x[2]); };
    sel.replaceChildren(eintrag('', SPR.aktiv === 'en' ? 'not chosen' : 'nicht gewählt'), ...ids.map(id => eintrag(id, name(id))));
    if (musik.length > 1) sel.append(eintrag('mehrere', musik.map(name).join(' + ')));
    sel.value = musik.length > 1 ? 'mehrere' : musik[0] || '';
    sel.onchange = () => {
      if (sel.value === 'mehrere') return;
      const w = stilWert(); w.genres = [...(sel.value ? [sel.value] : []), ...w.genres.filter(g => !ids.includes(g))].slice(0, 3);
      $('stil').value = w.genres.length || w.look ? JSON.stringify(w) : '';
      stilZeigen(); lookInfo(); bau?.zeigen(); projGeaendert();
    };
  }

  // --- Instrument je Figur: steht wie bisher in „Wer ist das?“, zum Beispiel „spielt E-Bass“
  const instrument = g => { const m = SPIELT.exec(g.beschreibung || ''); return m ? INSTRUMENTE.find(i => i[2].test(m[1])) : null; };
  const zeigtRollen = g => typ() !== 'solo' || figuren().length > 1 || !!g.singt;
  function instrumentZeile(g) {
    if (g.rolle !== 'character' || !['solo','band'].includes(typ())) return '';
    const da = instrument(g), eigen = !da && SPIELT.exec(g.beschreibung || '');
    return `<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:2px 0 4px"><span class="hinweis">🎸 ${T('Instrument:','Instrument:')}</span>
      <select data-instrument aria-label="${T('Instrument','Instrument')}" style="width:auto;padding:3px 6px;font-size:12px"><option value="">${T('keins','none')}</option>` +
      INSTRUMENTE.map(i => `<option value="${i[0]}" ${i === da ? 'selected' : ''}>${esc(T(i[0], i[1]))}</option>`).join('') +
      (eigen ? `<option value="eigen" selected>${esc(eigen[1])}</option>` : '') + '</select></div>';
  }
  function instrumentKnoepfe() {
    $('besetzung').querySelectorAll('[data-instrument]').forEach(sel => sel.onchange = () => {
      if (sel.value === 'eigen') return;
      const g = GEWAEHLT[sel.closest('tr').dataset.p], rest = (g.beschreibung || '').replace(SPIELT, '').replace(/^[,\s]+/, '').trim();
      g.beschreibung = [rest, sel.value && 'spielt ' + sel.value].filter(Boolean).join(', ');
      besetzungZeigen(); projGeaendert();
      $('kArt').dispatchEvent(new Event('change', {bubbles:true}));
    });
  }
  const mikroText = g => T('Mikrofon und Pronomen','Microphone and pronouns') + (g.mikro || g.pronomen ? ': ' + [
    {kein:T('kein Mikro','no microphone'), hand:T('Handmikro','handheld microphone'), staender:T('Mikroständer','microphone stand')}[g.mikro],
    {his:T('er / sein','he / his'), her:T('sie / ihr','she / her'), their:T('geschlechtsneutral','gender-neutral')}[g.pronomen]].filter(Boolean).join(', ') : '');

  // --- Mehr Einstellungen
  const werte = {};
  function mehrZeigen() {
    if (!fertig) return;
    if (EASY?.aktiv && !werte.easy) $('regieKlapp').open = true;   // Easy zeigt den Ablauf weiter offen
    werte.easy = !!EASY?.aktiv;
    const film = projektArt() === 'kurzfilm', kul = kulDaten(), fest = (kul.ortsplan?.length || 0) + (kul.gegenstaende?.length || 0);
    const teile = film ? 0 : $('abschnittListe').querySelectorAll('input[type=checkbox]:checked').length, szenen = bau?.daten()?.baukasten ? 1 : 0;
    const modell = $('modell').value ? optText('modell') : T('Maestro-Standard','Maestro default');
    const neu = {
      technik: [stilText(), modell, optText('aufloesung'), $('selfRefiner').checked && T('Self Refiner an','Self Refiner on')].filter(Boolean).join(' · '),
      song: [teile ? T(teile + ' Abschnitt(e) gewählt', teile + ' section(s) selected') : T('ganzer Song','whole song'), $('gesang').value && T('Gesangsspur','vocal track')].filter(Boolean).join(' · '),
      kulisse: fest ? T(fest + (fest === 1 ? ' Eintrag' : ' Einträge'), fest + (fest === 1 ? ' entry' : ' entries')) : T('keine','none'),
      baukasten: szenen ? T('ausgefüllt','filled in') : T('nicht benutzt','not used'),
      regie: T('optional','optional'),
    };
    for (const [k, v] of Object.entries(neu)) if (werte[k] !== v) { werte[k] = v; document.querySelector(`[data-mehr="${k}"] .mehrwert`).textContent = v; }
    const anders = [
      $('selfRefiner').checked && T('Self Refiner an','Self Refiner on'),
      $('modell').value && T('Modell: ','Model: ') + modell,
      $('licht').value !== 'auto' && T('Disco- und Neonlichter: ','Disco and neon lights: ') + ($('licht').value === 'aus' ? T('nie','never') : T('erlaubt','allowed')),
      teile && T(teile + ' Song-Abschnitt(e)', teile + ' song section(s)'),
      !film && $('gesang').value && T('Gesangsspur','Vocal track'),
      fest && T('Ortsplan: ','Layout: ') + neu.kulisse,
      szenen && T('Szenenbaukasten','Scene builder'),
      ($('tk_vorspann').value.trim() || $('tk_abspann').value.trim()) && T('Titelkarten','Title cards'),
      ($('lookWarn').textContent.trim() || $('kulWarn').textContent.trim()) && T('⚠ Hinweis ansehen','⚠ See note'),
    ].filter(Boolean);
    const key = anders.join('|') + SPR.aktiv;
    if (werte.kopf === key) return;
    werte.kopf = key;
    const k = $('mehrKurz'); k.replaceChildren();
    if (!anders.length) k.textContent = T('alles auf Standard','all at default');
    for (const x of anders) { const b = document.createElement('b'); b.textContent = x; k.append(b); }
  }
  function aufklappen(el) { for (let d = el.closest('details'); d; d = d.parentElement?.closest('details')) d.open = true; }
  function geladen() {   // nach dem Öffnen oder „Neu“: Bildauswahl nur offen, solange noch niemand gewählt ist
    $('bildAuswahl').open = !Object.keys(GEWAEHLT).length; $('mehrEinst').open = false; $('regieKlapp').open = !!beatRows.length || $('dialogsprache').value !== 'auto'; zeigen();
  }
  const starten = () => { fertig = true; zeigen(); };
  return {starten, typ, artName, zeigen, stilKurz, zeigtRollen, instrumentZeile, instrumentKnoepfe, mikroText, mehrZeigen, aufklappen, geladen, INSTRUMENTE};
})();
