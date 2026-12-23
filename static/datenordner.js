// Fester Datenordner: einmal einrichten, danach findet jede neue Version Projekte und Einstellungen selbst.
const datenordner = (() => {
  const T = (de,en) => uiText(de,en);
  async function zeigen() {
    let d; try { d = await api('/api/datenordner'); } catch { return; }
    $('datenTitel').textContent = T('Datenordner','Data folder');
    $('datenText').textContent = d.fest
      ? T('✅ Projekte und Einstellungen liegen fest in: ','✅ Projects and settings are stored in: ')+d.ordner+T('. Jede neue Version findet sie von selbst. Nichts mehr kopieren.','. Every new version finds them by itself. Nothing to copy any more.')
      : T('Lege einmal einen festen Ordner für Projekte und Einstellungen fest. Neue Versionen finden ihn dann von selbst, und du musst nichts mehr kopieren. Deine jetzigen Daten werden dorthin kopiert und bleiben hier als Sicherung liegen.',
          'Choose one fixed folder for projects and settings. New versions then find it by themselves and there is nothing to copy. Your current data is copied there and stays here as a backup.');
    $('datenWahl').hidden = d.fest;
    if (!d.fest && !$('datenPfad').value) $('datenPfad').value = d.vorschlag;
    $('datenPfad').setAttribute('aria-label',T('Pfad des Datenordners','Path of the data folder'));
    $('datenKnopf').textContent = T('📁 Einrichten und neu starten','📁 Set up and restart');
    const n = d.nur_im_programm.length;
    $('datenHolen').hidden = !n;
    $('datenHolen').textContent = T('📥 Übernehmen: '+n+' Projekt(e), die nur im Programmordner liegen','📥 Add '+n+' project(s) found only in the program folder');
    $('datenHolen').title = d.nur_im_programm.join(', ');
  }
  async function einrichten() {
    const ordner = $('datenPfad').value.trim();
    if (!confirm(T('Datenordner „'+ordner+'“ einrichten? Danach startet der Assistent neu.','Set up “'+ordner+'” as the data folder? The assistant restarts afterwards.'))) return;
    $('datenKnopf').disabled = true; $('datenInfo').textContent = T('Kopiere …','Copying …');
    try {
      const r = await api('/api/datenordner',{bestaetigt:true,ordner});
      $('datenInfo').textContent = (r.vorhanden ? T('✅ Dort lagen schon Daten des Assistenten. Sie werden ab jetzt benutzt.','✅ That folder already held assistant data. It is used from now on.')
        : T('✅ Alles kopiert.','✅ Everything copied.'))+' '+T('Starte neu …','Restarting …');
      const ende = Date.now()+60000;
      await new Promise(f => setTimeout(f,2500));
      while (Date.now() < ende) {
        try { if ((await api('/api/datenordner')).fest) { location.reload(); return; } } catch {}
        await new Promise(f => setTimeout(f,1500));
      }
      $('datenInfo').textContent = T('⚠️ Der Neustart dauert ungewöhnlich lange. Bitte START.bat ausführen.','⚠️ The restart is taking unusually long. Please run START.bat.');
    } catch(e) { $('datenInfo').textContent = '❌ '+e.message; $('datenKnopf').disabled = false; }
  }
  async function holen() {
    try { const r = await api('/api/datenordner',{bestaetigt:true,nachholen:true}); $('datenInfo').textContent = '✅ '+r.projekte.join(', '); await zeigen(); location.reload(); }
    catch(e) { $('datenInfo').textContent = '❌ '+e.message; }
  }
  return {zeigen,einrichten,holen};
})();
