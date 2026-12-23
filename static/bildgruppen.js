// Gemeinsame Bildgruppen für Galerie und Bildauswahl: Reiter mit Anzahl, Zuordnung einzeln oder für mehrere Bilder.
const bildGruppen = (() => {
  const NAMEN = {person:['🧑','Personen','People'], ort:['📍','Orte','Places'], ding:['📦','Gegenstände','Objects'], offen:['✨','Sonstiges','Other']};
  const titel = id => uiText(NAMEN[id][1], NAMEN[id][2]);
  function reiter(el, liste, aktiv, wechseln) {
    el.innerHTML = liste.map(([id, text, zahl]) => `<button type="button" data-gruppe="${id}" aria-pressed="${id===aktiv}">${text} <span>${zahl}</span></button>`).join('');
    el.querySelectorAll('button').forEach(b => {
      b.onclick = () => wechseln(b.dataset.gruppe);
    });
  }
  // Bild auf einen Reiter ziehen ordnet es zu. Gezogen werden alle markierten Bilder, sonst das eine.
  function ziehbar(el, zuordnen) {
    el.addEventListener('dragover', e => { const b = e.target.closest('[data-gruppe]');
      if (b && NAMEN[b.dataset.gruppe] && [...e.dataTransfer.types].includes('text/bildgruppe')) { e.preventDefault(); b.classList.add('ziel'); } });
    el.addEventListener('dragleave', e => e.target.closest('[data-gruppe]')?.classList.remove('ziel'));
    el.addEventListener('drop', e => { const b = e.target.closest('[data-gruppe]'), wert = e.dataTransfer.getData('text/bildgruppe');
      if (!b || !NAMEN[b.dataset.gruppe] || !wert) return;
      e.preventDefault(); b.classList.remove('ziel'); zuordnen([wert], b.dataset.gruppe); });
  }
  function auswahl(wert, attribut) {
    return `<select ${attribut} aria-label="${uiText('Bildgruppe','Image category')}">${Object.keys(NAMEN).map(id =>
      `<option value="${id}" ${id===wert?'selected':''}>${NAMEN[id][0]} ${titel(id)}</option>`).join('')}</select>`;
  }
  function leiste(el, anzahl, zuordnen, aufheben) {
    el.hidden = !anzahl;
    if (!anzahl) return;
    el.innerHTML = `<b>${anzahl} ${uiText('markiert','selected')}</b> ${uiText('verschieben nach','move to')} ` + Object.keys(NAMEN).map(id =>
      `<button type="button" class="knopf zweit klein" data-nach="${id}">${NAMEN[id][0]} ${titel(id)}</button>`).join(' ')
      + ` <button type="button" class="knopf zweit klein" data-auf>${uiText('Markierung aufheben','Clear selection')}</button>`;
    el.querySelectorAll('[data-nach]').forEach(b => b.onclick = () => zuordnen(null, b.dataset.nach));
    el.querySelector('[data-auf]').onclick = aufheben;
  }
  const speichern = (bereich, namen, gruppe) => api('/api/bildgruppe', {bereich, namen, gruppe});
  return {NAMEN, titel, reiter, ziehbar, auswahl, leiste, speichern};
})();
