// Freiwillige KI-Chats zum Kopieren: Song anhören, Drehbuch prüfen, Ortsplan aus dem Bild, Plan gegenlesen.
// Es wird nichts automatisch verschickt. Jede Antwort bleibt ein Vorschlag, bis ein Knopf sie übernimmt.
const helfer = (() => {
  const T = (de,en) => uiText(de,en), kaesten = {};
  const el = (parent,tag,text='',klasse='') => regieElement(parent,tag,text,klasse);
  const ARTEN = {
    song: {ziele:['gemini','chatgpt'], titel:['🎧 Song von einer KI anhören lassen (optional)','🎧 Let an AI listen to the song (optional)'],
      text:['Die KI hört Stimmung, Aufbau und Höhepunkte und schlägt Bildideen und ein Briefing vor. Ollama kann nur den Text lesen. Bitte die Songdatei im Chat selbst anhängen.',
        'The AI hears mood, structure and peaks and suggests visual ideas and a brief. Ollama can only read the lyrics. Please attach the song file in the chat yourself.']},
    drehbuch: {ziele:['claude','gemini','chatgpt'], titel:['🔍 Drehbuch von einer KI prüfen lassen (optional)','🔍 Let an AI check the script (optional)'],
      text:['Die KI sucht Lücken im Ablauf und schlägt eine passende Länge vor. Gesprochene Zeilen bleiben Wort für Wort.',
        'The AI looks for gaps in the sequence and suggests a fitting length. Spoken lines stay word for word.']},
    ort: {ziele:['claude','gemini','chatgpt'], titel:['🖼 Ortsbild von einer KI lesen lassen (optional)','🖼 Let an AI read the location image (optional)'],
      text:['Eine Alternative, wenn das lokale Bildmodell sich schwertut. Bitte das Ortsbild im Chat selbst anhängen.',
        'An alternative when the local image model struggles. Please attach the location image in the chat yourself.']},
    gegenlesen: {ziele:['claude','gemini','chatgpt'], titel:['🔍 Plan vor dem Rendern gegenlesen lassen (optional)','🔍 Have the plan proofread before rendering (optional)'],
      text:['Die KI sucht Widersprüche in allen Clips, zum Beispiel doppelte Figuren oder Gegenstände, die springen. Sie schreibt keine neuen Prompts. Referenzbilder kannst du im Chat zusätzlich anhängen.',
        'The AI looks for contradictions in all clips, such as duplicate characters or props that jump. It does not write new prompts. You can also attach reference images in the chat.']},
  };
  const promptFelder = () => [...document.querySelectorAll('#clipTab textarea[data-feld="video_prompt"]')];
  function daten(art) {
    const d = regieDaten();
    d.helfer = art;
    if (art === 'song') d.liedtext = $('liedtext').value;
    if (art === 'ort') d.ort = GEWAEHLT[$('kulBildwahl').value]?.steckbrief || '';
    if (art === 'gegenlesen') { d.prompts = promptFelder().map(f => f.value); d.dauern = promptFelder().map(f => Number(f.dataset.dauer)); }
    return d;
  }
  function knopf(parent,text,fn,klasse='knopf zweit klein') {
    const b = el(parent,'button',text,klasse); b.type = 'button'; b.onclick = () => fn(b); return b;
  }
  const erledigt = b => { b.disabled = true; b.textContent = '✓ '+T('übernommen','applied'); };
  function anhaengen(text) {
    $('briefing').value = [$('briefing').value.trim(),text].filter(Boolean).join('\n\n');
    $('briefing').dispatchEvent(new Event('input',{bubbles:true})); projGeaendert();
  }
  const zeigen = {
    song(r,z) {
      for (const [de,en,wert] of [['Stimmung','Mood',r.stimmung],['Instrumente','Instruments',r.instrumente],['Tempo','Tempo',r.tempo]])
        if (wert) { const p = el(z,'p'); el(p,'b',T(de,en)+' '); el(p,'span',wert); }
      if (r.aufbau.length) {
        el(z,'h4',T('Aufbau (Zeiten ungefähr)','Structure (approximate times)'));
        const tab = el(z,'table');
        for (const a of r.aufbau) { const tr = el(tab,'tr'); el(tr,'td',a.zeit); el(tr,'td',a.teil); el(tr,'td',a.energie ? '●'.repeat(a.energie)+'○'.repeat(5-a.energie) : ''); el(tr,'td',a.bild); }
      }
      if (r.bildideen.length) {
        el(z,'h4',T('Bildideen','Visual ideas'));
        for (const i of r.bildideen) { const p = el(z,'p',i+' '); knopf(p,T('Ins Briefing','Add to brief'),b => { anhaengen(T('Bildidee: ','Visual idea: ')+i); erledigt(b); }); }
      }
      el(z,'h4',T('Vorschlag fürs Briefing','Suggested brief')); el(z,'p',r.briefing);
      const bar = el(z,'div','','kulBar');
      knopf(bar,T('Briefing übernehmen','Use this brief'),b => {
        const aufbau = r.aufbau.filter(a => a.teil && a.bild).map(a => a.teil+': '+a.bild).join(' ');
        briefingEinsetzen({briefing:r.briefing+(aufbau ? '\n\n'+T('Songaufbau. ','Song structure. ')+aufbau : '')});
        $('briefing').dispatchEvent(new Event('input',{bubbles:true})); projGeaendert(); erledigt(b);
      },'knopf klein');
      if (r.style && !$('style').value.trim()) knopf(bar,T('Musikstil eintragen','Fill in music style'),b => { $('style').value = r.style; $('style').dispatchEvent(new Event('input',{bubbles:true})); projGeaendert(); erledigt(b); });
    },
    drehbuch(r,z) {
      if (r.dauer) {
        const p = el(z,'p'); el(p,'b',T('Empfohlene Länge: ','Recommended length: ')+r.dauer+' s '); el(p,'span',r.grund+' ');
        if (r.dauer !== Number($('dauer').value)) knopf(p,T('Länge übernehmen','Use this length'),b => { $('dauer').value = r.dauer; $('dauer').dispatchEvent(new Event('input',{bubbles:true})); projGeaendert(); erledigt(b); });
      }
      if (!r.hinweise.length) el(z,'p',T('Keine Probleme gemeldet.','No problems reported.'));
      else { const ul = el(z,'ul'); for (const h of r.hinweise) { const li = el(ul,'li'); el(li,'b',Number(h.szene) ? T('Szene ','Scene ')+h.szene+' · ' : ''); el(li,'span',h.problem+(h.vorschlag ? ' → '+h.vorschlag : '')); } }
      if (r.abgelehnt) el(z,'p',r.abgelehnt+' '+T('Das überarbeitete Drehbuch wird deshalb nicht angeboten.','The revised script is therefore not offered.'),'w-gelb');
      if (r.drehbuch) {
        el(z,'h4',T('Überarbeitetes Drehbuch','Revised script')); el(z,'p',r.drehbuch).style.whiteSpace = 'pre-wrap';
        knopf(z,T('Drehbuch übernehmen','Use this script'),b => {
          DREHBUCH_VORHER = $('szenen').value; $('rueckKnopf').style.display = '';
          $('szenen').value = r.drehbuch; $('szenen').dispatchEvent(new Event('input',{bubbles:true})); projGeaendert(); erledigt(b);
        },'knopf klein');
      }
    },
    async ort(r,z) { await kulAktion('chat',r); el(z,'p',$('kulInfo').textContent); },
    gegenlesen(r,z) {
      if (!r.befunde.length) { el(z,'p',T('Keine Widersprüche gemeldet. Eine Garantie ist das nicht.','No contradictions reported. This is no guarantee.')); return; }
      const knoepfe = [];
      const einsetzen = (x,b) => {
        const feld = promptFelder()[x.clip-1], teile = feld?.value.split(x.stelle)||[];
        if (teile.length !== 2) { b.disabled = true; b.textContent = T('Stelle nicht mehr eindeutig','Passage no longer unique'); return; }
        feld.value = teile[0]+x.ersatz+teile[1]; feld.dispatchEvent(new Event('input')); erledigt(b);
        $('pruefStatus').textContent = T('Clips geändert. Bitte „Änderungen prüfen lassen“ wählen.','Clips changed. Please check the changes again.');
      };
      for (const x of r.befunde) {
        const k = el(z,'div','','befundZeile'), links = el(k,'b',['🔴','🟡','⚪'][x.schwere]+' '+(x.clip ? 'Clip '+x.clip : T('Ganzer Film','Whole film'))), rechts = el(k,'div');
        el(rechts,'div',x.problem);
        if (x.stelle && x.ersatz) { el(rechts,'div','– '+x.stelle,'hinweis'); el(rechts,'div','+ '+x.ersatz,'hinweis'); }
        if (x.geht) knoepfe.push([x,knopf(rechts,T('In den Clip übernehmen','Apply to clip'),b => einsetzen(x,b))]);
        else if (x.grund) el(rechts,'div',x.grund,'hinweis');
      }
      if (knoepfe.length > 1) knopf(z,T('Alle möglichen übernehmen','Apply all possible'),b => { for (const [x,k] of knoepfe) if (!k.disabled) einsetzen(x,k); erledigt(b); });
    },
  };
  function leeren(art) {
    for (const [name,k] of Object.entries(kaesten)) if (!art || art === name) { k.box.hidden = true; k.auftrag.value = k.antwort.value = k.info.textContent = ''; k.ergebnis.replaceChildren(); }
  }
  async function kopieren(art,ziel) {
    const k = kaesten[art]; k.info.textContent = ''; k.ergebnis.replaceChildren();
    try {
      const r = await api('/api/helfer_auftrag',daten(art));
      k.auftrag.value = r.auftrag; k.antwort.value = ''; k.box.hidden = false;
      k.link.href = KI[ziel].url; k.link.textContent = T(KI[ziel].name+' öffnen ↗','Open '+KI[ziel].name+' ↗');
      let ok = false; try { await navigator.clipboard.writeText(r.auftrag); ok = true; } catch(e) {}
      if (!ok) k.auftrag.closest('details').open = true;
      k.info.textContent = ok ? '✅ '+T('Auftrag kopiert. Chat öffnen, mit Strg+V einfügen'+(['song','ort'].includes(art) ? ', Datei anhängen' : '')+', Antwort kopieren und hier einfügen.',
        'Request copied. Open the chat, paste with Ctrl+V'+(['song','ort'].includes(art) ? ', attach the file' : '')+', copy the response and paste it here.')
        : T('Bitte den Auftrag unten markieren und mit Strg+C kopieren.','Please select the request below and copy it with Ctrl+C.');
    } catch(e) { k.info.textContent = '❌ '+e.message; }
  }
  async function lesen(art,b) {
    const k = kaesten[art]; k.ergebnis.replaceChildren(); b.disabled = true;
    try {
      if (!k.antwort.value.trim()) throw Error(T('Bitte die Antwort einfügen.','Paste the response.'));
      const r = await api('/api/helfer_antwort',{...daten(art),antwort:k.antwort.value});
      await zeigen[art](r,k.ergebnis); k.info.textContent = T('Antwort gelesen. Übernommen wird nur, was du anklickst.','Response read. Only what you click is applied.');
      if (art === 'ort') k.info.textContent = '';
    } catch(e) { k.info.textContent = '❌ '+e.message; }
    finally { b.disabled = false; }
  }
  function start() {
    for (const [art,a] of Object.entries(ARTEN)) {
      const d = $('helfer_'+art); d.replaceChildren();
      const k = kaesten[art] = {};
      el(d,'summary',T(...a.titel)); el(d,'p',T(...a.text),'hinweis');
      const bar = el(d,'div','','kulBar');
      for (const ziel of a.ziele) knopf(bar,'📋 '+T('Auftrag für ','Request for ')+KI[ziel].name,() => kopieren(art,ziel));
      k.info = el(d,'p','','hinweis'); k.info.setAttribute('role','status');
      k.box = el(d,'div'); k.box.hidden = true;
      k.link = el(k.box,'a','','knopf zweit klein'); k.link.target = '_blank'; k.link.rel = 'noopener noreferrer'; k.link.style.display = 'inline-block'; k.link.style.textDecoration = 'none';
      const ansehen = el(k.box,'details'); el(ansehen,'summary',T('Auftrag ansehen','View request'));
      k.auftrag = el(ansehen,'textarea'); k.auftrag.readOnly = true; k.auftrag.rows = 6; k.auftrag.setAttribute('aria-label',T('Auftrag','Request'));
      k.antwort = el(k.box,'textarea'); k.antwort.rows = 4; k.antwort.placeholder = T('Antwort (JSON) hier einfügen','Paste the response (JSON) here'); k.antwort.setAttribute('aria-label',k.antwort.placeholder);
      knopf(k.box,T('Antwort prüfen','Check response'),b => lesen(art,b),'knopf klein');
      k.ergebnis = el(d,'div','','helferErgebnis');
    }
  }
  let plan = null;
  return {start, leeren, planZeigen(p) {
    $('helfer_gegenlesen').hidden = !(p?.clips_anzeige||[]).length || p.status === 'rendert';
    if (plan !== (p?.name||'')) { plan = p?.name||''; leeren('gegenlesen'); }
  }};
})();
