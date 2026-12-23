# 2.3.0 · Dynamische Regie · Testfassung

## Lokal ausprobieren

ZIP in einen eigenen Ordner entpacken und START.bat starten. Die produktive Installation kann unverändert bleiben. Die Testfassung trägt intern 2.3.0. Ein späteres stabiles Update mit derselben Versionsnummer wird daher in dieser Testkopie nicht automatisch als neuer erkannt.

1. In der Testkopie Maestro verbinden und das installierte Textmodell auswählen. Für die Referenzkonfiguration RTX 4060 mit 8 GB und qwen3:8b werden jeweils zwei Szenen gemeinsam verarbeitet.
2. Kurzfilm mit Dialog oder Übergabe neu planen. Im Konzept unter „Handlung und Kamera“ den Handlungsbogen und die Ergänzungen mit dem Drehbuch vergleichen. Bei alten Projekten für den Test eine Kopie neu planen. Bestehende Prompts werden beim Öffnen nicht umgeschrieben.
3. Pro Szene die Ergänzungen vor und nach der ersten Dialogzeile prüfen. Bei mehreren Sprechern in einer Szene für weitere Zwischenhandlungen eigene nummerierte Szenen verwenden. Die englischen Eingaben gehen in den Prompt ein. Die deutsche Anzeige folgt bei der Promptprüfung. Eine leere Ergänzung kann korrekt sein, wenn der Assistent die Aktion schon aus den festen Regeln ableitet.
4. Eine weitere Person im betreffenden Clip über das Kästchen zulassen und den Auftritt im Handlungstext beschreiben. Das Kästchen allein erzeugt keine Figur. Es entfernt das pauschale Personenverbot für diesen Clip.
5. Konzept übernehmen. In der Promptprüfung gelbe Hinweise zu fehlenden oder veränderten Handlungen und zum Zeitbedarf prüfen. Die Freigabe zum Rendern erfolgt separat.

## Abnahme vor der Veröffentlichung

| Fall | Worauf achten |
|---|---|
| Bernd und Dino | Positionen, Sprecher, genau eine Übergabe. Ohne neue Bewegungen bisheriges Timing vergleichen. |
| Tom und Mallemaus | Stummer Schluss nach der Rede, Zuckerstange und Besitzerwechsel bleiben erhalten. |
| Visuelle Komödie | Versuch scheitert, Reaktion, Lösung, erst dann Auftritt der weiteren Figur. Keine zusätzliche Übergabe. |
| Musikvideo | Bewegung und Kamera aus Text, Abschnitten und vorhandener Energie prüfen. Eine wiederkehrende Passage darf sich weiterentwickeln. |

## Prüfumfang und Grenzen

Die automatisierten Tests verwenden simulierte Antworten und die echte Promptmontage. Die lokale Oberfläche wurde mit Chromium auf Deutsch und Englisch geprüft. Das ist keine Abnahme auf der RTX 4060. Laufzeit, Speicherbedarf, Modellqualität und echte Maestro-Render bleiben zu testen.

Ollama erstellt den Handlungsbogen, ergänzt fehlende Bewegungen in Gruppen und prüft das Ergebnis je Clip. Die Gruppengröße ist eine Heuristik aus konfiguriertem VRAM und Modellname. Qwen3 erhält beim Handlungsbogen die Thinking-Option. Ein Modellfehler führt zur manuellen Kontrolle. Die vorhandene Modellauswahl bleibt bestehen.

Externe Chats erhalten einen gemeinsamen Kopierauftrag. Der lokale Textvergleich sucht die übernommenen Aktionen im richtigen Dialogtakt. Sinngleiche Umformulierungen können Hinweise auslösen. Der zusätzliche inhaltliche Vergleich durch Ollama läuft bei lokaler Planung. Hinweise ändern den Prompt nicht. Erfolg und Vollständigkeit sind bei generativen Modellen nicht garantiert.

Die Musikvideo-Erweiterung verwendet vorhandene Songdaten. Es gibt keine neue Beat-Erkennung. Eingaben für das Umschreiben sind weiterhin auf 6000 Zeichen begrenzt, mit Hinweis bei Überschreitung.
