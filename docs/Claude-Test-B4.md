# Test B4a und B4b · Maestro Assistent AI 2.3.0 · PR #16

Die ZIPs in der PR getrennt entpacken und START.bat starten. Als Erstes eine Projektkopie öffnen. Für den aktuellen Test B4b verwenden. B4a bleibt als Zwischenstand für den Vergleich verfügbar. Die stabile Sprachkorrektur aus PR #17 ist enthalten.

## B4a ohne Render prüfen

1. Originalidee ansehen. Beim Umschreiben und vor der Bestätigung prüfen, ob Versuch und Scheitern, das Betrachten der Hände, die Suche, der eigene Handtausch, die gelungene Geste, Konfetti und die Rettung getrennt vorkommen. Eine unvollständige Modellantwort vor der Bestätigung korrigieren.
2. Unter „Besitz und bleibender Zustand“ pro Handlung Requisit, Vorgang, Geber und Empfänger prüfen. Die Requisite wie in der Projektliste benennen. Der feste englische Name kommt aus dem Konzept. Bei unklarer Ablage einen sichtbaren Ort wie „on the floor“ angeben.
3. Für den Tausch Figur, Merkmal und einen kurzen positiven englischen Zustand bestätigen. Eintrag mit derselben Figur und demselben Merkmal ersetzt den Zustand. Ein leeres Zustandsfeld beendet ihn. „Figur verlässt das Bild“ entfernt die Figur aus der folgenden Aufstellung. Nur relevante, weiterhin sichtbare Zustände anlegen.
4. Über mehrere Clips planen und die Endzustände und Folgeanfänge lesen. Die freigegebene Liste bestimmt die Bewegung. Die bisherigen zusätzlichen Bewegungsfelder im Konzept bleiben bei aktiver Liste ausgeblendet. Der Assistent setzt Sprecher, Mundregeln, Besitz und Zeitmarken ein.
5. Die Zeitschätzung berücksichtigt die Rede, Sprecherwechsel und die Zeitreserve der Handlungen. Ab 100 % gibt es eine Warnung, ab 150 % eine rote Meldung. Die angezeigte Dauer lässt sich für eine Neuplanung übernehmen. „Bewusst trotzdem rendern“ gilt jeweils für den angezeigten Stand und den einzelnen Start. Wenn schon die Rede allein zu lang ist, hilft nur eine geänderte Aufteilung oder Dauer.
6. Bei Bernd und Dino auf genau ein Anheben und eine Übergabe achten. Einen widersprüchlichen Fallversuch ohne Ziel testweise einfügen. Die Prüfung muss den Widerspruch melden. Vor jedem Render den Gegenversuch wieder entfernen.

## B4b

- Auch stumme Szenen können zwischen bestätigten Einzelhandlungen auf mehrere Clips verteilt werden. Ein einzelner Bewegungsablauf bleibt zusammen.
- Der Blick auf die eigenen Hände betrifft den zugehörigen Takt. In den folgenden Gesprächstakten wenden sich die Figuren wieder einander zu.
- Physische Kameras und stumme Gesten können die Wortprüfung passieren. Bei einem Gast schlägt die Übersicht vor, den Bildausschnitt zu überprüfen. Die bestätigte Kamerawahl bleibt erhalten.
- Während der Übersetzung zeigt die Arbeitsanzeige die aktuelle Handlung und die Gesamtzahl. Entwurf und Zuordnung laufen davor.

## Prüfumfang

Die automatisierten Beispiele verwenden vorbereitete Handlungen oder simulierte Modellantworten. Beim Fünf-Clip-Test steht der Handtausch in Clip 3 im Endzustand und in Clip 4 und 5 am Anfang. Entfernen des Zustands verhindert die Freigabe. Acht Prompts ohne Liste wurden für vier Drehbücher in 9:16 und 16:9 mit B3 verglichen. Alle acht waren bytegleich.

Eine bestandene Strukturprüfung zeigt, dass die bestätigten Bewegungen an den vorgesehenen Stellen stehen. Sie kann weder eine in der Vorschlagsliste fehlende Pointe erkennen noch die visuelle Umsetzung in Maestro garantieren. Die praktische Abnahme ist in der PR separat ausgewiesen.

## Echter Modelllauf am 22.12.2026

Ollama 0.11.10, qwen3:8b Q4_K_M, 8.192 Kontexttokens, Cloud-CPU mit zwei verfügbaren Kernen. Der erste vollständige Modelllauf vom freien Originaltext bis zum Listenvorschlag brauchte 36 min 23 s für 33 Aufrufe. Davon entfielen 6 min 48 s auf das Umschreiben einschließlich Modellstart und rund 29 min 35 s auf die Liste. Die Zeiten sind kein Richtwert für die RTX 4060.

Die vier Dialogzeilen waren vorhanden. Die Umschreibung enthielt eine Regieeinleitung in der Rede und wiederholte die letzte Replik in der Handlung. Von 19 Listeneinträgen fehlte bei drei die englische Bewegung, sechs hatten Szene 0. Die erste Sperre griff bei B3. Der Tausch der eigenen Hand wurde zum Tausch mit der anderen Figur. Das Scheitern der Geste war nicht als eigener Schritt abgesichert.

Der aktuelle Stand warnt bei verdächtigen Dialogzeilen, filtert reine Dialogwiederholungen vor der Zuordnung, überspringt wortgleiche Zusätze des Ergänzungslaufs und fragt bei einer fehlenden oder widersprüchlichen Bewegung gezielt nach. Drei betroffene Handlungen wurden separat mit Qwen nachgefragt. Mit der kurzen Übersetzungsfrage blieben Versuch, Herausholen und Tausch unterscheidbar. Ein Vorschlag muss vor der Übernahme immer noch auf seine Bedeutung und Zuordnung geprüft werden.

Der gesamte Lauf wurde nach den Korrekturen nicht wiederholt. Die strukturelle Abnahme mit bestätigter Liste und die isolierten Modellantworten ersetzen keine vollständige praktische Abnahme. Keine Renderfreigabe. Kein Video wurde erzeugt.

Der anschließende gezielte Durchlauf über die geänderte Übersetzungsfunktion mit echtem Qwen ergab für B3 „Harley Quinn grins and tries to show him the middle finger“, für B14 „Harley pulls out a suitable replacement hand“ und für B15 „Harley exchanges her hand“. Zu B15 schlägt der Assistent „Harley wears the replacement hand“ als editierbaren Zustand vor. Diese drei Nachprüfungen liefen ohne manuelle Änderung der englischen Felder.
