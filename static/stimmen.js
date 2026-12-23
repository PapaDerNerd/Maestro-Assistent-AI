// Stimmen im fertigen Film an die Stimmproben angleichen.
const stimmen = (() => {
  let stand = '', v = null, laeuft = false;
  const T = (de,en) => uiText(de,en);
  async function zeigen(j, neu=false) {
    const box = $('stimmenBox');
    const fertig = j.projekt_status === 'fertig' && !(j.kette && (j.kette.schneidet || j.kette.fertig < j.kette.gesamt));
    if (!fertig) { box.hidden = true; stand = ''; return; }
    const key = JSON.stringify([window.PREPARED_ID,j.ausgaben]);
    if (laeuft || !neu && key === stand) return;
    stand = key;
    try { v = await api('/api/stimmen/vorschlag',{}); } catch { box.hidden = true; return; }
    if (!v.moeglich && !v.hinweis) { box.hidden = true; return; }
    box.hidden = false;
    $('stimmenTitel').textContent = T('🎙 Stimmen angleichen','🎙 Match voices');
    $('stimmenText').textContent = v.moeglich ? T('Gibt jeder Figur im ganzen Film die Stimme aus ihrer Stimmprobe. Bild, Text und Geräusche bleiben. Dein bisheriger Film bleibt erhalten.',
      'Gives every character the voice from their voice sample throughout the film. Picture, words and sounds stay. Your current film is kept.') : v.grund;
    $('stimmenInhalt').hidden = !v.moeglich;
    if (!v.moeglich) return;
    $('stimmenListe').innerHTML = v.zeilen.map((z,i) => `<div class="stimmZeile"><button type="button" class="knopf zweit" data-hoeren="${i}" aria-label="${T('Zeile anhören','Play line')}">▶</button>
      <label>${T('ab','from')} <input type="number" min="0" max="${v.dauer}" step="0.05" value="${z.von}" data-von="${i}"> s</label>
      <span><b>${esc(z.name || '?')}</b>: ${esc(z.text)}${z.probe ? '' : ' <span class="hinweis">· '+T('ohne Stimmprobe, bleibt wie sie ist','no voice sample, stays as is')+'</span>'}</span></div>`).join('');
    $('stimmenHinweis').textContent = T('Spricht bei ▶ schon die nächste Figur mit, ändere die Startzeit.','If ▶ already includes the next character, change the start time.');
    $('stimmenDetails').textContent = T('Wer spricht wann? Anhören oder ändern','Who speaks when? Listen or adjust');
    $('stimmenStart').textContent = v.fertig ? T('🎙 Noch einmal angleichen','🎙 Match again') : T('🎙 Stimmen jetzt angleichen','🎙 Match voices now');
    const film = $('stimmenVideo'); film.hidden = !v.fertig;
    if (v.fertig) film.src = medienUrl(v.fertig); else film.removeAttribute('src');
    $('stimmenFertig').textContent = v.fertig ? T('✅ Dein Film mit angeglichenen Stimmen:','✅ Your film with matched voices:') : '';
    $('stimmenListe').querySelectorAll('[data-hoeren]').forEach(b => b.onclick = () => hoeren(+b.dataset.hoeren));
    $('stimmenStart').onclick = starten;
  }
  const zeiten = () => [...$('stimmenListe').querySelectorAll('[data-von]')].map(e => +e.value);
  function hoeren(i) {
    const z = zeiten(), a = $('stimmenTon'), bis = z[i+1] ?? v.dauer;
    const spielen = () => { a.currentTime = z[i]; a.play(); };
    a.ontimeupdate = () => { if (a.currentTime >= bis) a.pause(); };
    if (a.dataset.name === v.quelle && a.readyState) return spielen();
    a.dataset.name = v.quelle; a.onloadedmetadata = spielen; a.src = medienUrl(v.quelle);
  }
  async function starten() {
    $('stimmenFehler').textContent = ''; $('stimmenTon').pause(); laeuft = true;
    try {
      const a = await api('/api/stimmen/angleichen',{bestaetigt:true,quelle:v.quelle,von:zeiten()});
      if (a.fehler) $('stimmenFehler').textContent = '❌ '+a.fehler;
    } catch(e) { $('stimmenFehler').textContent = '❌ '+e.message; }
    laeuft = false; stand = ''; ERGEBNIS_STAND = ''; jobVerfolgen();
  }
  return {zeigen};
})();
