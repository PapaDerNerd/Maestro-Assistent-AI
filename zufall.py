"""Zufalls-Drehbücher für kurze Tests: irgendeine Figur, irgendein Ort, irgendetwas passiert. Rund 10 Sekunden, ohne KI."""
from __future__ import annotations

import random

DAUER = 10
# (Deutsch, Englisch, drinnen?)
ORTE = [
    ("Gemütliche Küche am Morgen", "Cozy kitchen in the morning", True), ("Alte Bibliothek", "Old library", True),
    ("Leerer Kinosaal", "Empty movie theater", True), ("Kleine Werkstatt", "Small workshop", True),
    ("Wohnzimmer am Abend", "Living room in the evening", True), ("Bunter Blumenladen", "Colorful flower shop", True),
    ("Elegante Hotellobby", "Elegant hotel lobby", True), ("Leere Bowlingbahn", "Empty bowling alley", True),
    ("Marktplatz am Vormittag", "Market square in the late morning", False), ("Stadtpark im Herbst", "City park in autumn", False),
    ("Strand bei Sonnenuntergang", "Beach at sunset", False), ("Verschneiter Waldweg", "Snowy forest path", False),
    ("Bahnsteig am Morgen", "Train platform in the morning", False), ("Dachterrasse bei Nacht", "Rooftop terrace at night", False),
    ("Hafen im Nebel", "Harbor in the fog", False), ("Spielplatz am Nachmittag", "Playground in the afternoon", False),
]
# (Titel de/en, Stimmung de/en, Ort: None = überall, True = drinnen, False = draußen, Drehbuch de, Drehbuch en)
# {o} = Ort, {a} und {b} = Figuren. Höchstens zwei kurze Sätze Dialog, damit alles in 10 Sekunden passt.
ALLEIN = [
    ("Zu spät", "Too late", "lustig", "funny", None,
     "1. {o}, {a} steht da und schaut auf eine Armbanduhr\n2. {a} erschrickt\n{a}: Oh nein, schon so spät!",
     "1. {o}, {a} stands there and looks at a wristwatch\n2. {a} flinches\n{a}: Oh no, it's so late!"),
    ("Erwischt", "Caught", "lustig", "funny", None,
     "1. {o}, {a} tanzt allein\n2. {a} bleibt plötzlich stehen\n{a}: Ups. Habt ihr das gesehen?",
     "1. {o}, {a} dances alone\n2. {a} suddenly stops\n{a}: Oops. Did you see that?"),
    ("Hatschi", "Achoo", "lustig", "funny", None,
     "1. {o}, {a} steht da\n2. {a} niest laut\n{a}: Gesundheit, sage ich mir.\n3. {a} lächelt zufrieden",
     "1. {o}, {a} stands there\n2. {a} sneezes loudly\n{a}: Bless me, I guess.\n3. {a} smiles happily"),
    ("Luftballon", "Balloon", "fröhlich", "cheerful", None,
     "1. {o}, {a} steht da\n2. Ein roter Luftballon schwebt von links ins Bild\n3. {a} schaut auf den Luftballon und lacht",
     "1. {o}, {a} stands there\n2. A red balloon floats into the picture from the left\n3. {a} looks at the balloon and laughs"),
    ("Regen", "Rain", "fröhlich", "cheerful", False,
     "1. {o}, {a} steht da\n2. Es beginnt plötzlich zu regnen\n3. {a} schaut nach oben und lacht\n{a}: Herrlich!",
     "1. {o}, {a} stands there\n2. It suddenly starts to rain\n3. {a} looks up and laughs\n{a}: Wonderful!"),
    ("Taube", "Pigeon", "lustig", "funny", False,
     "1. {o}, {a} steht da\n2. Eine Taube landet auf dem Kopf von {a}\n{a}: Bitte sag, dass das ein Hut ist.",
     "1. {o}, {a} stands there\n2. A pigeon lands on the head of {a}\n{a}: Please tell me that is a hat."),
    ("Schlüssel", "Key", "geheimnisvoll", "mysterious", None,
     "1. {o}, {a} hebt einen goldenen Schlüssel vom Boden auf\n2. {a} schaut auf den goldenen Schlüssel\n{a}: Wozu der wohl passt?",
     "1. {o}, {a} picks up a golden key from the floor\n2. {a} looks at the golden key\n{a}: What might it open?"),
    ("Großer Auftritt", "Big moment", "lustig", "funny", None,
     "1. {o}, {a} steht da\n{a}: Das ist mein großer Moment.\n2. {a} verbeugt sich tief",
     "1. {o}, {a} stands there\n{a}: This is my big moment.\n2. {a} takes a deep bow"),
    ("Flackerlicht", "Flickering light", "gruselig", "spooky", True,
     "1. {o}, {a} steht da\n2. Das Licht flackert\n3. {a} dreht sich langsam um\n{a}: Ist da jemand?",
     "1. {o}, {a} stands there\n2. The light flickers\n3. {a} slowly turns around\n{a}: Is anybody there?"),
    ("Saurer Apfel", "Sour apple", "lustig", "funny", None,
     "1. {o}, {a} hält einen grünen Apfel in der Hand\n2. {a} beißt in den grünen Apfel und verzieht das Gesicht\n{a}: Ist der sauer!",
     "1. {o}, {a} holds a green apple\n2. {a} bites into the green apple and grimaces\n{a}: That is so sour!"),
    ("Konfetti", "Confetti", "fröhlich", "cheerful", None,
     "1. {o}, {a} steht da\n2. Buntes Konfetti fällt von oben herab\n3. {a} jubelt\n{a}: Ich habe gewonnen!",
     "1. {o}, {a} stands there\n2. Colorful confetti falls from above\n3. {a} cheers\n{a}: I won!"),
    ("Gute Nachricht", "Good news", "fröhlich", "cheerful", None,
     "1. {o}, {a} liest einen Brief\n2. {a} springt vor Freude in die Luft\n{a}: Es hat geklappt!",
     "1. {o}, {a} reads a letter\n2. {a} jumps for joy\n{a}: It worked!"),
]
ZU_ZWEIT = [
    ("Begegnung", "Encounter", "romantisch", "romantic", None,
     "1. {o}, {a} steht da\n2. {b} kommt von rechts ins Bild\n{b}: Kennen wir uns?\n{a}: Noch nicht.",
     "1. {o}, {a} stands there\n2. {b} steps into the picture from the right\n{b}: Do we know each other?\n{a}: Not yet."),
    ("Blume", "Flower", "romantisch", "romantic", None,
     "1. {o}, {a} und {b} stehen da\n2. {a} reicht {b} eine rote Rose\n{b}: Für mich?\n3. {b} lächelt",
     "1. {o}, {a} and {b} stand there\n2. {a} hands {b} a red rose\n{b}: For me?\n3. {b} smiles"),
    ("Nicht lachen", "Don't laugh", "lustig", "funny", None,
     "1. {o}, {a} und {b} sehen sich ernst an\n{a}: Wer zuerst lacht, verliert.\n2. {b} lacht laut los",
     "1. {o}, {a} stares at {b}\n{a}: Whoever laughs first loses.\n2. {b} bursts out laughing"),
    ("Schreck", "Fright", "lustig", "funny", None,
     "1. {o}, {a} und {b} stehen da\n2. {b} tippt {a} auf die Schulter\n3. {a} erschrickt\n{a}: Musst du mich so erschrecken?",
     "1. {o}, {a} and {b} stand there\n2. {b} taps {a} on the shoulder\n3. {a} flinches\n{a}: Do you have to scare me like that?"),
    ("Da oben", "Up there", "geheimnisvoll", "mysterious", None,
     "1. {o}, {a} und {b} stehen da\n2. {a} zeigt nach oben\n{a}: Schau mal, da oben!\n3. {b} schaut nach oben\n{b}: Ich sehe nichts.",
     "1. {o}, {a} and {b} stand there\n2. {a} points up\n{a}: Look, up there!\n3. {b} looks up\n{b}: I see nothing."),
    ("Geheimnis", "Secret", "geheimnisvoll", "mysterious", None,
     "1. {o}, {a} und {b} stehen da\n{a}: Ich habe ein Geheimnis.\n2. {b} beugt sich vor\n{b}: Erzähl schon!",
     "1. {o}, {a} and {b} stand there\n{a}: I have a secret.\n2. {b} leans forward\n{b}: Tell me!"),
    ("Tanz", "Dance", "lustig", "funny", None,
     "1. {o}, {a} und {b} tanzen zusammen\n2. {b} tritt {a} auf den Fuß\n{a}: Aua!\n{b}: Entschuldigung.",
     "1. {o}, {a} dances with {b}\n2. {b} steps on the foot of {a}\n{a}: Ouch!\n{b}: Sorry."),
    ("Verlaufen", "Lost", "lustig", "funny", False,
     "1. {o}, {a} hält eine Landkarte in der Hand, {b} steht daneben\n{a}: Wir haben uns verlaufen.\n2. {b} zeigt nach links\n{b}: Da lang.",
     "1. {o}, {a} holds a map, {b} stands next to {a}\n{a}: We are lost.\n2. {b} points to the left\n{b}: That way."),
    ("Wiedersehen", "Reunion", "herzlich", "warm", None,
     "1. {o}, {a} steht da\n2. {b} kommt von links ins Bild\n{b}: Lange nicht gesehen!\n3. {a} und {b} umarmen sich",
     "1. {o}, {a} stands there\n2. {b} steps into the picture from the left\n{b}: Long time no see!\n3. {a} hugs {b}"),
    ("Geschenk", "Gift", "lustig", "funny", None,
     "1. {o}, {a} und {b} stehen da\n2. {a} reicht {b} ein kleines Paket\n{a}: Für dich.\n{b}: Bestimmt wieder Socken.",
     "1. {o}, {a} and {b} stand there\n2. {a} hands {b} a small parcel\n{a}: For you.\n{b}: Socks again, I bet."),
    ("Gähnen", "Yawning", "lustig", "funny", None,
     "1. {o}, {a} und {b} stehen da\n2. {a} gähnt\n3. {b} gähnt auch\n{b}: Das ist ansteckend.",
     "1. {o}, {a} and {b} stand there\n2. {a} yawns\n3. {b} yawns too\n{b}: That is contagious."),
    ("Regenschirm", "Umbrella", "romantisch", "romantic", False,
     "1. {o}, {a} und {b} stehen da\n2. Es beginnt plötzlich zu regnen\n3. {a} öffnet einen blauen Regenschirm\n{b}: Darf ich mit drunter?",
     "1. {o}, {a} and {b} stand there\n2. It suddenly starts to rain\n3. {a} opens a blue umbrella\n{b}: May I join you?"),
]


