## Maestro Assistent AI 2.1.0

- In Easy kannst du in Schritt 2 die Emotion jeder Dialogzeile wählen. Im Drehbuch steht zum Beispiel „Dino (empört): Klein? Ich bin ein T-Rex!“. Neutral entfernt die Klammer. Wortlaut und Sprechzeit bleiben gleich.
- Bei ortsfesten Dialogen bleiben Kamera und Aufstellung im ersten Abschnitt festgelegt. Weitere Dialoge erhalten Zeitmarken ohne Schnittanweisung. Die Prüfung und der Nachdreh berücksichtigen diese Form. Dialog-Testclips behalten die volle Länge.
- Promptprüfung und Galerie zeigen geschätzte Tokenzahlen. Wenn die MP4 die Daten enthält, kannst du in Ergebnis und Galerie den Maestro-Prompt kopieren und die Sprecherzuordnung prüfen.
- Easy nutzt für Dialoge und Übergaben das erreichbare Ollama. Externe Chats lassen sich in den Einstellungen anbieten. Profi behält alle Anbieter. Der JSON-Import korrigiert typische Zeichenfehler und erkennt unvollständige Antworten.
- Die deutsche Oberfläche zeigt deutsche Pronomen. Die englischen Werte bleiben im Prompt erhalten. Easy zeigt fehlende Sprecherbilder ab der Besetzung an. Verneinte Aufstellungen, Mundbewegungen und geflüsterte Zeilen lösen weniger Fehlalarme aus.
- Nach dem Freigabehaken startet „Rendern starten“ direkt, ohne weitere Browserfrage.

## Prüfung und bekannte Grenzen

Die automatisierten Tests simulieren Maestro und Ollama. In zwei echten Bernd/Dino-Renders blieben die Figuren auf ihren Seiten der Theke und übergaben einen Becher. Einmal wiederholte sich ein Wort, einmal blieb die Bude seitlich offen. Flüstern klingt noch nicht zuverlässig geflüstert. Die Durchläufe hatten unterschiedliche Seeds und leicht unterschiedliche Beschreibungen.

## Installation

Alle Renderaufträge abschließen. Unter Einstellungen → Aktualisieren & Selbsttest → Auf Update prüfen das Update bestätigen. Alternativ update-2.1.0.zip über „Update einspielen“ auswählen. Für eine Neuinstallation das ZIP in einen eigenen Ordner entpacken und START.bat starten.

SHA-256

265bb9cb84572440dea2cf14a15cbf5b41d71e6325e3b610cf0e5f9faeff68e8
