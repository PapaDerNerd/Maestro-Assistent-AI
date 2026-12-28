// Eingaben nur während der Vorbereitung sperren. Render, stille Prüfungen
// beim Tippen und das Warten auf eine externe Chat-Antwort bleiben bedienbar.
const arbeit = (() => {
  const dialog = document.getElementById('arbeitDialog');
  const feld = id => dialog.querySelector('#arbeit' + id);
  const aktiv = new Map();
  let timer, start;
  const jobs = {
    plan:'plan', konzept_neu:'konzept', konzept_uebernehmen:'prompts',
    claude_antwort:'prompts', pruefen:'pruefen', song_analyse:'analyse',
    test_pruefen:'test', 'stimmen/angleichen':'stimmen', 'benchmark/pruefen':'benchmark_pruefen'
  };
  const phasen = new Map(Object.entries({
    kulisse:['Ortsplan und Gegenstände werden vorbereitet','Preparing layout and objects'],
    'werkstatt/stimme':['Stimmbeschreibung wird geprüft','Checking voice description'],
    'werkstatt/neues_bild':['Bildbeschreibung wird geprüft','Checking image description'],
    'werkstatt/bild':['Bildänderung wird geprüft','Checking image edit'],
    'werkstatt/startbild':['Startbild wird vorbereitet','Preparing the start image'],
    wsBild:['Maestro erzeugt das Bild','Maestro is generating the image'],
    wsStimme:['Maestro erzeugt die Stimme','Maestro is generating the voice'],
    plan:['Szenen und Konzept werden geplant','Planning scenes and concept'],
    konzept:['Konzept wird erstellt','Creating concept'],
    prompts:['Prompts werden erstellt und geprüft','Preparing and checking prompts'],
    look:['Bildstil wird angepasst','Updating visual style'],
    duplizieren:['Projekt wird kopiert','Copying project'],
    pruefen:['Änderungen werden geprüft','Checking changes'],
    stimmen:['Stimmen werden angeglichen','Matching voices'],
    test:['Testclip wird geprüft','Checking test clip'],
    benchmark_pruefen:['Benchmark wird geprüft','Checking benchmark'],
    analyse:['Song wird analysiert','Analysing song'],
    steckbrief_aus_bild:['Bild wird analysiert','Analysing image'],
    steckbrief_antwort:['Steckbrief wird geprüft','Checking profile'],
    steckbrief_uebersetzen:['Steckbrief wird übersetzt','Translating profile'],
    ki_regie:['Projekt wird analysiert','Analysing project'],
    vision:['Bilder und Projekt werden analysiert','Analysing images and project'],
    briefing_vorschlag:['Briefing wird erstellt','Preparing brief'],
    briefing_antwort:['Briefing wird geprüft','Checking brief'],
    handlung:['Bewegungen werden aus dem Drehbuch vorbereitet','Preparing movements from the script'],
    drehbuch_umschreiben:['Drehbuch wird überarbeitet','Revising screenplay'],
    prompt_fix:['Prompt wird korrigiert','Correcting prompt'],
    prompt_sprache:['Prompt wird übersetzt','Translating prompt'],
    vorschlag:['Vorschlag wird erstellt','Preparing suggestion'],
    'nachdreh/prompt':['Nachdreh wird vorbereitet','Preparing retake'],
    'nachdreh/pruefen':['Nachdreh wird geprüft','Checking retake'],
    'nachdreh/reihe_pruefen':['Nachdrehs werden geprüft','Checking retakes']
  }));
  function anzeigen() {
    const [phase, detail] = Array.from(aktiv.values()).pop();
    feld('Phase').textContent = uiText(...phasen.get(phase));
    feld('Detail').textContent = detail;
  }
  function zeit() {
    const s = Math.floor((performance.now() - start) / 1000);
    feld('Zeit').textContent = [Math.floor(s/60),s%60].map(n=>String(n).padStart(2,'0')).join(':');
  }
  async function mit(phase, fn, token=null) {
    let stoppen;
    const id = Symbol();
    aktiv.set(id,[phase,'']);
    try {
      anzeigen();
      if (typeof laufzeitUI !== 'undefined') {
        laufzeitUI.anzeigen(null);
        if(token!==null) stoppen=laufzeitUI.beobachten(token,()=>Array.from(aktiv.keys()).pop()===id,
          sek=>{start=performance.now()-1000*sek;zeit();});
      }
      if (!dialog.open) {
        feld('Titel').textContent = uiText('Dein PC arbeitet','Your computer is working');
        feld('Info').textContent = uiText('Eingaben im Assistenten sind vorübergehend gesperrt. Du kannst weiterarbeiten, sobald dieses Fenster schließt.',
          'Input in the assistant is temporarily locked. You can continue when this window closes.');
        dialog.showModal();
        start = performance.now();
        zeit();
        timer = setInterval(zeit,1000);
      }
      return await fn(detail => { aktiv.set(id,[phase, detail]); anzeigen(); });
    } finally {
      stoppen?.();
      if (typeof laufzeitUI !== "undefined") laufzeitUI.anzeigen(null);
      aktiv.delete(id);
      if (aktiv.size) anzeigen();
      else { clearInterval(timer); dialog.close(); }
    }
  }
  // Nur Statusabfragen wiederholen, niemals den Auftrag erneut senden.
  async function warten(art, info) {
    let fehler = 0;
    for (;;) {
      await new Promise(resolve => setTimeout(resolve,800));
      let a;
      try {
        a = await anfrage('/api/aufgabe', undefined, AbortSignal.timeout(12000));
        if (typeof a.laeuft !== 'boolean') throw new Error();
        fehler = 0;
      } catch(e) {
        if (++fehler >= 3) throw new Error(t('Keine Verbindung zum Assistenten – bitte die Seite neu laden (F5).'));
        info(uiText('Verbindung wird erneut geprüft …','Reconnecting …'));
        continue;
      }
      if (a.art !== art) throw new Error(uiText('Aufgabe gewechselt. Bitte Projekt prüfen.','Task changed. Please check the project.'));
      // Eine Warnung bleibt sichtbar, auch wenn danach andere Meldungen kommen
      const zeilen = (a.log || []).map(z => z.replace(/^\d\d:\d\d:\d\d /,'')), letzte = zeilen.slice(-1)[0] || '';
      const warnung = zeilen.filter(z => /^(Achtung|Warning|⚠)/.test(z)).slice(-1)[0] || '';
      info(letzte + (warnung && warnung !== letzte ? '\n\n' + warnung : ''));
      if (!a.laeuft) return a;
    }
  }
  function api(pfad,daten) {
    const key = pfad.slice(5);
    const art = jobs[key];
    let phase = art || key;
    if (key === 'ki_regie' && daten?.bildanalyse && daten.bilder?.length) phase = 'vision';
    if (['gegenstaende','ortsplan','nebenfiguren'].includes(key) && daten?.vorschlag) phase = 'vorschlag';
    if (daten === undefined || !phasen.has(phase)) return anfrage(pfad,daten);
    const token = globalThis.crypto?.randomUUID?.() || Date.now().toString(36)+Math.random().toString(36).slice(2);
    return mit(phase, async info => {
      if (key==='handlung' && daten.analyse) {
        let fertig=false;
        async function stand(){
          try {
            const s=await anfrage('/api/handlung_status',undefined,AbortSignal.timeout(3000));
            if(!fertig && s.token===token)info(uiText('Schritt '+s.i+' von '+s.n,'Step '+s.i+' of '+s.n));
          } catch {} // Der Hauptauftrag läuft auch bei fehlender Statusantwort weiter.
          if(!fertig)setTimeout(stand,850);
        }
        stand();
        try { return await anfrage(pfad,{...daten,fortschritt:token},undefined,token); }
        finally { fertig=true; }
      }
      const r = await anfrage(pfad,daten,undefined,token);
      return art ? warten(art,info) : r;
    },token);
  }
  // Nach Neuladen laufende Vorbereitungen beobachten, ohne sie neu zu starten.
  function beobachten(art) {
    if (!aktiv.size && Object.values(jobs).includes(art)) {
      mit(art, info => warten(art,info),'').catch(e => $('fehler').textContent = e.message);
    }
  }
  dialog.addEventListener('cancel',e => e.preventDefault());
  for (const typ of ['keydown','paste','drop','dragover']) {
    window.addEventListener(typ,e => {
      if (!dialog.open) return;
      e.stopImmediatePropagation();
      if (typ !== 'keydown' || e.key === 'Escape' || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's')) e.preventDefault();
    },true);
  }
  return {api, mit, beobachten, statistik:()=>laufzeitUI.initialisieren(phasen,jobs)};
})();
