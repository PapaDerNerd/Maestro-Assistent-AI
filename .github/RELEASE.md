# Stabile Releases

Neue Versionszweige von `ai-web-v1` abzweigen. Der Tag `vX.Y.Z` zeigt auf den getesteten Quellstand mit derselben VERSION in zustand.py. Auf `release/ai-X.Y.Z` dürfen zusätzlich nur der Upload-Workflow, RELEASE.md und das Update-ZIP liegen. Release-Anhänge auf GitHub veröffentlichen.

Nach Veröffentlichung übernimmt „Sync stable release“ den neuesten stabilen Release in `ai-web-v1`. Der Merge enthält die Historie des Release-Zweigs. Die temporären Verpackungsdateien bleiben außerhalb des Arbeitsbaums. Ohne Release-Zweig wird der Tag übernommen. Vorabversionen bleiben außen vor.

Bei Veröffentlichung über GITHUB_TOKEN kann das Ereignis ausbleiben. Die geplante Prüfung läuft alle sechs Stunden. Für die sofortige Prüfung unter Actions → Sync stable release → Run workflow auf `ai-web-v1` starten. Bei abweichendem Programmcode, Merge-Konflikten oder konkurrierenden Änderungen die Actions-Ausgabe prüfen. Der Workflow überschreibt keine Konflikte und löscht keine Zweige.
