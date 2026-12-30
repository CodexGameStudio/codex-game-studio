"""Desktop launcher. Run from a trusted extracted template, never from a selected game's code."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, urlencode

from studio.desk import (
    DEFAULTS,
    EDITABLE,
    OPTIONS,
    brief,
    local,
    preferences,
    prompt,
    save_preferences,
)
from studio.runner import ConfigError, load, write_json
from studio.setup import init_project

ROOT = Path(__file__).resolve().parent
PROFILES = {
    "Unity": "unity",
    "Godot": "godot",
    "Unreal Engine": "unreal",
    "Web": "web",
    "Other": "custom",
}


def create(parent, name, choices):
    name = name.strip()
    if not parent.is_absolute() or not parent.is_dir():
        raise ConfigError("Choose an existing parent folder with Browse.")
    if (
        not name
        or name in (".", "..")
        or name[-1] == "."
        or len(name) > 90
        or any(ch in '<>:"/\\|?*' or ord(ch) < 32 for ch in name)
    ):
        raise ConfigError(
            "Enter a short folder name, without slashes or special path characters."
        )
    target = parent.resolve() / name
    if target.exists() or target.is_symlink():
        raise ConfigError(
            "That name is taken. Choose another name or use Open project."
        )
    init_project(ROOT, target, PROFILES.get(choices["Engine"], "auto"), with_git=True)
    return target


def chat_link(game, message):
    def link(body):
        return "codex://new?" + urlencode(
            {"path": str(game.resolve()), "prompt": body}, quote_via=quote
        )

    uri = link(message)
    if len(uri) <= 1900:
        return uri
    # Preserve long/Unicode ideas without relying on OS URL length limits.
    folder = local(game, "draft.txt").parent
    folder.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        prefix="idea-",
        suffix=".txt",
        dir=folder,
        delete=False,
        encoding="utf8",
    ) as draft:
        draft.write(message)
    prefix = "$new-game " if message.startswith("$new-game") else ""
    return link(
        prefix
        + "Read my full request in .studio/"
        + Path(draft.name).name
        + ". Preserve existing approvals and stay within scope."
    )


def launch(uri):
    if sys.platform == "win32":
        os.startfile(uri)
    else:
        opener = shutil.which("open" if sys.platform == "darwin" else "xdg-open")
        if not opener:
            raise ConfigError("No link handler found. Use Copy prompt instead.")
        subprocess.run([opener, uri], check=True, timeout=10)


def main():
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk

    except ImportError:
        sys.exit("Install Python with Tk, or use python studio.py new in a terminal.")
    try:
        win = tk.Tk()
    except tk.TclError as exc:
        sys.exit(
            f"Desktop window unavailable ({exc}). Use python studio.py new in a terminal."
        )
    win.title("Codex Game Studio")
    win.configure(bg="#0b0f1f")
    win.columnconfigure(0, weight=1)
    win.rowconfigure(0, weight=1)
    style = ttk.Style()
    style.theme_use("clam")
    dark, panel, mint, white = "#0b0f1f", "#1b233b", "#8de7d4", "#faf9f5"
    style.configure(
        "TButton", padding=(12, 9), background=panel, foreground=white, borderwidth=0
    )
    style.map("TButton", background=[("active", "#354364")])
    style.configure(
        "Start.TButton", background=mint, foreground=dark, font=("Segoe UI", 11, "bold")
    )
    style.map("Start.TButton", background=[("active", "#b5f9ea")])
    style.configure("TCombobox", padding=6, arrowsize=16)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", panel)],
        foreground=[("readonly", white)],
    )
    # Scroll when OS font scaling exceeds available height.
    canvas = tk.Canvas(win, bg=dark, highlightthickness=0)
    canvas.grid(row=0, column=0, sticky="nsew")
    bar = ttk.Scrollbar(win, command=canvas.yview)
    bar.grid(row=0, column=1, sticky="ns")
    canvas.configure(yscrollcommand=bar.set)
    box = tk.Frame(canvas, bg=dark, padx=24, pady=16)
    holder = canvas.create_window(0, 0, anchor="nw", window=box)
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(holder, width=e.width))
    box.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    for j in range(2):
        box.columnconfigure(j, weight=1, uniform="fields")

    def label(text, row, col=0, span=2, color=white, size=10):
        w = tk.Label(
            box,
            text=text,
            bg=dark,
            fg=color,
            font=("Segoe UI", size, "bold"),
            justify="left",
            anchor="w",
            wraplength=650,
        )
        w.grid(row=row, column=col, columnspan=span, sticky="ew", padx=5, pady=(6, 3))
        return w

    state = {"game": None}
    parent = tk.StringVar(value=str(Path.home()))
    name = tk.StringVar()
    fields = {k: tk.StringVar(value=v) for k, v in DEFAULTS.items()}

    def choices():
        return {k: v.get() for k, v in fields.items()}

    label("CODEX GAME STUDIO     /     1.3", 0, color=mint)
    heading = label("Start a game", 1, span=1, size=20)

    def entry(var, row, col):
        w = tk.Entry(
            box,
            textvariable=var,
            bg=panel,
            fg=white,
            insertbackground=white,
            relief="flat",
            font=("Segoe UI", 11),
            readonlybackground=panel,
        )
        w.grid(row=row, column=col, sticky="ew", padx=5, ipady=6)
        return w

    label("Game folder name", 2, span=1)
    label("Create inside", 2, 1, 1)
    title = entry(name, 3, 0)
    location = entry(parent, 3, 1)

    def browse():
        path = filedialog.askdirectory(title="Choose the parent folder", mustexist=True)
        if path:
            parent.set(path)

    pick = ttk.Button(box, text="Browse…", command=browse)
    pick.grid(row=4, column=1, sticky="e", padx=5, pady=4)
    info = label("Your game idea", 5)
    idea = tk.Text(
        box,
        height=3,
        width=40,
        wrap="word",
        bg=panel,
        fg=white,
        insertbackground=mint,
        font=("Segoe UI", 11),
        padx=9,
        pady=8,
        relief="flat",
    )
    idea.grid(row=6, column=0, columnspan=2, sticky="ew", padx=5)
    widgets = {}
    for i, (key, options) in enumerate(OPTIONS.items()):
        r = 7 + (i // 2) * 2
        label(key, r, i % 2, 1)
        w = ttk.Combobox(
            box, values=list(options), state="readonly", textvariable=fields[key]
        )
        widgets[key] = w
        w.grid(row=r + 1, column=i % 2, sticky="ew", padx=5)
        w.bind("<MouseWheel>", lambda e: "break")

    label("Model and speed stay in Codex.", 15, span=1, color=mint)

    def defaults():
        phase = load(state["game"]).get("phase") if state["game"] else "questionnaire"
        for k, v in DEFAULTS.items():
            if phase == "questionnaire" or k in EDITABLE:
                fields[k].set(v)

    ttk.Button(box, text="Restore defaults", command=defaults).grid(
        row=15, column=1, sticky="ew", padx=5
    )
    note = label(
        "Idea and preferences save locally. Review your draft in Codex before sending.",
        16,
        color="#bac2dc",
    )
    status = label("", 18, color=mint)

    def draft():
        game = state["game"]
        phase = load(game).get("phase", "production") if game else "questionnaire"
        text = prompt(choices(), idea.get("1.0", "end").strip(), phase)
        if game and phase == "production" and not (game / "studio/desk.py").exists():
            text = text.replace(
                "current studio brief", "project notes in docs/Project.md"
            )
        return text

    def copy():
        win.clipboard_clear()
        win.clipboard_append(draft())
        status.config(text="Copied. Paste in a fresh Codex chat in your game folder.")

    def refresh():
        game = state["game"]
        status.config(
            text=brief(game)
            if game
            else "Your game folder will be created separately from this template."
        )

    def select(game):
        cfg = load(game)
        if cfg.get("workspace") != "project":
            raise ConfigError(
                "Select the initialized game folder containing studio.json."
            )
        saved = preferences(game)
        if not saved and cfg.get("candidate"):
            saved["Engine"] = next(
                (k for k, v in PROFILES.items() if v == cfg["candidate"]),
                "Help me choose",
            )
        if state["game"] != game:
            path = local(game, "launcher-idea.json")
            saved_idea = ""
            if cfg.get("phase") == "questionnaire" and path.is_file():
                saved_idea = json.loads(path.read_text(encoding="utf8"))
                if not isinstance(saved_idea, str):
                    raise ConfigError("The saved game idea is not text.")
            idea.delete("1.0", "end")
            idea.insert("1.0", saved_idea)
        state["game"] = game
        heading.config(text="Your project")
        name.set(game.name)
        parent.set(str(game.parent))
        for w in (title, location):
            w.configure(state="readonly")
        for k, v in fields.items():
            v.set(saved.get(k, DEFAULTS[k]))
        pick.config(text="Refresh status", command=protect(refresh))
        start.config(text="Save & open Codex")
        save.config(text="Save preferences")
        for key, widget in widgets.items():
            widget.configure(
                state="readonly"
                if cfg.get("phase") == "questionnaire" or key in EDITABLE
                else "disabled"
            )
        if not (game / "studio/desk.py").exists() or "Every verification" not in (
            game / "studio/desk.py"
        ).read_text(encoding="utf8"):
            note.config(
                text="Older project. Playtest choices are prompt instructions only."
            )
        else:
            note.config(
                text="Reasoning and speed are guidance. Review your draft before sending."
            )
        if cfg.get("phase") != "questionnaire":
            idea.grid_remove()
            info.config(
                text="You can request changes in chat. Existing approvals and engine settings stay in place."
            )

        else:
            idea.grid()
            info.config(text="Your game idea · saved locally in .studio")

        refresh()

    def choose():
        path = filedialog.askdirectory(
            title="Select an existing studio game", mustexist=True
        )
        if path:
            select(Path(path).resolve())

    def protect(fn):
        def run():
            try:
                fn()
            except (
                OSError,
                ValueError,
                sqlite3.Error,
                subprocess.SubprocessError,
            ) as e:
                messagebox.showerror(
                    "Studio",
                    str(e)
                    + "\n\nIf Codex did not open, use Copy prompt and open the folder manually.",
                )

        return run

    def commit(open_chat):
        if state["game"] is None:
            state["game"] = create(Path(parent.get()), name.get(), choices())
        game = state["game"]
        save_preferences(game, choices())
        if load(game).get("phase") == "questionnaire":
            write_json(
                local(game, "launcher-idea.json"), idea.get("1.0", "end").strip()
            )
        select(game)
        if open_chat:
            launch(chat_link(game, draft()))
            status.config(
                text="Requested a new Codex chat. Check the folder, review your draft and press Send. If needed use Copy prompt."
            )

    ttk.Button(box, text="Open project…", command=protect(choose)).grid(
        row=1, column=1, sticky="e", padx=5
    )
    start = ttk.Button(
        box,
        text="Create & open Codex",
        style="Start.TButton",
        command=protect(lambda: commit(True)),
    )
    start.grid(row=17, column=0, sticky="ew", padx=5, pady=8)
    actions = tk.Frame(box, bg=dark)
    actions.grid(row=17, column=1, sticky="ew", padx=5)
    save = ttk.Button(
        actions, text="Create only", command=protect(lambda: commit(False))
    )
    save.pack(side="left", expand=True, fill="x")
    ttk.Button(actions, text="Copy prompt", command=protect(copy)).pack(
        side="right", padx=(8, 0)
    )
    refresh()
    win.update_idletasks()
    width = max(720, box.winfo_reqwidth() + 26)
    win.geometry(
        f"{min(width, win.winfo_screenwidth() - 40)}x{min(box.winfo_reqheight() + 20, win.winfo_screenheight() - 105)}"
    )
    title.focus_set()
    win.mainloop()


if __name__ == "__main__":
    main()
