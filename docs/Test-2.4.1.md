# Test 2.4.1-A

Anlass: Testbericht vom 28.12.2026 (Test Z11, Pika Flex, 720p, 9:16, 8 Clips zu 14,4 s).

- **Nahtlos ab 10,1 s:** `minimax_h3_fused_turbo` hat ein Fenster von 243 Bildern. Maestro teilt längere `video.frames`-Aufträge in zwei Fenster und verlangt dann `windows`. `nahtlos.vorbereiten` gibt jetzt `sliding_window_size` mit. Mit Maestros eigenem Code (4.6.1) nachgerechnet: 12 GB, 704x1280, 345 Bilder = ein Fenster. 8 GB: weiter zwei, deshalb fragt `nahtlos.laenge_pruefen` vor Clip 1 nach.
- **Namen mit Nummer:** Das Anklicken eines Bildes vergab „Figur 1“. `drehbuch.kurzname` lässt solche Namen ganz.
- **Zu lange Clips:** `handlung.leerlauf` warnt unter 50 % Rede und ab 4 s Rest. Grundlage: Ein Satz auf 14,4 s ergab Fantasiesprache, gleiche Sätze auf rund 5 s (Maestro Studio) nicht.
- Offen: Wirkung im Render ist nicht geprüft. Schiff im Hintergrund, doppelte Figur und Truhe voller Essen brauchen die projekt.json.
