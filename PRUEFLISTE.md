# Prüfliste für Maestro Assistent AI 1.37.0

| Prüfung | So testest du sie | Erwartetes Ergebnis |
|---|---|---|
| 1. Online-Update | Bei einem Verbindungsabbruch erneut prüfen. | Der Assistent versucht den Abruf bei vorübergehenden Fehlern bis zu dreimal. Bei falscher Prüfsumme wird nichts installiert. |
| 2. Sprecher ersetzen | Dino als Figur wählen. Unter eine nummerierte Szene „Dnio: Hallo!“ schreiben. In der Warnung Dino auswählen und „Sprecher ersetzen“ anklicken. | Nur die Sprecherangaben von Dnio ändern sich. Gesprochene Wörter und Szenenbeschreibungen bleiben gleich. |
| 3. Dialog im Prompt | Nach der Übernahme eine Dialogzeile aus dem englischen Prompt entfernen oder den Sprecher ändern. | Eine rote Meldung erscheint unter dem Prompt. Nach der Korrektur „Änderungen prüfen lassen“ wählen. Geprüft wird der Prompt vor dem Rendern. Die Tonspur muss separat angehört werden. |
| 4. Konzept | Konzept erstellen und vor Übernahme die Freigabe öffnen. | „Konzept noch nicht übernommen“ erscheint. Erst nach der Übernahme werden die Prompts erstellt. |
| 5. Referenzbild | Nur Dino als Bild wählen. „1. Bernd winkt Dino zu.“ eingeben und darunter „Bernd: Hallo!“ | Der Assistent meldet, dass Bernd spricht und kein Bild hat. Wenn Bernd eine eigene Figur ist, sein eigenes Bild hinzufügen. Bei einem Tippfehler stattdessen den Sprecher ersetzen. |
| 6. Werkstatt | Unter „Bild erzeugen“ Name und Beschreibung eingeben, prüfen lassen und den Text ändern. | Prompt und Übersetzung erscheinen vor der Freigabe. Nach Änderungen erneut prüfen. Erst „OK – erzeugen“ startet das Bild. Das Ergebnis wird unter Bilder im Medienordner gespeichert. |

Für unbekannte Namen ohne Bild die Zeile in der Form Name: „Gesprochener Text“ eingeben, falls der Name nicht in der Szene vorkommt. Nach Änderungen am Drehbuch das Konzept neu erstellen. Während eines Renders kein Update einspielen.

## 1.38.0 – Sprache

1. Im Kurzfilm unter „Dialogsprache“ Deutsch wählen und die Oberfläche auf Englisch stellen. „Hallo!“ bleibt im englischen Prompt mit der Marke [German] erhalten.
2. Unter „Automatisch je Dialogzeile“ einen deutschen und einen englischen Satz ausprobieren. Die Marken bei kurzen oder mehrdeutigen Zeilen kontrollieren.
3. In der Shotliste eine deutsche Regieanweisung ergänzen und erneut prüfen. Der englische Prompt behält Shot-Marken, Zeitangaben und die gesprochenen Sätze.
4. Eine falsche Dialogmarke eintragen und den Warnhinweis prüfen. Änderungen vor dem Rendern erneut freigeben.
5. Die deutsche Fassung mit allen Shots, dem Endzustand und der Geräuschkulisse vergleichen. Fehlt die Übersetzung, Ollama prüfen und „Änderungen prüfen lassen“ wählen.
