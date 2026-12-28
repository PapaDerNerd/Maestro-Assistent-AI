// Startbild von Clip 1 ansehen, bevor gerendert wird. Nur Vorschau, am Film ändert sie nichts.
const startbild = (() => {
  const T = (de,en) => uiText(de,en);
  let auftrag = null, spaeter = [], projekt = '';
  function zeigen(p) {
    const da = p?.status !== 'rendert' && (p?.prompts||[]).length > 0;
    $('startbildBox').hidden = !da;
    if (!da) return;
    $('startbildKnopf').onclick = vorbereiten; $('startbildOk').onclick = erzeugen;
    if (projekt !== p.prepared_id) { projekt = p.prepared_id; auftrag = null; $('startbildPlan').hidden = true; $('startbildErgebnis').hidden = true; $('startbildGaeste').checked = false; $('startbildFehler').textContent = ''; }
    $('startbildTitel').textContent = T('🖼 Startbild ansehen','🖼 View the start image');
    $('startbildText').textContent = T('Maestro setzt Ort und Figuren zum ersten Bild von Clip 1 zusammen. So siehst du vor dem Rendern, ob alles passt. Es ist eine Vorschau. Der Film entsteht wie bisher aus deinen Referenzbildern und kann abweichen.',
      'Maestro combines the location and characters into the first frame of clip 1, so you can check it before rendering. This is a preview. The film is still made from your reference images and may differ.');
    $('startbildGaesteText').textContent = T('Gäste vom Ortsbild behalten','Keep the guests from the location image');
    $('startbildGaeste').onchange = () => { auftrag = null; $('startbildPlan').hidden = true; };
    $('startbildKnopf').textContent = T('🖼 Startbild vorbereiten','🖼 Prepare start image');
    $('startbildPromptTitel').textContent = T('Auftrag ansehen (Englisch)','View the instruction');
    $('startbildOk').textContent = T('OK, Bild erzeugen','OK, generate image');
  }
  async function vorbereiten() {
    $('startbildFehler').textContent = ''; $('startbildPlan').hidden = true;
    try {
      const z = await api('/api/werkstatt/startbild',{gaeste:$('startbildGaeste').checked});
      auftrag = z.prepared_id; spaeter = z.spaeter || [];
      $('startbildPrompt').textContent = z.prompt;
      $('startbildTab').innerHTML = (z.tabelle||[]).map(([a,b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join('');
      $('startbildPlan').hidden = false; $('startbildKnopf').textContent = T('↻ Neu vorbereiten','↻ Prepare again');
    } catch(e) { $('startbildFehler').textContent = '❌ '+e.message; }
  }
  async function erzeugen() {
    if (!auftrag) return;
    const id = auftrag; auftrag = null;
    $('startbildFehler').textContent = ''; $('startbildOk').disabled = true;
    try {
      let z;
      await arbeit.mit('wsBild', async info => {
        z = await api('/api/werkstatt/starten',{prepared_id:id});
        while (z.status === 'laeuft') { info(z.fortschritt?.message||''); await new Promise(f => setTimeout(f,3000)); z = await api('/api/werkstatt/status',{}); }
      });
      if (z.status !== 'fertig') throw Error(z.fehler || T('Erzeugung fehlgeschlagen','Generation failed'));
      $('startbildBild').src = '/api/vorschau?pfad='+encodeURIComponent(z.datei)+'&t='+Date.now();
      $('startbildBild').alt = T('Startbild von Clip 1','Start image of clip 1');
      $('startbildHinweis').textContent = (spaeter.length ? T('Noch nicht zu sehen, weil sie später ins Bild kommen: ','Not visible yet because they enter later: ')+spaeter.join(', ')+'. ' : '')+
        T('Gespeichert unter: ','Saved as: ')+z.datei+'. '+T('Das Bildmodell bleibt in Maestro geladen. Klick vor dem nächsten Planen dort links unten bei „System“ auf „Unload“, sonst wird Ollama sehr langsam.','The image model stays loaded in Maestro. Click “Unload” under “System” at the bottom left there before you plan again, otherwise Ollama becomes very slow.');
      $('startbildErgebnis').hidden = false;
    } catch(e) { $('startbildFehler').textContent = '❌ '+e.message; }
    finally { $('startbildOk').disabled = false; $('startbildPlan').hidden = true; $('startbildKnopf').textContent = T('↻ Noch ein Startbild','↻ Another start image'); }
  }
  return {zeigen};
})();