def wuerfeln(figuren: list[str], ort: str = "", englisch: bool = False, zuletzt: str = "", rng=random) -> dict:
    """{titel, szenen, briefing, dauer}. ort: Name eines gewählten Ortsbilds, sonst wird auch der Ort gewürfelt."""
    namen = [str(n).strip() for n in figuren if str(n).strip()][:2] or [rng.choice(["Anna", "Tom"])]
    liste = ZU_ZWEIT if len(namen) == 2 else ALLEIN
    if ort:   # Ob das Bild drinnen oder draußen zeigt, ist nicht bekannt
        auswahl, platz = [e for e in liste if e[4] is None], ort
    else:
        auswahl, platz = liste, ""
    e = rng.choice([x for x in auswahl if x[int(englisch)] != zuletzt] or auswahl)
    if not platz:
        o = rng.choice([o for o in ORTE if e[4] is None or o[2] == e[4]])
        platz = o[int(englisch)]
    if len(namen) == 2:
        namen = rng.sample(namen, 2)
    werte = dict(o=platz, a=namen[0], b=namen[-1])
    return dict(titel=e[int(englisch)], szenen=e[5 + int(englisch)].format(**werte), dauer=DAUER, namen=sorted(namen),
                briefing=(f"Short test clip. Place: {platz}. Mood: {e[3]}." if englisch else f"Kurzer Testclip. Ort: {platz}. Stimmung: {e[2]}."))
