"""Native Maestro desktop inspector."""

import json
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText

from maestro_assistent_ai import __version__
from maestro_assistent_ai.domain.catalog import review
from maestro_assistent_ai.ui.project import ACCENT, BG, PANEL, TEXT, Editor, help_page

INK = "#162b42"
TEAL = "#006c64"
PAPER = "#f3f6f9"


def button(parent, title, action, primary=False):
    item = ttk.Button(
        parent, text=title, command=action, style="Action.TButton" if primary else "TButton"
    )
    item.pack(side="left", padx=(0, 8))
    return item


def write(widget, value):
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("end", value)
    widget.configure(state="disabled")


def pretty(row):
    return json.dumps(row, ensure_ascii=False, indent=2)


class Browser:
    def __init__(self, parent, models=False):
        self.rows = []
        self.models = models
        self.fields = (
            ("name", "family", "architecture")
            if models
            else ("operation_id", "domain", "method", "scope")
        )
        titles = (
            ("Modell", "Familie", "Architektur")
            if models
            else ("Operation", "Bereich", "HTTP", "Scope")
        )
        self.bar = ttk.Frame(parent)
        self.bar.pack(fill="x", pady=(0, 14))
        filters = ttk.Frame(parent)
        filters.pack(fill="x", pady=(0, 10))
        ttk.Label(filters, text="Suche").pack(side="left")
        self.query = tk.StringVar()
        entry = ttk.Entry(filters, textvariable=self.query)
        entry.pack(side="left", fill="x", expand=True, padx=10)
        self.filters = {}
        for field in ("family",) if models else ("domain", "scope"):
            box = ttk.Combobox(filters, state="readonly", width=16)
            box.pack(side="left", padx=4)
            box.bind("<<ComboboxSelected>>", self.render)
            self.filters[field] = box
        self.count = ttk.Label(filters, width=16, anchor="e")
        self.count.pack(side="right")
        body = ttk.Panedwindow(parent, orient="horizontal")
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        right = ttk.Frame(body, padding=(12, 0, 0, 0))
        body.add(left, weight=3)
        body.add(right, weight=2)
        self.table = ttk.Treeview(left, columns=self.fields, show="headings", selectmode="browse")
        for i, (field, title) in enumerate(zip(self.fields, titles, strict=True)):
            self.table.heading(field, text=title, anchor="w")
            self.table.column(field, width=235 if not i else 95, minwidth=48)
        scroll = ttk.Scrollbar(left, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="both", expand=True)
        self.table.tag_configure("stripe", background="#eef5f6")
        self.table.bind("<<TreeviewSelect>>", self.select)
        self.heading = ttk.Label(right, style="Title.TLabel")
        self.heading.pack(anchor="w", pady=(0, 10))
        self.detail = ScrolledText(
            right,
            width=32,
            height=8,
            wrap="word",
            relief="flat",
            padx=12,
            pady=12,
            fg=INK,
            font="TkTextFont",
        )
        self.detail.pack(fill="both", expand=True)
        self.query.trace_add("write", self.render)
        self.populate([])

    def populate(self, rows):
        self.rows = rows
        for field, box in self.filters.items():
            first = {"scope": "Alle Scopes", "domain": "Alle Bereiche", "family": "Alle Familien"}[
                field
            ]
            box["values"] = [first, *sorted({str(r.get(field, "–")) for r in rows})]
            box.current(0)
        self.query.set("")

    def render(self, *_):
        self.table.delete(*self.table.get_children())
        term = self.query.get().strip().casefold()
        count = 0
        for index, row in enumerate(self.rows):
            if any(
                box.current() > 0 and str(row.get(k, "–")) != box.get()
                for k, box in self.filters.items()
            ):
                continue
            if term and term not in pretty(row).casefold():
                continue
            self.table.insert(
                "",
                "end",
                iid=str(index),
                values=[str(row.get(k, "–")) for k in self.fields],
                tags=("stripe",) if count % 2 else (),
            )
            count += 1
        self.count.configure(text=f"{count} von {len(self.rows)}")
        if count:
            self.table.selection_set(self.table.get_children()[0])
        else:
            self.select()

    def selected(self):
        ids = self.table.selection()
        return self.rows[int(ids[0])] if ids else None

    def select(self, *_):
        row = self.selected()
        if row is None:
            self.heading.configure(text="Keine Treffer" if self.rows else "Noch keine Daten")
            hint = (
                "Modelle abrufen" if self.models else "JSON importieren oder Katalog aktualisieren"
            )
            write(self.detail, "Filter anpassen" if self.rows else hint)
            return
        self.heading.configure(text="Modellprofil" if self.models else review(row))
        if self.models:
            features = {
                "is_t2v": "Text zu Video",
                "is_i2v": "Bild zu Video",
                "supports_audio_input": "Audioeingabe",
                "generates_audio": "Audioerzeugung",
                "supports_ref_images": "Referenzbilder",
                "supports_image_edit": "Bildbearbeitung",
            }
            supported = [label for field, label in features.items() if row.get(field) is True]
            title = row.get("name") or row.get("model_type")
            subtitle = row.get("description", "")
            info = " · ".join(supported) or "Keine Merkmale angegeben"
        else:
            title = row["operation_id"]
            subtitle = row.get("summary", "")
            info = f"{row.get('method', '–')}  {row.get('path', '–')}"
        write(self.detail, f"{title}\n\n{subtitle}\n\n{info}\n\nTechnische Daten\n{pretty(row)}")


