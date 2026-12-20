/* 1.42.0 – Szenenbaukasten. Aus den Eingaben lesen, nie Dateien oder Bilder übertragen. */
function szenenBaukasten(root, kontext, aendern, t) {
  const tabs=[t('Licht & Wetter','Light & weather'),t('Kamera','Camera'),t('Spiel & Ton','Action & sound')];
  // Die englischen Werte bleiben beim Sprachwechsel stabil.
  const felder=[
    ['time',0,'◷',t('Tageszeit','Time of day'),[
      ['Morgen','morning',/morgens?|morgendämmerung|morning|sunrise|dawn/],
      ['Tag','daytime',/tag|tagsüber|daytime|daylight/],['Mittag','midday',/mittags?|noon|midday/],['Abend','evening',/abends?|abendlicht|evening|sunset|dusk/],
      ['Nacht','night',/nachts?|nächtlich\w*|night(?:time)?|midnight/]]],
    ['light',0,'☀',t('Licht','Lighting'),[
      ['Warm','warm light',/warm(?:es?|em|en)? (?:licht|beleuchtung|light(?:ing)?|glow)|kerzenlicht|candlelight/],
      ['Kalt','cool light',/(?:kalt\w*|kühl\w*|cold|cool) (?:licht|light(?:ing)?)/],
      ['Natürlich','natural light',/natürlich\w* licht|tageslicht|daylight|natural light/],
      ['Dramatisch','dramatic light',/dramati\w+ (?:licht|lighting)/],['Neon','neon light',/neon(?:licht|beleuchtung)?/]]],
    ['weather',0,'☁',t('Wetter','Weather'),[
      ['Sonnig','sunny',/sonnig\w*|sunny|sonnenschein/],['Regen','rain',/regen|regnet|rain(?:ing|y)?/],
      ['Schnee','snow',/schnee\w*|schneit|snow(?:ing|fall|y)?/],['Nebel','fog',/nebel\w*|neblig\w*|fog(?:gy)?|misty/],
      ['Trocken','dry weather',/trocken\w*|dry weather/]]],
    ['camera',1,'↔',t('Kamerabewegung','Camera movement'),[
      ['Statisch','static camera',/statisch\w* kamera|kamera (?:bleibt )?statisch|static camera|locked.off/],
      ['Schwenk','slow pan',/(?:kamera)?schwenk\w*|slow pan|camera pans/],
      ['Zoom','slow zoom',/zoom\w*/],['Kamerafahrt','tracking shot',/kamerafahrt|tracking shot|dolly shot/],
      ['Rückfahrt','slow pullback',/rückfahrt|pullback|pull back/]]],
    ['framing',1,'▣',t('Bildausschnitt','Framing'),[
      ['Totale','wide shot',/totale|wide shot/],['Halbnah','medium shot',/halbnah\w*|medium shot/],
      ['Nahaufnahme','close-up',/nahaufnahme|close.up/],['Detail','extreme close-up',/detailaufnahme|extreme close.up/]]],
    ['angle',1,'◩',t('Perspektive','Perspective'),[
      ['Augenhöhe','eye level',/augenhöhe|eye.level/],['Vogelperspektive','bird’s-eye view',/vogelperspektive|bird.s.eye|overhead shot/],
      ['Froschperspektive','low angle',/froschperspektive|untersicht|low.angle/]]],
    ['transition',1,'◨',t('Übergang','Transition'),[
      ['Harter Schnitt','hard cut',/hart\w* schnitt|hard cut/],['Weicher Übergang','soft transition',/weich\w* übergang|blende|soft transition|crossfade/],
      ['Durchgehend','continuous shot',/durchgehend\w* einstellung|continuous shot|one.take/]]],
    ['mood',2,'◡',t('Stimmung','Mood'),[
      ['Lustig','funny',/lustig\w*|komödie|komoedie|funny|comedy/],['Romantisch','romantic',/romantisch\w*|romantic/],
      ['Spannend','suspenseful',/spannend\w*|suspenseful|thriller/],['Traurig','sad',/traurig\w*|sad/]]],
    ['movement',2,'➜',t('Bewegung der Figuren','Character movement'),[
      ['Ruhig','calm movement',/ruhige bewegung\w*|calm movement/],['Natürlich','natural movement',/natürliche bewegung\w*|natural movement/],
      ['Dynamisch','dynamic movement',/dynamische bewegung\w*|dynamic movement/]]],
    ['sound',2,'♫',t('Geräusche','Sound'),[
      ['Umgebung','ambient sound',/umgebungsgeräusch\w*|ambient sound/],['Musik','background music',/musik|hintergrundmusik|music/],
      ['Stille','no background sound',/stille|silence|silent background/]]],
    ['positions',2,'⌖',t('Positionen','Positions'),[
      ['In der Tiefe','staggered in depth',/in der tiefe|staggered in depth/],
      ['Gegenüber','facing each other',/gegenüber|facing each other/],['Nebeneinander','side by side',/nebeneinander|side by side/]]]
  ];
  let tab=0, nr=0, basis={}, szenen=[], offen=false;
  const auto=t('KI entscheidet','AI decides'), eigen=t('Eigene Angabe','Custom');
  function el(parent,tag,text='',cls=''){
    const e=document.createElement(tag);e.className=cls;e.textContent=text;parent.append(e);return e;
  }
  function knopf(parent,text,aktiv,click){
    const b=el(parent,'button',text);b.type='button';
    if(aktiv!==null)b.setAttribute('aria-pressed',String(aktiv));
    b.onclick=click;return b;
  }
  function textwert(f,v){
    if(!v)return auto;
    const o=f[4].find(x=>x[1]===v);
    return o?t(o[0],o[1][0].toUpperCase()+o[1].slice(1)):v;
  }
  function vorschlag(f,k){
    const refs=k.refs, sz=nr?k.szenen[nr-1]:k.szenen.join(' ');
    const quellen=[[t('Drehbuch','Script'),sz],[t('Briefing','Brief'),k.brief],
      [t('Steckbrief','Profile'),refs],[t('Bildanalyse','Image analysis'),k.vision],
      [t('Stil','Style'),f[0]==='mood'?k.stil:'']];
    const hits=new Map();
    for(const [quelle,original] of quellen){
      let text=(original||'').toLowerCase().replace(/(?:^|\s)(?:kein\w*|ohne|nicht|no|not|without)\s+(?:eine?\s+)?[^,.;\n]{1,55}/gu,' ');
      if(f[0]==='positions'){
        for(const m of text.matchAll(/(?:^|[.!?\n]\s*)([\p{L}-]+) (steht|sitzt|liegt|stands|sits|lies) ((?:hinter|vor|auf|neben|behind|beside|on|in front of) [^.,;\n]{1,45})/gu)){
          const position=m[0].replace(/^[.!?\s]+/,'').split(/ und | and /)[0];
          const i=original.toLowerCase().indexOf(position);
          if(i>=0)hits.set(original.slice(i,i+position.length),quelle);
        }
      }
      if(f[0]==='framing')text=text.replace(/extreme close.up/g,'detailaufnahme');
      for(const [,v,re] of f[4]){
        if(new RegExp('(?:^|[^\\p{L}])(?:'+re.source+')(?!\\p{L})','u').test(text)&&!hits.has(v))hits.set(v,quelle);
      }
    }
    return [...hits];
  }
  function daten(){
    const k=kontext();
    const aktiv=szenen.filter(s=>k.szenen[s.nr-1]===s.text&&Object.keys(s.werte).length);
    if(!Object.keys(basis).length&&!aktiv.length)return {};
    return {baukasten:JSON.parse(JSON.stringify({basis,szenen:aktiv}))};
  }
  function werte(k,anlegen=false){
    if(!nr)return basis;
    let s=szenen.find(x=>x.nr===nr&&x.text===k.szenen[nr-1]);
    if(!s&&anlegen){
      szenen=szenen.filter(x=>x.nr!==nr);
      s={nr,text:k.szenen[nr-1],werte:{}};szenen.push(s);
    }
    return s?.werte||{};
  }
  function laden(d){
    basis={...(d?.basis||{})};
    szenen=Array.isArray(d?.szenen)?JSON.parse(JSON.stringify(d.szenen)):[];
    nr=0;tab=0;offen=!!d;zeigen();
  }
  function zeigen(){
    const k=kontext();
    if(nr>k.szenen.length)nr=0;
    const w=werte(k), merged={...basis,...w};
    root.replaceChildren();
    const kopf=el(root,'div','','bkKopf');
    const toggle=knopf(kopf,t('Szenenbaukasten','Scene builder')+(offen?'  ▴':'  ▾'),null,()=>{offen=!offen;zeigen();root.querySelector('button').focus()});
    toggle.setAttribute('aria-expanded',String(offen));
    el(kopf,'span',t('Optional','Optional')+' · '+Object.values(merged).filter(Boolean).length+'/11','hinweis');
    if(!offen){
      el(root,'p',t('Licht, Wetter, Kamera, Figuren und Ton auswählen oder der KI überlassen.','Choose lighting, weather, camera, action and sound or let the AI decide.'),'hinweis');
      return;
    }
    const bar=el(root,'div','','bkBar');
    const scope=el(bar,'select');scope.setAttribute('aria-label',t('Gültig für','Applies to'));
    [t('Gesamtes Video','Entire video'),...k.szenen.map((x,i)=>t('Szene ','Scene ')+(i+1)+' · '+x.slice(0,65))].forEach((label,i)=>{
      const o=el(scope,'option',label);o.value=i;o.selected=i===nr;
    });
    scope.onchange=()=>{nr=+scope.value;zeigen()};
    if(szenen.some(s=>s.text!==k.szenen[s.nr-1]&&Object.keys(s.werte).length))
      el(root,'p',t('Drehbuch geändert. Abweichende Szenen bitte neu auswählen. Alte Zuordnungen werden nicht angewandt.','Script changed. Review changed scenes. Old overrides are inactive.'),'w-gelb');
    const tipps=new Map(felder.map(f=>[f[0],vorschlag(f,k)]));
    const angebote=()=>felder.filter(([key])=>!(key in merged)&&tipps.get(key).length===1);
    function geaendert(){
      aendern();zeigen();
    }
    const uebernehmen=knopf(bar,'',null,()=>{
      const ziel=werte(k,true);
      for(const [key] of angebote())ziel[key]=tipps.get(key)[0][0];
      geaendert();
    });
    function zaehlen(){
      const n=angebote().length;
      uebernehmen.disabled=!n;
      uebernehmen.textContent=t('Vorschläge übernehmen','Use suggestions')+' ('+n+')';
      kopf.lastChild.textContent=t('Optional','Optional')+' · '+Object.values(merged).filter(Boolean).length+'/11';
    }
    zaehlen();
    knopf(bar,t('Zurücksetzen','Reset'),null,()=>{
      if(nr)szenen=szenen.filter(s=>s.nr!==nr);else basis={};
      geaendert();
    }).disabled=!Object.keys(w).length;
    el(root,'p',nr?t('Nur für diese Szene. „Wie Video“ übernimmt die allgemeine Vorgabe.','Only for this scene. “Inherit” uses the video default.'):
      t('Vorschläge sind mit ihrer Quelle markiert. Du kannst sie einzeln oder gemeinsam übernehmen.','Suggestions show their source. Accept them individually or together.'),'hinweis');
    const nav=el(root,'div','','bkTabs');
    tabs.forEach((v,i)=>knopf(nav,v,tab===i,()=>{tab=i;zeigen();root.querySelectorAll('.bkTabs button')[i].focus()}));
    const panel=el(root,'div','','bkPanel'), beschreibung=el(root,'div','','bkVorschau');
    function vorschau(){
      beschreibung.replaceChildren();
      el(beschreibung,'strong',t('Szenenvorschau','Scene preview')+' · '+(nr?t('Szene ','Scene ')+nr:t('Gesamtes Video','Entire video')));
      const liste=felder.filter(f=>merged[f[0]]).map(f=>textwert(f,merged[f[0]]));
      el(beschreibung,'div',liste.length?liste.join(' · '):auto);
      if(!nr){
        for(const s of daten().baukasten?.szenen||[]){
          el(beschreibung,'div',t('Szene ','Scene ')+s.nr+' — '+felder.filter(f=>f[0] in s.werte).map(f=>f[3]+' · '+textwert(f,s.werte[f[0]])).join(', '));
        }
      }
      if(merged.positions==='side by side'&&k.format==='9:16')el(beschreibung,'div',t('Bei 9:16 empfiehlt sich eine Staffelung in der Tiefe.','Staggering in depth is recommended for 9:16.'),'w-gelb');
      if(merged.sound==='no background sound'||k.musik)el(beschreibung,'div',t('Tonvorgaben betreffen Hintergrundgeräusche. Dialog und Song bleiben erhalten.','Audio settings concern ambience. Dialogue and the song stay intact.'),'hinweis');
      if(merged.transition)el(beschreibung,'div',t('Übergänge sind Regievorgaben. Den fertigen Schnitt legst du beim Export fest.','Transitions guide direction. Choose the actual edit at export.'),'hinweis');
    }
    for(const f of felder.filter(f=>f[1]===tab)){
      const [key,,symbol,label,opts]=f, v=merged[key], lokal=key in w;
      const feld=el(panel,'fieldset');feld.dataset.feld=key;
      el(feld,'legend',symbol+'  '+label);
      const optionen=el(feld,'div','','bkWahl');
      function setzen(wert){
        const ziel=werte(k,true);
        if(wert===null)delete ziel[key];else ziel[key]=wert;
        geaendert();
        root.querySelector('[data-feld="'+key+'"] [aria-pressed=true]')?.focus({preventScroll:true});
      }
      if(nr)knopf(optionen,t('Wie Video','Inherit'),!lokal,()=>setzen(null));
      knopf(optionen,auto,!v&&(!nr||lokal),()=>setzen(''));
      for(const [,wert] of opts)knopf(optionen,textwert(f,wert),v===wert&&(!nr||lokal),()=>setzen(wert));
      const frei=el(feld,'input');frei.type='text';frei.maxLength=220;
      frei.placeholder=key==='positions'?t('z. B. Bernd hinter der Theke, Dino davor','e.g. Bernd behind the counter, Dino in front'):eigen;
      frei.setAttribute('aria-label',label+' · '+eigen);
      if(lokal&&v&&!opts.some(x=>x[1]===v))frei.value=v;
      frei.oninput=()=>{
        werte(k,true)[key]=merged[key]=frei.value.trim();
        optionen.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed','false'));
        bar.lastChild.disabled=false;
        zaehlen();
        feld.querySelectorAll('.bkTipp').forEach((b,i)=>b.disabled=merged[key]===vorschlaege[i][0]);
        if(!merged[key])optionen.children[nr?1:0].setAttribute('aria-pressed','true');
        vorschau();aendern();
      };

      if(nr&&!lokal)el(feld,'small',t('Wie Video','Inherit')+' · '+textwert(f,v),'hinweis');
      const vorschlaege=tipps.get(key);
      if(vorschlaege.length>1||(v&&vorschlaege.length&&vorschlaege[0][0]!==v))
        el(feld,'div',t('Abweichende Angaben prüfen','Check differing details'),'w-gelb');
      for(const [wert,quelle] of vorschlaege){
        const b=knopf(feld,quelle+' → '+textwert(f,wert),null,()=>setzen(wert));b.className='bkTipp';b.disabled=v===wert;
      }
    }
    vorschau();
  }
  return {laden,daten,zeigen};
}
