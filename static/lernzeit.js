// Prognosen beziehen sich auf die komplette Aufgabe. Bildnummern kommen vom Server.
const laufzeitUI = (() => {
  function dauer(sek) {
    const n=Math.max(1,Math.round(sek)), h=Math.floor(n/3600), m=Math.floor(n/60)%60;
    return h ? h+' h '+m+' min' : m ? m+' min '+n%60+' s' : n+' s';
  }
  function basis(z) {
    if (!z?.n) return uiText('Lernphase · noch keine Vergleichszeit','Learning · no comparable run yet');
    const art = z.grob ? uiText("Grobe Schätzung aus ähnlichen Aufgaben","Rough estimate from similar tasks") : z.n<4 ? uiText('Erste Schätzung','Early estimate') : uiText('Erfahrungswert','Learned estimate');
    const spanne=z.n>=10 ? ' · '+dauer(z.von)+' – '+dauer(z.bis) : '';
    return art+' · '+z.n+' '+(z.n===1?uiText('Messung','run'):uiText('Messungen','runs'))+spanne;
  }
  function rest(z) {
    if (!z?.n) return '';
    const s=z.sek-(z.laufzeit||0);
    if (s<=0) return uiText('Dauert länger als geschätzt','Taking longer than estimated');
    return (z.laufzeit==null ? uiText('Dauer ca. ','Estimated duration ') : uiText('Noch ca. ','Estimated remaining '))+dauer(s);
  }
  function zeile(z) {
    return z && 'n' in z ? [rest(z),basis(z)].filter(Boolean).join(' · ') : '';
  }
  function render(p) {
    if (p.zeitprognose?.n) return zeile(p.zeitprognose);
    if (!p.zeitprognose) return p.renderzeit||'–';
    const alt=String(p.renderzeit||'');
    return basis(p.zeitprognose)+(alt && /(?:ca\.|about|approx)/i.test(alt)
      ? uiText(' · Grober Vergleich über alle Einstellungen · ',' · Rough comparison across settings · ')+alt.split(' (')[0] : '');
  }
  function anzeigen(z) {
    const balken=$('arbeitBalken');
    const bild=z?.bild?.[0] ? uiText('Bild ','Image ')+z.bild[0]+' / '+z.bild[1] : '';
    $('arbeitBasis').textContent=z?basis(z):'';
    $('arbeitPrognose').textContent=[bild,rest(z)].filter(Boolean).join(' · ');
    const aktiv=z?.n && z.laufzeit<z.sek;
    balken.hidden=!aktiv;
    if (aktiv) balken.value=Math.min(99,Math.floor(100*z.laufzeit/z.sek));
    $('arbeitProzent').textContent=aktiv ? uiText('Geschätzt ','Estimated ')+balken.value+' %':'';
  }
  function beobachten(token, sichtbar, fortsetzen) {
    let beendet=false, timer;
    async function holen() {
      if (beendet) return;
      if (sichtbar()) {
        try {
          const z=await anfrage('/api/lernzeit?id='+encodeURIComponent(token),undefined,AbortSignal.timeout(3500));
          if (!beendet && sichtbar()){
            if (!token && z.laufzeit) fortsetzen(z.laufzeit);
            anzeigen('n' in z?z:null);
          }
        } catch { if (!beendet && sichtbar()) anzeigen(null); }
      }
      if (!beendet) timer=setTimeout(holen,1000);
    }
    timer=setTimeout(holen,300);
    return ()=>{beendet=true;clearTimeout(timer);};
  }
  function initialisieren(phasen,jobs) {
    const titel = {
      video:['Video / Testclip','Video / test clip'], 'image.edit':['Bild bearbeiten','Image editing'],
      'audio.speech':['Stimme erzeugen','Voice generation'],
      'image.generate':['Bild erzeugen','Image generation']
    };
    $('zeitTitel').textContent=uiText('Gelernte Zeiten','Learned timings');
    $('zeitText').textContent=uiText('Bis zu 500 Messungen auf diesem PC. Je Konfiguration zählen die letzten 30 Zeiten ohne Ausreißer. Ab zehn Messungen siehst du die übliche Spanne der Gesamtdauer.',
      'Up to 500 runs on this computer. Estimates use the last 30 timings per configuration, filtering outliers. After ten runs the typical range of total times is shown.');
    $('zeitLaden').textContent=uiText('Statistik anzeigen','Show statistics');
    $('zeitReset').textContent=uiText('Lernwerte zurücksetzen','Reset learned timings');
    async function laden() {
      const liste=$('zeitListe');
      try {
        const werte=await api('/api/zeitstatistik');
        liste.replaceChildren();
        $('zeitReset').disabled=!werte.length;
        if(!werte.length) liste.textContent=uiText('Noch keine Messungen.','No timings recorded yet.');
        for(const z of werte) {
          const p=z.profil, block=document.createElement('details'), kopf=document.createElement('summary');
          const phase=titel[p.art]||phasen.get(jobs[p.art]||p.art);
          const art=phase?uiText(...phase):p.art;
          kopf.textContent=[art,p.bildmodell||p.modell,p.aufloesung,dauer(z.sek),basis(z)].filter(Boolean).join(' · ');
          const info=document.createElement('p');
          const details=[p.cpu,p.gpu,p.vram+' GB VRAM',p.ram+' GB RAM',p.geraet==='cold'?'':p.geraet,
            p.kurz?uiText('Kurztest','Short test'):'',p.start==='cold'?uiText('Kaltstart','Cold start'):p.start==='warm'?uiText('Modell geladen','Model loaded'):'',
            p.bildmodell?p.modell:'',p.pixel?.join(', '),p.video,p.planer,p.modus,
            p.refiner?'Self Refiner':'',p.dauer?p.dauer+' s':''];
          for(const [key,de,en] of [['clips','Clips','clips'],['refs','Referenzen','references'],['szenen','Szenen','scenes'],
            ['figuren','Figuren','characters'],['frames','Frames','frames'],['aenderungen','geänderte Clips','changed clips']]){
            if(p[key]!=null) details.push(p[key]+' '+uiText(de,en));
          }
          if(p.text) details.push(uiText('Text bis ','Text up to ')+500*p.text+uiText(' Zeichen',' characters'));
          info.textContent=details.filter(Boolean).join(' · ');
          block.append(kopf,info);liste.append(block);
        }
      } catch(e){liste.textContent=e.message;}
    }
    $('zeitLaden').onclick=laden;
    $('zeitReset').onclick=async()=>{
      if (!confirm(uiText('Alle neuen Laufzeitmessungen löschen? Projekte und ältere Renderstatistiken bleiben erhalten.',
                           'Delete all new timings? Projects and older render statistics are kept.'))) return;
      try { await api('/api/zeitstatistik/reset',{bestaetigt:true}); await laden(); }
      catch(e){$('zeitListe').textContent=e.message;}
    };
  }
  return {anzeigen,beobachten,initialisieren,rest,zeile,basis,dauer,render};
})();
