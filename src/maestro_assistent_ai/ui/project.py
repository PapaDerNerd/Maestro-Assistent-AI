"""Project editor. No network or Maestro dependencies."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from maestro_assistent_ai import __version__
from maestro_assistent_ai.domain import project

STYLES = (
    "Pop",
    "Rock",
    "Hip-Hop",
    "Elektro",
    "Klassik",
    "Jazz",
    "Euphorisch",
    "Melancholisch",
    "Verträumt",
    "Düster",
    "Romantisch",
    "Spannend",
)
LOOKS = (
    "Filmisch",
    "Fotorealistisch",
    "Dokumentarisch",
    "Analogfilm",
    "Aquarell",
    "Anime",
    "3D-Animation",
)
HOME = Path("data/projekte")


BG = "#0a0f16"
PANEL = "#111a25"
LINE = "#2a4157"
TEXT = "#d8e6f2"
MUTED = "#9db3c7"
ACCENT = "#2fd6ff"
STEPS = ("Projekt", "Song & Dauer", "Idee & Stil", "Figuren & Bilder", "Prüfen")


def label(frame, text, large=False):
    return tk.Label(
        frame,
        text=text,
        anchor="w",
        justify="left",
        bg=frame["bg"],
        fg=TEXT if large else MUTED,
        font=("Segoe UI", 15, "bold") if large else ("Segoe UI", 10),
    )


def action(frame, text, command, primary=False):
    return tk.Button(
        frame,
        text=text,
        command=command,
        bg=ACCENT if primary else "#1b2a39",
        fg=BG if primary else TEXT,
        activebackground="#8fd8ff" if primary else "#23465b",
        activeforeground=BG if primary else TEXT,
        font=("Segoe UI", 10, "bold"),
        padx=13,
        pady=7,
        borderwidth=0,
        highlightthickness=1,
        highlightbackground=LINE,
        highlightcolor=ACCENT,
        cursor="hand2",
    )


class Editor:
    def __init__(self, root, tabs):
        self.root = root
        self.tabs = tabs
        self.vars = {key: tk.StringVar() for key in project.FIELDS}
        self.page = tk.Frame(tabs, bg=BG, padx=16, pady=10)
        tabs.add(self.page, text="Projekt")
        top = tk.Frame(self.page, bg=BG)
        top.pack(fill="x")
        for text, cmd in (
            ("+ Neu", self.new),
            ("Öffnen", self.open),
            ("Speichern unter...", lambda: self.save(True)),
        ):
            action(top, text, cmd).pack(side="left", padx=(0, 6))
        self.mode = action(top, "Profi-Ansicht", self.toggle)
        self.mode.pack(side="right")
        self.info = label(top, "")
        self.info.configure(width=12)
        self.info.pack(side="left", padx=10, fill="x", expand=True)
        self.nav = tk.Frame(self.page, bg=BG)
        self.nav.pack(fill="x", pady=12)
        self.buttons = []
        for i, name in enumerate(STEPS):
            self.nav.columnconfigure(i, weight=1, uniform="step")
            b = action(self.nav, f"{i + 1}   {name}", lambda i=i: self.show(i))
            b.grid(row=0, column=i, sticky="ew", padx=2)
            self.buttons.append(b)
        bottom = tk.Frame(self.page, bg=BG)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        self.back = action(bottom, "Zurück", lambda: self.show(self.step - 1))
        self.back.pack(side="left", padx=(0, 8))
        action(bottom, "Speichern", self.save).pack(side="left")
        self.next = action(bottom, "Weiter", self.advance, True)
        self.next.pack(side="right")
        self.hint = label(bottom, "")
        self.hint.pack(side="right", padx=14)
        self.canvas = tk.Canvas(self.page, bg=BG, highlightthickness=0, height=100, width=100)
        scroll = ttk.Scrollbar(self.page, command=self.canvas.yview)
        scroll.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.pack(fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=BG)
        win = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(win, width=e.width))
        self.body.bind(
            "<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            root.bind(event, self.wheel, add="+")
        self.cards = []
        self.texts = {}
        self.chips = []
        self.pro = False
        self.step = 0
        start = self.card(
            "Was möchtest du machen?", "Wähle die Projektart und gib deinem Video einen Namen."
        )
        self.choices(
            start,
            "Projektart",
            project.KINDS,
            ("Bilder zum Song", "Eine eigene Geschichte", "Kurzer Werbeclip"),
        )
        self.field(start, "Titel", "Projektname")
        label(start, "Wo soll dein Video laufen?").pack(anchor="w", pady=(14, 4))
        self.choices(
            start,
            "Format",
            project.FORMATS,
            ("Querformat   ·   YouTube", "Hochformat   ·   Reels und Shorts"),
        )
        music = self.card(
            "Wie lang wird dein Video?", "Für Kurzfilme und Promos ist der Song optional."
        )
        self.field(music, "Dauer", "Dauer, z. B. 03:20")
        self.field(music, "Song", "Song", True)
        self.field(music, "Tempo", "Tempo oder BPM")
        self.area(music, "Songtext", "Liedtext mit [Verse] und [Chorus] oder „instrumental“")
        idea = self.card(
            "Worum geht es im Video?",
            "Beschreibe auf Deutsch, was passiert und wo die Geschichte spielt.",
        )
        self.area(idea, "Handlung", "Deine Idee")
        label(idea, "Genre und Stimmung   ·   bis zu drei auswählen oder selbst eintragen").pack(
            anchor="w", pady=(12, 4)
        )
        self.choices(idea, "styles", STYLES, columns=6)
        slots = tk.Frame(idea, bg=PANEL)
        slots.pack(fill="x", pady=5)
        for i in range(1, 4):
            self.entry(slots, f"Stil {i}").pack(side="left", expand=True, fill="x", padx=2, ipady=5)
        label(idea, "Bildlook   ·   einen auswählen oder selbst eintragen").pack(
            anchor="w", pady=(10, 4)
        )
        self.choices(idea, "Bildlook", LOOKS, columns=4)
        self.field(idea, "Bildlook", "Dein Bildlook")
        cast = self.card(
            "Wer spielt mit?",
            "Gib jeder Figur einen eindeutigen Namen. Verwende pro Figur ein Referenzbild.",
        )
        self.field(cast, "Figuren", "Namen der Figuren")
        self.field(cast, "Referenzbilder", "Referenzbilder", True)
        action(cast, "Ohne Figuren", lambda: self.vars["Figuren"].set("keine")).pack(
            anchor="w", pady=8
        )
        action(cast, "Ohne Bilder", lambda: self.vars["Referenzbilder"].set("keine")).pack(
            anchor="w"
        )
        self.summary = self.card(
            "Dein Briefing",
            "Prüfe deine Angaben. Du kannst jederzeit zurückgehen oder einen Entwurf speichern.",
        )
        self.review = tk.Frame(self.summary, bg=PANEL)
        self.review.pack(fill="x")
        self.reset(project.empty())
        for var in self.vars.values():
            var.trace_add("write", self.status)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-s>", lambda e: self.save() if tabs.select() == str(self.page) else None)

    def card(self, title, tip):
        card = tk.Frame(
            self.body, bg=PANEL, padx=22, pady=16, highlightthickness=1, highlightbackground=LINE
        )
        self.cards.append(card)
        label(card, title, True).pack(anchor="w")
        label(card, tip).pack(anchor="w", pady=(3, 14))
        return card

    def wheel(self, event):
        if str(event.widget).startswith(str(self.page)) and not isinstance(event.widget, tk.Text):
            if self.body.winfo_height() > self.canvas.winfo_height():
                self.canvas.yview_scroll(-2 if event.num == 4 or event.delta > 0 else 2, "units")

    def choices(self, frame, key, items, descriptions=(), columns=None):
        row = tk.Frame(frame, bg=PANEL)
        row.pack(fill="x")
        n = columns or len(items)
        for i, item in enumerate(items):
            row.columnconfigure(i % n, weight=1, uniform="opt")
            caption = item + ("\n" + descriptions[i] if descriptions else "")
            b = action(row, caption, lambda value=item: self.pick(key, value))
            b.configure(padx=3, pady=10 if descriptions else 5)
            b.grid(row=i // n, column=i % n, sticky="ew", padx=2, pady=2)
            self.chips.append((key, item, b))

    def pick(self, key, item):
        if key == "styles":
            slots = [self.vars[f"Stil {i}"] for i in range(1, 4)]
            for slot in slots:
                if slot.get() == item:
                    slot.set("")
                    return
            for slot in slots:
                if not slot.get().strip():
                    slot.set(item)
                    return
            messagebox.showinfo(
                "Drei Stile gewählt", "Klicke zuerst einen gewählten Stil an, um ihn zu entfernen."
            )
        else:
            self.vars[key].set(item)

    def entry(self, row, key):
        return tk.Entry(
            row,
            textvariable=self.vars[key],
            bg="#0b1520",
            fg=TEXT,
            insertbackground=TEXT,
            font=("Segoe UI", 11),
            width=10,
            relief="flat",
            highlightthickness=1,
            highlightbackground=LINE,
            highlightcolor=ACCENT,
        )

    def field(self, frame, key, title, picker=False):
        row = tk.Frame(frame, bg=PANEL)
        row.pack(fill="x", pady=(10, 0))
        lbl = label(row, title)
        lbl.configure(width=21)
        lbl.pack(side="left")
        self.entry(row, key).pack(side="left", fill="x", expand=True, ipady=7)
        if picker:

            def choose():
                path = (
                    filedialog.askopenfilename(title="Song wählen")
                    if key == "Song"
                    else " | ".join(filedialog.askopenfilenames(title="Referenzbilder wählen"))
                )
                if path:
                    self.vars[key].set(path)

            action(row, "Auswählen...", choose).pack(side="left", padx=(8, 0))

    def area(self, frame, key, title):
        label(frame, title).pack(anchor="w", pady=(12, 4))
        box = ScrolledText(
            frame,
            height=5,
            wrap="word",
            undo=True,
            font=("Segoe UI", 11),
            bg="#0b1520",
            fg=TEXT,
            insertbackground=TEXT,
            padx=10,
            pady=7,
            relief="flat",
            width=30,
        )
        box.pack(fill="x")
        box.bind("<<Modified>>", self.modified)
        self.texts[key] = box

    def toggle(self):
        self.pro = not self.pro
        self.show(min(3, self.step))

    def advance(self):
        if self.step == 4:
            self.save()
        else:
            self.show(4 if self.pro else self.step + 1)

    def show(self, index):
        self.step = index
        if index == 4:
            self.pro = False
        self.mode.configure(text="Easy-Modus" if self.pro else "Profi-Ansicht")
        self.back.configure(state="normal" if index and not self.pro else "disabled")
        self.next.configure(
            text="Projekt speichern"
            if index == 4
            else "Briefing prüfen"
            if self.pro or index == 3
            else "Weiter"
        )
        self.hint.configure(
            text="Alle Angaben" if self.pro else f"Easy   ·   Schritt {index + 1} von 5"
        )
        for i, (card, b) in enumerate(zip(self.cards, self.buttons, strict=True)):
            card.pack_forget()
            if i == index or (self.pro and i < 4):
                card.pack(fill="x", pady=(0, 10))
            b.configure(
                bg="#0e2a3a" if i == index else PANEL,
                fg=ACCENT if i == index else MUTED,
                highlightbackground=ACCENT if i == index else LINE,
            )
        if index == 4:
            self.check()
        self.body.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        if self.pro:
            self.canvas.yview_moveto(self.cards[index].winfo_y() / max(1, self.body.winfo_height()))
        else:
            self.canvas.yview_moveto(0)

    def check(self):
        for widget in self.review.winfo_children():
            widget.destroy()
        values = self.values()
        issues = project.questions(values)
        msg = label(
            self.review, f"{len(issues)} offene Fragen" if issues else "Alle Angaben ausgefüllt"
        )
        msg.configure(fg="#f2c14e" if issues else "#36d07a")
        msg.pack(anchor="w")
        for issue in issues:
            label(self.review, issue).pack(anchor="w")
        for i, keys in enumerate(
            (
                ("Titel", "Projektart", "Format"),
                ("Dauer", "Song", "Tempo", "Songtext"),
                ("Handlung", "Stil 1", "Stil 2", "Stil 3", "Bildlook"),
                ("Figuren", "Referenzbilder"),
            )
        ):
            line = tk.Frame(self.review, bg=PANEL)
            line.pack(fill="x", pady=6)
            action(line, STEPS[i] + " bearbeiten", lambda j=i: self.show(j)).pack(
                side="right", anchor="n"
            )
            info = label(
                line,
                "\n".join(f"{k}    {values[k]}" for k in keys if values[k].strip()) or "Noch offen",
            )
            info.configure(wraplength=525, fg=TEXT)
            info.pack(side="left")

    def values(self):
        return {
            key: self.texts[key].get("1.0", "end-1c") if key in self.texts else var.get()
            for key, var in self.vars.items()
        }

    def modified(self, event):
        if event.widget.edit_modified():
            event.widget.edit_modified(False)
            self.status()

    def status(self, *_):
        styles = [self.vars[f"Stil {i}"].get() for i in range(1, 4)]
        for key, item, b in self.chips:
            active = item in styles if key == "styles" else self.vars[key].get() == item
            b.configure(
                relief="sunken" if active else "flat",
                bg="#12445a" if active else "#152331",
                fg=ACCENT if active else TEXT,
                highlightbackground=ACCENT if active else LINE,
            )
        name = self.path.name if self.path else "Neues Projekt"
        state = (
            "Ungespeichert"
            if self.values() != self.baseline
            else ("Gespeichert" if self.path else "Entwurf")
        )
        self.info.configure(text=f"{state}   ·   {self.vars['Titel'].get() or name}")
        self.root.title(f"{name} · Maestro Assistent AI {__version__}")

    def reset(self, values, path=None, restored=False):
        self.path = path
        self.baseline = None if restored else values
        for key, value in values.items():
            if key in self.texts:
                box = self.texts[key]
                box.delete("1.0", "end")
                box.insert("1.0", value)
                box.edit_reset()
            else:
                self.vars[key].set(value)
        self.show(0)
        self.status()

    def proceed(self):
        if self.values() == self.baseline:
            return True
        answer = messagebox.askyesnocancel(
            "Ungespeicherte Änderungen", "Änderungen zuerst speichern?"
        )
        return answer is False or (answer is True and self.save())

    def close(self):
        if self.proceed():
            self.root.destroy()

    def new(self):
        if self.proceed():
            self.reset(project.empty())

    def save(self, copy=False):
        try:
            path = self.path
            if copy or not path:
                HOME.mkdir(parents=True, exist_ok=True)
                name = filedialog.asksaveasfilename(
                    initialdir=str(HOME.resolve()),
                    defaultextension=".json",
                    filetypes=[("AI-Projekt", "*.json")],
                )
                if not name:
                    return False
                path = Path(name)
            values = self.values()
            project.save(path, values)
            self.path = path
            self.baseline = values
            self.status()
            return True
        except (ValueError, OSError) as exc:
            messagebox.showerror(
                "Speichern fehlgeschlagen", f"{exc}\\nBitte unter neuem Namen speichern."
            )
            return False

    def open(self):
        if not self.proceed():
            return
        name = filedialog.askopenfilename(
            initialdir=str(HOME.resolve() if HOME.exists() else Path.cwd()),
            filetypes=[("AI-Projekte und Sicherungen", "*.json *.bak")],
        )
        if not name:
            return
        path = Path(name)
        try:
            try:
                values = project.load(path)
            except (OSError, ValueError):
                backup = path.with_suffix(".json.bak")
                if path.suffix.lower() != ".json" or not backup.exists():
                    raise
                if not messagebox.askyesno("Lesefehler", "Stattdessen die Sicherung öffnen?"):
                    return
                path = backup
                values = project.load(path)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Öffnen fehlgeschlagen", str(exc))
            return
        if path.suffix.lower() == ".bak":
            self.reset(values, restored=True)
            messagebox.showinfo("Sicherung geöffnet", "Bitte unter einem neuen Namen speichern.")
        else:
            self.reset(values, path)


def help_page(tabs):
    page = ttk.Frame(tabs, padding=18)
    tabs.add(page, text="Hilfe")
    ttk.Label(page, text=f"Maestro Assistent AI {__version__}", style="Title.TLabel").pack(
        anchor="w"
    )
    body = ScrolledText(page, wrap="word", height=6, font="TkTextFont", padx=12, pady=12)
    body.pack(fill="both", expand=True, pady=12)
    body.insert(
        "1.0",
        """Projekt anlegen

