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


class Editor:
    def __init__(self, root, tabs):
        self.root = root
        self.vars = {key: tk.StringVar() for key in project.FIELDS}
        self.page = ttk.Frame(tabs, padding=12)
        tabs.add(self.page, text="Projekt")
        bar = ttk.Frame(self.page)
        bar.pack(fill="x", pady=(0, 12))
        for label, action in (
            ("Neu", self.new),
            ("Öffnen", self.open),
            ("Speichern", self.save),
            ("Speichern unter...", lambda: self.save(True)),
            ("Briefing prüfen", self.check),
        ):
            style = "Action.TButton" if label == "Speichern" else "TButton"
            ttk.Button(bar, text=label, command=action, style=style).pack(side="left", padx=(0, 7))
        self.info = ttk.Label(self.page, style="Title.TLabel", anchor="w")
        self.info.pack(side="bottom", fill="x", pady=(8, 0))
        self.sections = ttk.Notebook(self.page)
        self.sections.pack(fill="both", expand=True)
        for label in ("Briefing", "Handlung & Songtext", "Figuren & Stil"):
            frame = ttk.Frame(self.sections, padding=12)
            self.sections.add(frame, text=label)
        base, text, style = self.sections.winfo_children()
        for frame in (base, style):
            frame.columnconfigure(1, weight=1)
        self.field(base, 0, "Titel")
        self.field(base, 1, "Projektart", project.KINDS, True)
        self.field(base, 2, "Format", project.FORMATS, True)
        self.field(base, 3, "Dauer", label="Dauer (z. B. 03:20)")
        self.field(base, 4, "Song", picker=True)
        self.field(base, 5, "Tempo", label="Tempo (BPM oder Beschreibung)")
        ttk.Label(
            base,
            text="Song bei Kurzfilm und Promo optional. Entwürfe jederzeit speichern.",
        ).grid(row=6, columnspan=3, sticky="w", pady=6)
        self.texts = {}
        text.rowconfigure(1, weight=1)
        for i, key in enumerate(("Handlung", "Songtext")):
            text.columnconfigure(i, weight=1, uniform="text")
            ttk.Label(text, text=key, style="Title.TLabel").grid(row=0, column=i, sticky="w")
            widget = ScrolledText(
                text, height=6, width=30, wrap="word", undo=True, font="TkTextFont"
            )
            widget.grid(row=1, column=i, sticky="nsew", padx=(0, 8), pady=6)
            self.texts[key] = widget
            widget.bind("<<Modified>>", self.modified)
        self.field(style, 0, "Figuren")
        self.field(style, 1, "Referenzbilder", picker=True)
        for i in range(1, 4):
            self.field(style, i + 1, f"Stil {i}", STYLES, label=f"Genre / Stimmung {i}")
        self.field(style, 5, "Bildlook", LOOKS)
        ttk.Label(
            style,
            text="Bis zu drei Stile und ein Bildlook. Eigene Begriffe sind möglich.",
        ).grid(row=6, columnspan=3, sticky="w", pady=6)
        self.reset(project.empty())
        for var in self.vars.values():
            var.trace_add("write", self.status)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def field(self, frame, row, key, options=None, locked=False, picker=False, label=None):
        ttk.Label(frame, text=label or key).grid(
            row=row, column=0, sticky="w", padx=(0, 18), pady=5
        )
        var = self.vars[key]
        if options:
            entry = ttk.Combobox(
                frame, values=options, textvariable=var, state="readonly" if locked else "normal"
            )
        else:
            entry = ttk.Entry(frame, textvariable=var)
        entry.grid(row=row, column=1, sticky="ew", pady=3)
        if picker:

            def choose():
                if key == "Song":
                    path = filedialog.askopenfilename(title="Song wählen")
                else:
                    path = " | ".join(filedialog.askopenfilenames(title="Referenzbilder wählen"))
                if path:
                    var.set(path)

            ttk.Button(frame, text="Auswählen...", command=choose).grid(row=row, column=2, padx=6)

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
        name = self.path.name if self.path else "Neues Projekt"
        state = (
            "Ungespeichert"
            if self.values() != self.baseline
            else ("Gespeichert" if self.path else "Entwurf")
        )
        self.info.configure(text=f"{name}   ·   {state}")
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
        self.sections.select(0)
        self.status()

    def check(self):
        missing = project.questions(self.values())
        messagebox.showinfo(
            "Briefing prüfen",
            "\\n".join(missing)
            or "Angaben vollständig. Medien und Machbarkeit noch ungeprüft.",
        )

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

1. Titel, Projektart, Format und Dauer eintragen. Für ein Musikvideo einen Song auswählen.
2. Handlung und Songtext eingeben. Bei einem Instrumentalstück „instrumental“ eintragen.
3. Figuren, Referenzen, bis zu drei Stile und einen Bildlook wählen.
4. „Briefing prüfen“ zeigt offene Fragen. Entwürfe lassen sich jederzeit speichern.

Die JSON-Datei enthält nur Text und Medienpfade. Originalmedien am bisherigen Ort behalten.
Beim erneuten Speichern wird der vorige Stand als .json.bak gesichert.
Über „Öffnen“ eine Sicherung wählen und unter neuem Namen speichern.

Maestro
Die Technik-Reiter benötigen für Live-Abfragen MAESTRO_MCP_COMMAND aus Agent Access.
Der Projektassistent funktioniert vollständig offline und startet keine Renderaufträge.

Änderungen
0.2.0   Projektassistent, Stilwahl, Briefingprüfung, JSON-Sicherung, Windows-Start und Hilfe.
0.1.0   API-Katalog, Modellübersicht, Systemstatus und lokale Lesezugriffe.""",
    )
    body.configure(state="disabled")
