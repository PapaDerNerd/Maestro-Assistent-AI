// Zufalls-Drehbuch für kurze Tests und der Speichern-Knopf auf den Profi-Seiten 2 bis 4.
const zufall = (() => {
  const T = (de,en) => uiText(de,en);
  let zuletzt = '';
  const mische = l => l.map(x => [Math.random(),x]).sort((a,b) => a[0]-b[0]).map(x => x[1]);
  // Gewählte Figuren und Ort bleiben. Sonst kommen sie aus der Darsteller-Bibliothek.
  function besetzung() {
    const da = Object.entries(GEWAEHLT), figur = da.filter(([,g]) => g.rolle === 'character' && (g.label||'').trim()), ort = da.filter(([,g]) => g.rolle === 'scene');
    if (figur.length) return [...mische(figur).slice(0,2), ...mische(ort).slice(0,1)];
    const frei = mische(DARSTELLER.filter(d => BILDER.includes(d.bild)));
    const als = d => [d.bild,{label:d.name,rolle:d.rolle,beschreibung:d.beschreibung||'',stimme:d.stimme||'',stimmtext:d.stimmtext||'',steckbrief:d.steckbrief||'',pronomen:d.pronomen||'',mikro:d.mikro||''}];
    const wer = frei.filter(d => d.rolle === 'character'), orte = frei.filter(d => d.rolle === 'scene');
    return [...wer.slice(0,1+Math.round(Math.random())), ...(ort.length ? [] : orte.slice(0,Math.round(Math.random())))].map(als).concat(ort.slice(0,1));
  }
  async function wuerfeln() {
    const info = $('umschreibInfo');
    if ((PROJ_GEAENDERT && $('szenen').value.trim() && $('szenen').value !== wuerfeln.text || !wuerfeln.text && $('szenen').value.trim()) &&
        !confirm(T('Neues Testprojekt beginnen? Nicht gespeicherte Eingaben gehen verloren. Gespeicherte Projekte bleiben erhalten.','Start a new test project? Unsaved entries are lost. Saved projects stay.'))) return;
    try {
      const wahl = besetzung(), figuren = wahl.filter(([,g]) => g.rolle === 'character').map(([,g]) => g.label), ort = wahl.find(([,g]) => g.rolle === 'scene');
      const z = await api('/api/zufall',{figuren,ort:ort?.[1].label||'',zuletzt,sprache:SPRACHE==='en'?'en':'de'});
      zuletzt = z.titel;
      const uhr = new Date(), titel = T('Zufall ','Random ')+z.titel+' '+String(uhr.getHours()).padStart(2,'0')+String(uhr.getMinutes()).padStart(2,'0')+String(uhr.getSeconds()).padStart(2,'0');
      // Eigener Name, damit das Speichern kein vorhandenes Projekt überschreibt
      await formularSetzen({art:'kurzfilm',song:'',liedtext:'',gesang:'',stil:'',style:'',erfinden:false,dialogsprache:'auto',format:$('format').value,modell:$('modell').value,aufloesung:$('aufloesung').value,selfRefiner:$('selfRefiner').checked,
        tk_vorspann:'',tk_vorspann_unter:'',tk_abspann:'',tk_abspann_unter:'',name:titel,dauer:z.dauer,briefing:z.briefing,szenen:z.szenen,besetzung:Object.fromEntries(wahl)});
      wuerfeln.text = z.szenen; $('eingabenListe').value = ''; $('szenen').dispatchEvent(new Event('input',{bubbles:true})); projGeaendert();
      info.textContent = '🎲 '+z.titel+' · '+T('10 Sekunden','10 seconds')+(figuren.length ? ' · '+T('mit ','with ')+figuren.join(T(' und ',' and '))
        : '. '+T('Noch ohne Bild: Bitte bei den Figuren ein Bild wählen und so nennen: ','No image yet: please choose a character image and name it: ')+z.namen.join(', '));
    } catch(e) { info.textContent = '❌ '+e.message; }
  }
  async function sichern() {
    const info = $('profiSpeichernInfo'), offen = STAND.name || '', formular = $('name').value.trim();
    // Seite 4 kann einen anderen Auftrag zeigen als Seite 1. Dann würde das falsche Projekt gespeichert.
    if (!formular || offen && offen !== formular) { info.textContent = T('Bitte das Projekt zuerst unter „1 · Projekt“ öffnen. Dann speichert der Knopf genau dieses Projekt.','Please open the project under “1 · Project” first. The button then saves exactly that project.'); return; }
    try { info.textContent = '✅ '+T('gespeichert als ','saved as ')+'„'+await eingabenSpeichern(false)+'“'; }
    catch(e) { info.textContent = '❌ '+e.message; }
  }
  function start() {
    $('zufallKnopf').textContent = '🎲 '+T('Zufalls-Drehbuch (10 s)','Random script (10 s)');
    $('zufallKnopf').title = T('Würfelt eine kleine Begebenheit für einen kurzen Test. Gewählte Figuren und Orte bleiben, sonst kommen sie aus deiner Darsteller-Bibliothek.','Rolls a small event for a short test. Selected characters and places stay, otherwise they come from your cast library.');
    $('zufallKnopf').onclick = wuerfeln;
    const k = $('profiSpeichernKnopf'); k.textContent = '💾 '+T('Speichern','Save'); k.title = T('Alle Eingaben speichern (Strg+S)','Save all entries (Ctrl+S)'); k.onclick = sichern;
    const zeigen = () => { const s = document.querySelector('.seite.aktiv')?.id, an = ['pruefung','freigabe','render'].includes(s); if ($('profiSpeichern').hidden === an) { $('profiSpeichern').hidden = !an; $('profiSpeichernInfo').textContent = ''; } };
    document.querySelectorAll('.seite').forEach(s => new MutationObserver(zeigen).observe(s,{attributes:true,attributeFilter:['class']})); zeigen();
  }
  return {start};
})();
