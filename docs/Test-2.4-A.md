# Test 2.4.0-A · Startbild vor dem Rendern

- `startbild.py`: baut aus dem Prompt von Clip 1 den Auftrag für `image.edit` (Ortsbild zuerst, dann die Figuren, `image_prompt_type` „KI“, ohne Ortsbild „I“). Nur Zustände, keine Bewegungen. Figuren, die später auftreten, fehlen im Bild.
- Ablauf über `werkstatt._vorbereiten`, Freigabe und Start wie beim Bild bearbeiten. Der geprüfte Plan des Films bleibt unberührt.
- Offen: Erkennt man die Figuren im echten Bild? Erst danach entscheiden, ob Clip 1 damit rendern soll. Achtung: Mit einem Startbild gibt H3 keine Referenzbilder dazu. Figuren, die später auftreten, hätten dann nur ihre Beschreibung.