class Desktop:
    def __init__(self, root):
        self.root = root
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        root.configure(bg=BG)
        root.title("Maestro Assistent AI")
        root.geometry("1140x720")
        root.minsize(890, 560)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), foreground=INK, background=PAPER)
        style.configure("Title.TLabel", font=("Segoe UI", 11, "bold"), foreground=TEAL)
        style.configure("TNotebook.Tab", padding=(18, 10))
        style.map("TNotebook.Tab", background=[("selected", "white")])
        style.configure("TButton", padding=(12, 7))
        style.configure("Action.TButton", background=TEAL, foreground="white")
        style.map("Action.TButton", background=[("disabled", "#768694"), ("active", "#00534d")])
        style.configure("Treeview", rowheight=31, fieldbackground="white")
        style.map("Treeview", background=[("selected", TEAL)], foreground=[("selected", "white")])
        style.configure("Treeview.Heading", padding=7)
        header = tk.Frame(root, bg=PANEL, padx=22, pady=16)
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"Maestro Assistent AI   {__version__}",
            bg=PANEL,
            fg="white",
            font=("Segoe UI", 17, "bold"),
        ).pack(side="left")
        self.connection = tk.Label(
            header, text="Offline · noch nicht geprüft", bg=PANEL, fg="#9de4d8"
        )
        self.connection.pack(side="right")
        self.note = ttk.Label(
            root,
            text="Lokale Planung   ·   Maestro nur lesend   ·   Kein Renderstart",
            padding=(20, 10),
            wraplength=840,
        )
        self.note.configure(background=BG, foreground=TEXT)
        self.note.pack(side="bottom", fill="x")
        style.configure("Main.TNotebook", background=BG, borderwidth=0)
        style.configure("Main.TNotebook.Tab", background=PANEL, foreground=TEXT, padding=(24, 9))
        style.map(
            "Main.TNotebook.Tab",
            background=[("selected", "#0e2a3a")],
            foreground=[("selected", ACCENT)],
        )
        tabs = ttk.Notebook(root, style="Main.TNotebook")
        tabs.pack(fill="both", expand=True, padx=18, pady=(18, 0))
        self.editor = Editor(root, tabs)
        try:
            from maestro_assistent_ai import catalog
            from maestro_assistent_ai.adapters.maestro_mcp.client import MaestroMcpClient
            from maestro_assistent_ai.ui import service

            required = ("get_status", "list_models", "catalog", "describe_operation")
            if not all(callable(getattr(MaestroMcpClient, name, None)) for name in required):
                raise ImportError("Die installierte client.py ist veraltet.")
        except (ImportError, SyntaxError) as exc:
            self.connection.configure(text="Offline · Technik nicht verfügbar")
            self.message(
                "Projektplanung verfügbar. Bitte das komplette ZIP in einen neuen Ordner entpacken."
            )
            info = ttk.Frame(tabs, padding=18)
            tabs.add(info, text="Technik")
            ttk.Label(
                info, text="Maestro-Modul konnte nicht geladen werden", style="Title.TLabel"
            ).pack(anchor="w")
            ttk.Label(
                info,
                text=f"{exc}\n\nSTART.bat aus dem frisch entpackten Ordner starten. "
                "Nur Projektdateien aus der bisherigen Installation übernehmen.",
                wraplength=720,
            ).pack(anchor="w", pady=12)
            help_page(tabs)
            return
        self.service = service
        tech = ttk.Notebook(tabs)
        tabs.add(tech, text="Technik")
        pages = []
        for title in ("API-Katalog", "Modelle", "Systemstatus", "Berechtigungen"):
            page = ttk.Frame(tech, padding=16)
            tech.add(page, text=title)
            pages.append(page)
        help_page(tabs)
        self.ops = Browser(pages[0])
        self.models = Browser(pages[1], True)
        self.imp = button(self.ops.bar, "JSON importieren", self.choose)
        bar = ttk.Frame(pages[2])
        bar.pack(fill="x", pady=(0, 14))
        self.loaded = ttk.Label(pages[2], text="Geladenes Modell · –", style="Title.TLabel")
        self.loaded.pack(anchor="w", pady=8)
        meters = ttk.Frame(pages[2])
        meters.pack(fill="x", pady=(0, 16))
        self.meters = {}
        for i, (name, section, field) in enumerate(
            (
                ("CPU", "cpu", "percent"),
                ("RAM", "ram", "percent"),
                ("GPU", "gpu", "percent"),
                ("VRAM", "gpu", "vram_percent"),
            )
        ):
            meters.columnconfigure(i, weight=1)
            label = ttk.Label(meters, text=f"{name}   –")
            label.grid(row=0, column=i, sticky="w")
            meter = ttk.Progressbar(meters)
            meter.grid(row=1, column=i, sticky="ew", padx=(0, 12), pady=6)
            self.meters[name] = (section, field, label, meter)
        self.stats = ScrolledText(pages[2], height=8, relief="flat", padx=15, pady=15, fg=INK)
        self.stats.pack(fill="both", expand=True)
        write(self.stats, "Verbindung prüfen, um den aktuellen Systemstatus abzurufen.")
        self.actions = {
            "list_operations": button(
                self.ops.bar, "Katalog aktualisieren", lambda: self.run("list_operations"), True
            ),
            "describe_operation": button(self.ops.bar, "Live-Schema", self.describe),
            "list_models": button(
                self.models.bar, "Modelle abrufen", lambda: self.run("list_models"), True
            ),
            "get_status": button(bar, "Verbindung prüfen", lambda: self.run("get_status"), True),
        }
        page = pages[3]
        ttk.Label(page, text="Lesezugriffe der Desktop-App", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            page,
            text="Änderungen werden lokal gespeichert. Sie gelten ab der nächsten "
            "Abfrage und betreffen weder die CLI noch Maestro selbst.",
            wraplength=720,
        ).pack(anchor="w", pady=12)
        try:
            allowed = service.permissions()
        except (ValueError, OSError) as exc:
            allowed = set()
            self.message(f"Zugriffe gesperrt. Berechtigungen neu setzen. {exc}")
        self.flags = {}
        for name, label in service.TOOLS.items():
            flag = tk.BooleanVar(value=name in allowed)
            self.flags[name] = flag
            ttk.Checkbutton(
                page, text=f"{label}   ({name})", variable=flag, command=self.persist
            ).pack(anchor="w", pady=7)
        ttk.Separator(page).pack(fill="x", pady=18)
        ttk.Label(page, text="Dauerhaft gesperrt", style="Title.TLabel").pack(anchor="w")
        ttk.Label(page, text="Renderstarts, Änderungen, Löschungen und execute_operation").pack(
            anchor="w", pady=8
        )
        self.controls()
        if catalog.CACHE.exists():
            self.run("import", catalog.CACHE)

    def message(self, text):
        self.note.configure(text=text)

    def controls(self):
        self.imp.configure(state="disabled" if self.busy else "normal")
        for name, action in self.actions.items():
            action.configure(
                state="normal" if not self.busy and self.flags[name].get() else "disabled"
            )

    def persist(self):
        try:
            self.service.store({k for k, v in self.flags.items() if v.get()})
            self.message("Desktop-Berechtigungen gespeichert.")
        except OSError as exc:
            for flag in self.flags.values():
                flag.set(False)
            self.message(f"Speichern fehlgeschlagen. Zugriffe in diesem Fenster gesperrt. {exc}")
        self.controls()

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[("Maestro-Katalog", "*.json")])
        if path:
            self.run("import", Path(path))

    def describe(self):
        row = self.ops.selected()
        if row:
            self.run("describe_operation", row["operation_id"])
        else:
            self.message("Zuerst eine Operation auswählen.")

    def run(self, tool, key=None):
        if self.busy:
            return
        self.busy = True
        self.controls()
        self.message("Bitte warten …")
        job = (
            self.pool.submit(self.service.load, key)
            if tool == "import"
            else self.pool.submit(self.service.fetch, tool, key)
        )

        def poll():
            if not job.done():
                self.root.after(70, poll)
                return
            self.busy = False
            self.controls()
            try:
                result = job.result()
            except Exception as exc:
                if tool != "import":
                    self.connection.configure(text="Letzte Abfrage fehlgeschlagen")
                self.message(str(exc))
                return
            timestamp = datetime.now().strftime("%H:%M:%S")
            if tool != "import":
                self.connection.configure(text=f"Maestro erreicht · {timestamp}")
            if tool == "get_status":
                model = result.get("model")
                loaded = "–"
                if isinstance(model, dict):
                    loaded = model.get("name") if model.get("loaded") else "Keines"
                self.loaded.configure(text=f"Geladenes Modell · {loaded or '–'}")
                for name, (section, field, label, meter) in self.meters.items():
                    data = result.get(section)
                    value = data.get(field) if isinstance(data, dict) else None
                    valid = (
                        type(value) in (float, int)
                        and 0 <= value <= 100
                        and data.get("available") is not False
                    )
                    meter.configure(value=value if valid else 0)
                    label.configure(text=f"{name}   {value:g} %" if valid else f"{name}   –")
                write(self.stats, pretty(result))
            elif tool == "list_models":
                self.models.populate(result)
            elif tool == "describe_operation":
                dialog = tk.Toplevel(self.root)
                dialog.title(f"Live-Schema · {key}")
                view = ScrolledText(dialog, wrap="word", padx=12, pady=12)
                view.pack(fill="both", expand=True)
                write(view, pretty(result))
            else:
                self.ops.populate(result)
            self.message(f"Aktualisiert um {timestamp} · Nur Lesezugriff")

        poll()


def main():
    root = tk.Tk()
    app = Desktop(root)
    try:
        root.mainloop()
    finally:
        app.pool.shutdown(wait=False, cancel_futures=True)


if __name__ == "__main__":
    main()
