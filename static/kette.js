// Kurzfilm von Anfang an nahtlos rendern: Auswahl bei der Freigabe und Karte zwischen den Clips.
const kette = (() => {
  let clips = [], stand = null, karteStand = '', promptClip = 0, promptAlt = '';
  const T = (de,en) => uiText(de,en);
  const modus = () => $('ketteWahl').hidden ? '' : document.querySelector('input[name=ketteModus]:checked')?.value || '';

  async function wahlZeigen(p) {
    $('ketteWahl').hidden = true;
    if (p?.art !== 'kurzfilm' || p.status !== 'wartet_auf_ok') return;
    let r; try { r = await api('/api/kette/vorschlag',{}); } catch { return; }
    if (!r.moeglich) return;
    clips = r.clips;
    const wahl = [['',T('Wie bisher','As before'),T('Maestro rendert alle Clips in einem Auftrag mit Referenzbildern.','Maestro renders all clips in one job with reference images.')],
      ['pause',T('🔗 Nahtlos, mit Pause','🔗 Seamless, with pause'),T('Jeder Clip beginnt mit dem letzten Bild des vorigen. Nach jedem Clip siehst du ihn an und entscheidest.','Each clip starts with the last frame of the previous one. You review every clip and decide.')],
      ['durch',T('🔗 Nahtlos, ohne Pause','🔗 Seamless, without pause'),T('Alle Clips laufen nacheinander durch, zum Beispiel über Nacht. Dein OK gilt für alle.','All clips run one after another, for example overnight. Your OK covers all of them.')]];
    $('ketteWahl').innerHTML = '<legend>'+T('Wie sollen die Clips entstehen?','How should the clips be made?')+'</legend>' +
      wahl.map(([w,titel,text],i) => `<label class="ketteZeile"><input type="radio" name="ketteModus" value="${w}" ${i?'':'checked'}> <span><b>${titel}</b><br><span class="hinweis">${text}</span></span></label>`).join('') +
      '<div id="ketteClips" hidden>' + clips.map(c => `<label class="ketteZeile"><input type="checkbox" data-neu="${c.nr}" ${c.neu?'checked':''}> <span>${T('Clip '+c.nr+' neu mit Referenzbildern beginnen','Start clip '+c.nr+' afresh with reference images')}${c.grund?' <span class="hinweis">· '+esc(c.grund)+'</span>':''}</span></label>`).join('') +
      '<p class="hinweis">'+T('Haken setzen, wenn ein Schnitt gewollt ist oder eine Figur neu dazukommt.','Tick this for an intended cut or when a new character joins.')+
      (r.stimmproben.length ? ' '+T('Stimmproben wirken in nahtlosen Clips erst am Ende: Im fertigen Film gibt es dafür den Knopf „Stimmen angleichen“.','In seamless clips, voice samples take effect at the end: use “Match voices” on the finished film.') : '')+'</p></div>';
    $('ketteWahl').hidden = false;
    $('ketteWahl').onchange = () => { $('ketteClips').hidden = !modus(); $('okHaken').checked = false; renderKnopfPruefen(); };
  }
  async function starten(zeit_ok) {
    await api('/api/kette/starten',{bestaetigt:true,zeit_ok,prepared_id:window.PREPARED_ID||'',modus:modus(),
      neu:[...document.querySelectorAll('[data-neu]:checked')].map(e => +e.dataset.neu)});
    $('renderInfo').textContent = '';
    ansehen();
  }
  function ansehen() { ERGEBNIS_STAND = ''; zuSeite('render'); jobVerfolgen(); standHolen(); auslastungStarten(); }

  async function weiter(daten) {
    $('ketteFehler').textContent = '';
    const text = $('kettePrompt').value;
    if (promptClip === (daten.ab || stand.fertig+1) && text.trim() && text !== promptAlt) daten.prompt = text;
    $('ketteKnoepfe').querySelectorAll('button').forEach(b => b.disabled = true);
    try { await api('/api/kette/weiter',{bestaetigt:true,...daten}); $('ketteKarte').hidden = true; karteStand = ''; ansehen(); }
    catch(e) { $('ketteFehler').textContent = '❌ '+e.message; $('ketteKnoepfe').querySelectorAll('button').forEach(b => b.disabled = false); }
  }
  async function promptHolen() {
    promptClip = +$('kettePromptClip').value; $('ketteFehler').textContent = '';
    try { const r = await api('/api/kette/prompt',{clip:promptClip}); promptAlt = r.prompt; $('kettePrompt').value = r.prompt; }
    catch(e) { $('ketteFehler').textContent = '❌ '+e.message; }
  }
  function zeigen(j) {
    const k = stand = j.kette, karte = $('ketteKarte');
    if (!k || k.status === 'laeuft' || k.schneidet) { karte.hidden = true; karteStand = ''; return; }
    const neu = JSON.stringify([k,j.fehler]); if (neu === karteStand) return;   // Eingaben nicht überschreiben
    karteStand = neu; karte.hidden = false;
    if (k.fertig >= k.gesamt) return fertigZeigen(k);
    $('ketteClip').hidden = true;
    const n = k.fertig, naechster = n+1;
    $('ketteTitel').textContent = n ? T('Clip '+n+' von '+k.gesamt+' ansehen','Review clip '+n+' of '+k.gesamt) : T('Clip 1 ist noch nicht fertig','Clip 1 is not finished yet');
    $('ketteText').textContent = {wartet:T('Gefällt dir der Clip? Der nächste beginnt genau mit seinem letzten Bild.','Do you like the clip? The next one starts with exactly its last frame.'),
      gestoppt:T('Du hast abgebrochen. Fertige Clips bleiben erhalten.','You cancelled. Finished clips are kept.'),
      fehler:T('Ein Clip ist fehlgeschlagen. Fertige Clips bleiben erhalten.','A clip failed. Finished clips are kept.'),
      unterbrochen:T('Der Assistent wurde beim Rendern beendet. Du kannst hier weitermachen.','The assistant was closed while rendering. You can continue here.')}[k.status] || '';
    const v = $('ketteVideo'); v.hidden = !k.datei; if (k.datei) v.src = medienUrl(k.datei); else v.removeAttribute('src');
    $('ketteKnoepfe').innerHTML = `<button type="button" class="knopf gross" data-k="weiter">✅ ${n?T('Passt, Clip '+naechster+' rendern','Good, render clip '+naechster):T('Clip 1 rendern','Render clip 1')}</button>` +
      (n ? ` <button type="button" class="knopf zweit" data-k="noch">↻ ${T('Clip '+n+' noch mal','Redo clip '+n)}</button>` : '') +
      (k.gesamt-n > 1 ? ` <button type="button" class="knopf zweit" data-k="durch">⏩ ${T('Rest ohne Pause','Rest without pause')}</button>` : '');
    const tun = {weiter:{modus:'pause'},noch:{ab:n,modus:'pause'},durch:{modus:'durch'}};
    $('ketteKnoepfe').querySelectorAll('button').forEach(b => b.onclick = () => weiter({...tun[b.dataset.k]}));
    const frei = [naechster,n].filter(c => c > 1 && !k.neu.includes(c));
    promptClip = 0; promptAlt = ''; $('kettePrompt').value = '';
    $('kettePromptBox').hidden = !frei.length; $('kettePromptBox').open = false;
    $('kettePromptTitel').textContent = T('Prompt ansehen oder ändern (Englisch)','View or edit prompt');
    $('kettePromptClip').innerHTML = frei.map(c => `<option value="${c}">Clip ${c}</option>`).join('');
    $('kettePromptClip').hidden = false;
    $('kettePromptClip').onchange = promptHolen;
    $('kettePromptBox').ontoggle = () => { if ($('kettePromptBox').open && !promptClip) promptHolen(); };
  }
  // Film vollständig: einzelne Clips ansehen und erneuern
  function fertigZeigen(k) {
    $('ketteTitel').textContent = T('Dein Film ist fertig','Your film is finished');
    $('ketteText').textContent = T('Passt ein Clip nicht? Wähle ihn aus. „Nur diesen Clip neu“ behält sein erstes und letztes Bild, die anderen Clips bleiben. Danach wird der Film neu geschnitten.',
      'Is one clip not right? Select it. “Redo only this clip” keeps its first and last frame and leaves the other clips alone. The film is joined again afterwards.');
    const wahl = $('ketteClip');
    wahl.hidden = false; wahl.setAttribute('aria-label',T('Clip auswählen','Select clip'));
    wahl.innerHTML = k.dateien.map((d,i) => `<option value="${i+1}">Clip ${i+1}</option>`).join('');
    const setzen = () => {
      const nr = +wahl.value, letzter = nr === k.gesamt;
      $('ketteVideo').hidden = false; $('ketteVideo').src = medienUrl(k.dateien[nr-1]);
      $('ketteKnoepfe').innerHTML = (k.nur.includes(nr) ? `<button type="button" class="knopf gross" data-k="nur">↻ ${T('Nur Clip '+nr+' neu','Redo only clip '+nr)}</button>` : '') +
        (letzter ? '' : ` <button type="button" class="knopf zweit" data-k="ab">↻ ${T('Ab Clip '+nr+' alles neu','Redo everything from clip '+nr)}</button>`);
      const nur = $('ketteKnoepfe').querySelector('[data-k=nur]'); if (nur) nur.onclick = () => neuDrehen(nr);
      const ab = $('ketteKnoepfe').querySelector('[data-k=ab]'); if (ab) ab.onclick = () => abHier(nr);
      promptClip = 0; promptAlt = ''; $('kettePrompt').value = ''; $('ketteFehler').textContent = '';
      $('kettePromptBox').hidden = !k.nur.includes(nr) || k.neu.includes(nr) && letzter; $('kettePromptBox').open = false;
    };
    wahl.onchange = setzen;
    $('kettePromptTitel').textContent = T('Prompt ansehen oder ändern (Englisch)','View or edit prompt');
    $('kettePromptClip').hidden = true;
    $('kettePromptBox').ontoggle = async () => {
      if (!$('kettePromptBox').open || promptClip) return;
      promptClip = +wahl.value;
      try { const r = await api('/api/kette/prompt',{clip:promptClip,nur:true}); promptAlt = r.prompt; $('kettePrompt').value = r.prompt; }
      catch(e) { $('ketteFehler').textContent = '❌ '+e.message; }
    };
    setzen();
  }
  async function neuDrehen(nr) {
    if (!confirm(T('Clip '+nr+' jetzt neu rendern?','Render clip '+nr+' again now?'))) return;
    await weiter({ab:nr,nur:true});
  }
  function abHier(nr) {
    if (!confirm(T('Clip '+nr+' neu rendern? Danach entstehen auch die folgenden Clips neu, weil sie an ihn anschließen.','Redo clip '+nr+'? The following clips are redone afterwards because they continue from it.'))) return;
    api('/api/kette/weiter',{bestaetigt:true,ab:nr}).then(ansehen).catch(e => alert(e.message));
  }
  return {wahlZeigen,modus,starten,zeigen,abHier,neuDrehen};
})();
