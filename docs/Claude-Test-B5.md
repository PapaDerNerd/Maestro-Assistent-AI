# Übergabe für Claude · 2.3.0 Test B5

2.2.2 ist veröffentlicht und in ai-web-v1 enthalten. Beide B5-Fassungen sind Tests in PR #16. Die ZIP-Dateien getrennt entpacken und jeweils START.bat starten.

## B5a · Bernd/Dino mit bestätigter Handlungsliste

Der Vergleich verwendet ein zehn Sekunden langes Drehbuch und vorbereitete Handlungen. Die Ergebnisse beziehen sich auf den erzeugten Text. Ob die Theke beim Rendern stabil bleibt, ist offen.

| Prüfung | B4b | B5a |
|---|---|---|
| Vollständiger Final state | dreimal | einmal am Ende |
| „in front of the counter“ | viermal | am Anfang und Ende |
| Beginn der zweiten und dritten Rede im Test | 2,5 und 6,4 s | 3,3 und 6,3 s |
| Ausgangslage des Bechers | fehlt | auf der Theke |
| Wie Dino den Becher nimmt | ohne Angabe | „with both tiny arms“ |

Bei fester Kamera nennt der Assistent in Zwischentakten nur Änderungen. Die Zeiteinteilung berücksichtigt Aktionen vor der Rede. Die Liste bestimmt Geber und Empfänger. Das Gerüst ergänzt Details der Übergabe aus dem Drehbuch. Acht Prompts ohne Liste blieben beim Vergleich mit B3 bytegleich.

## B5b · Kopierauftrag und gelbe Rückfragen

1. In Schritt 2 unter „Handlung und Reihenfolge“ ist Ollama voreingestellt. Im Easy-Modus bei erreichbarem Ollama gegebenenfalls „Externe KI-Chats anbieten“ aktivieren.
2. Claude, Gemini oder ChatGPT auswählen. Der Auftrag enthält die Originalidee, das Drehbuch, Figurennamen, Requisiten, Sprache und Dauer. Der Assistent kopiert Text und öffnet den Chat. Erst selbst einfügen und absenden.
3. Die vollständige JSON-Antwort einfügen und prüfen. Bei einem Fehler bleibt die alte Liste erhalten. Szene 0 weist auf eine fehlende Zuordnung hin. Vor dem Import die Zuordnung in der Antwort korrigieren oder bei geändertem Drehbuch einen neuen Auftrag erstellen.
4. Den Entwurf prüfen und gesondert bestätigen. Beim Austausch, Auftritt oder Ortswechsel ohne klaren Folgezustand erscheint eine gelbe Frage. Beispiel für einen Austausch außerhalb der bisherigen Vorschläge ist eine Mütze. Die Rückfrage ändert den Zustand nicht selbst.

README und Hilfe verlinken auf Deutsch und Englisch Maestro, WanGP und die Lizenz im Maestro-Repository. LICENSE nennt beide Projekte. planer.py verweist auf die Anleitung, aus der die gekürzten H3-Regeln abgeleitet sind. Kein Maestro-Code wurde übernommen.

## Prüfumfang und offene Abnahme

354 lokale Tests in B5a und 356 in B5b. Tests mit vorbereiteten Daten und Browserprüfung in beiden Sprachen. Im Browser wurden Zwischenablage und Öffnen der drei Chats simuliert. Die lokale Importprüfung lief tatsächlich. Keine echte externe KI-Antwort, kein GPU-Lauf und kein Render für B5.

Als Nächstes auf der RTX 4060 mit qwen3:8b die ursprüngliche Idee ohne Render planen. Laufzeit, nötige Korrekturen und fertige Prompts festhalten. Versuch, Scheitern, eigener Handtausch, Pointe, Konfetti und Rettung einzeln kontrollieren. Danach zuerst Bernd/Dino mit Liste gegen Test I rendern. Den Handtausch erst nach Auswertung separat testen.