1. Im Easy-Modus Projektart, Namen und Format wählen. Mit Weiter zum Song wechseln.
2. Dauer und Songtext eingeben. Bei einem Instrumentalstück „instrumental“ eintragen.
3. Die Idee beschreiben, Stile anklicken und Figuren sowie Bilder ergänzen.
4. „Prüfen“ zeigt offene Fragen. Mit Strg+S jederzeit speichern.

Profi-Ansicht zeigt alle Eingaben untereinander. Die Schrittleiste springt zum Abschnitt.

Die JSON-Datei enthält nur Text und Medienpfade. Originalmedien am bisherigen Ort behalten.
Beim erneuten Speichern wird der vorige Stand als .json.bak gesichert.
Über „Öffnen“ eine Sicherung wählen und unter neuem Namen speichern.

Maestro
Die Technik-Reiter benötigen für Live-Abfragen MAESTRO_MCP_COMMAND aus Agent Access.
Der Projektassistent funktioniert vollständig offline und startet keine Renderaufträge.

Änderungen
0.2.2   Start mit älteren MCP-Dateien korrigiert. Offline-Planung bei Importfehlern.
0.2.1   Easy-Modus, Profi-Ansicht, Stilknöpfe und bearbeitbare Zusammenfassung.
0.2.0   Projektassistent, Stilwahl, Briefingprüfung, JSON-Sicherung, Windows-Start und Hilfe.
0.1.0   API-Katalog, Modellübersicht, Systemstatus und lokale Lesezugriffe.""",
    )
    body.configure(state="disabled")
