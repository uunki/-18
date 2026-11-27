import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path
import threading
import queue
from .api import fetch_catalog, ensure_portrait
from .models import Character
from .storage import load_custom_characters, save_custom_characters, save_game, load_game
from .game import Battle

ROOT = Path(__file__).resolve().parent.parent

class RPGApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chronicles of Teyvat — RPG")
        self.root.geometry("1050x720")
        self.root.minsize(850, 600)
        self.characters = []
        self.custom = load_custom_characters()
        self.battle = None
        self.selected = None
        self.image_refs = []
        self.queue = queue.Queue()
        self._style()
        self._build()
        self._load_local_catalog()
        self.root.after(150, self._poll_queue)

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#171923")
        style.configure("TLabel", background="#171923", foreground="#edf0f7", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"), foreground="#f4d58d")
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("Treeview", rowheight=28, background="#252938", fieldbackground="#252938", foreground="#f1f1f1")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def _build(self):
        self.root.configure(bg="#171923")
        header = ttk.Frame(self.root, padding=14)
        header.pack(fill="x")
        ttk.Label(header, text="CHRONICLES OF TEYVAT", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="Turn-based RPG • Python project").pack(side="right")
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.catalog_tab = ttk.Frame(self.tabs, padding=12)
        self.game_tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.catalog_tab, text="Character catalog")
        self.tabs.add(self.game_tab, text="Adventure")
        self._build_catalog()
        self._build_game()

    def _build_catalog(self):
        bar = ttk.Frame(self.catalog_tab)
        bar.pack(fill="x", pady=(0, 10))
        ttk.Button(bar, text="Refresh API catalog", command=self.refresh_catalog).pack(side="left")
        ttk.Button(bar, text="Create character", command=self.create_character).pack(side="left", padx=8)
        self.catalog_status = ttk.Label(bar, text="Loading local data...")
        self.catalog_status.pack(side="right")
        body = ttk.Frame(self.catalog_tab)
        body.pack(fill="both", expand=True)
        self.cards_canvas = tk.Canvas(body, bg="#171923", highlightthickness=0)
        self.cards_scroll = ttk.Scrollbar(body, orient="vertical", command=self.cards_canvas.yview)
        self.cards_frame = tk.Frame(self.cards_canvas, bg="#171923")
        self.cards_window = self.cards_canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.cards_frame.bind("<Configure>", lambda _e: self.cards_canvas.configure(
            scrollregion=self.cards_canvas.bbox("all")))
        self.cards_canvas.bind("<Configure>", lambda e: self.cards_canvas.itemconfigure(
            self.cards_window, width=e.width))
        self.cards_canvas.configure(yscrollcommand=self.cards_scroll.set)
        self.cards_canvas.pack(side="left", fill="both", expand=True)
        self.cards_scroll.pack(side="right", fill="y")
        self.details = tk.Text(self.catalog_tab, height=5, bg="#252938", fg="#f1f1f1", insertbackground="white",
                               relief="flat", wrap="word", font=("Segoe UI", 10))
        self.details.pack(fill="x", pady=(10, 0))
        self.details.insert("1.0", "Select a character to view details. Portraits are cached in data/portraits.")
        self.details.configure(state="disabled")

    def _build_game(self):
        top = ttk.Frame(self.game_tab)
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text="Your character:").pack(side="left")
        self.hero_var = tk.StringVar()
        self.hero_combo = ttk.Combobox(top, textvariable=self.hero_var, state="readonly", width=28)
        self.hero_combo.pack(side="left", padx=8)
        ttk.Label(top, text="Opponent:").pack(side="left", padx=(15, 0))
        self.enemy_var = tk.StringVar(value="Training Slime")
        self.enemy_combo = ttk.Combobox(top, textvariable=self.enemy_var, state="readonly",
                                       values=["Training Slime", "Abyss Scout", "Stone Guardian"], width=20)
        self.enemy_combo.pack(side="left", padx=8)
        ttk.Button(top, text="Start new battle", command=self.start_battle).pack(side="left", padx=8)
        ttk.Button(top, text="Load last save", command=self.load_last_save).pack(side="left")
        self.status = ttk.Label(self.game_tab, text="Choose a character and start an adventure.")
        self.status.pack(anchor="w", pady=5)
        self.log = tk.Text(self.game_tab, bg="#10131b", fg="#e9e9ef", insertbackground="white",
                           relief="flat", wrap="word", font=("Consolas", 10), height=20)
        self.log.pack(fill="both", expand=True, pady=8)
        controls = ttk.Frame(self.game_tab)
        controls.pack(fill="x")
        self.attack_btn = ttk.Button(controls, text="Attack", command=lambda: self.perform("attack"))
        self.defend_btn = ttk.Button(controls, text="Defend", command=lambda: self.perform("defend"))
        self.potion_btn = ttk.Button(controls, text="Use potion", command=lambda: self.perform("potion"))
        self.save_btn = ttk.Button(controls, text="Save game", command=self.save_current)
        for widget in (self.attack_btn, self.defend_btn, self.potion_btn, self.save_btn):
            widget.pack(side="left", padx=(0, 8))
        self._set_controls(False)

    def _load_local_catalog(self):
        # Custom characters remain available even when the API is offline.
        self._refresh_character_choices()
        self.catalog_status.configure(text=f"{len(self.custom)} custom character(s); refresh API to download roster")

    def refresh_catalog(self):
        self.catalog_status.configure(text="Downloading character data...")
        threading.Thread(target=self._fetch_worker, daemon=True).start()

    def _fetch_worker(self):
        chars, message = fetch_catalog()
        self.queue.put(("catalog", chars, message))

    def _poll_queue(self):
        try:
            while True:
                kind, chars, message = self.queue.get_nowait()
                if kind == "catalog":
                    self.characters = chars
                    self.catalog_status.configure(text=f"{len(chars)} API characters • {message}")
                    self._populate_tree()
                    self._refresh_character_choices()
        except queue.Empty:
            pass
        self.root.after(150, self._poll_queue)

    def _all_characters(self):
        return self.characters + self.custom

    def _populate_tree(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()
        for char in self._all_characters():
            card = tk.Frame(self.cards_frame, bg="#252938", padx=10, pady=8,
                            highlightbackground="#3b4255", highlightthickness=1)
            card.pack(fill="x", padx=5, pady=5)
            image_label = tk.Label(card, text="Portrait\\nnot loaded", width=15, height=6,
                                   bg="#1b2030", fg="#aeb7ca", justify="center")
            image_label.pack(side="left", padx=(0, 12))
            info = tk.Frame(card, bg="#252938")
            info.pack(side="left", fill="both", expand=True)
            tk.Label(info, text=char.name, bg="#252938", fg="#f4d58d",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w")
            source = "User-created" if char.custom else "Genshin API"
            meta = f'{char.element}  •  {char.weapon}  •  {char.nation}  •  {"★" * char.rarity}  •  {source}'
            tk.Label(info, text=meta, bg="#252938", fg="#e4e7ef",
                     font=("Segoe UI", 9), wraplength=650, justify="left").pack(anchor="w", pady=4)
            tk.Label(info, text=(char.description[:180] if char.description else "No additional description."),
                     bg="#252938", fg="#b8c0d4", wraplength=650, justify="left").pack(anchor="w")
            tk.Button(info, text="Load portrait / show details",
                      command=lambda c=char, img=image_label: self.show_card(c, img),
                      bg="#3b4662", fg="white", activebackground="#536487",
                      relief="flat", padx=9, pady=4).pack(anchor="w", pady=(7, 0))

    def show_card(self, char, image_label):
        self.selected = char
        portrait = ensure_portrait(char) if not char.custom else char.portrait
        details = (f"{char.name} | Element: {char.element} | Weapon: {char.weapon} | "
                   f"Nation: {char.nation} | Rarity: {char.rarity} stars\\n"
                   f"{char.description}\\nPortrait cache: {portrait or 'Not available'}")
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", details)
        self.details.configure(state="disabled")
        if portrait:
            try:
                from PIL import Image, ImageTk
                image = Image.open(portrait)
                image.thumbnail((105, 105))
                photo = ImageTk.PhotoImage(image)
                image_label.configure(image=photo, text="", width=105, height=105)
                image_label.image = photo
            except Exception:
                image_label.configure(text="Portrait saved\\n(Pillow needed\\nto preview)", image="")
        else:
            image_label.configure(text="Portrait\\nunavailable", image="")

    def _refresh_character_choices(self):
        names = [c.name for c in self._all_characters()]
        self.hero_combo["values"] = names
        if names and not self.hero_var.get():
            self.hero_var.set(names[0])

    def create_character(self):
        name = simpledialog.askstring("New character", "Character name:", parent=self.root)
        if not name or not name.strip():
            return
        element = simpledialog.askstring("New character", "Element (e.g. Pyro, Hydro):", parent=self.root) or "Unknown"
        weapon = simpledialog.askstring("New character", "Weapon:", parent=self.root) or "Unknown"
        nation = simpledialog.askstring("New character", "Nation:", parent=self.root) or "Custom"
        rarity = simpledialog.askinteger("New character", "Rarity (1–5):", parent=self.root, minvalue=1, maxvalue=5) or 4
        char = Character(id=f"custom-{len(self.custom)+1}", name=name.strip(), element=element.strip(),
                         weapon=weapon.strip(), nation=nation.strip(), rarity=rarity,
                         description="Character created by the player.", custom=True)
        self.custom.append(char)
        save_custom_characters(self.custom)
        self._populate_tree()
        self._refresh_character_choices()
        self.catalog_status.configure(text="Custom character saved locally")

    def start_battle(self):
        name = self.hero_var.get()
        hero = next((c for c in self._all_characters() if c.name == name), None)
        if not hero:
            messagebox.showwarning("Choose a character", "Load the API catalog or create a custom character first.")
            return
        enemy_name = self.enemy_var.get()
        enemy = None
        if enemy_name == "Abyss Scout":
            enemy = Character("enemy-scout", "Abyss Scout", rarity=4)
        elif enemy_name == "Stone Guardian":
            enemy = Character("enemy-guardian", "Stone Guardian", rarity=5)
        self.battle = Battle(hero, enemy)
        self._render_battle("A new battle has started.")
        self.tabs.select(self.game_tab)

    def perform(self, action):
        if not self.battle:
            return
        message = self.battle.act(action)
        self._render_battle(message)

    def _render_battle(self, message=""):
        if not self.battle:
            return
        s = self.battle.snapshot()
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", "\n".join(s["history"][-60:]))
        self.log.configure(state="disabled")
        self.status.configure(text=(f'{s["hero_name"]}: {s["hero_hp"]}/{s["hero_max_hp"]} HP   |   '
                                    f'{s["enemy_name"]}: {s["enemy_hp"]}/{s["enemy_max_hp"]} HP   |   '
                                    f'Potions: {s["potions"]}   |   Turn: {s["turn"]}'))
        self._set_controls(not s["finished"])
        if s["finished"]:
            messagebox.showinfo("Battle finished", f'Battle result: {s["result"]}')

    def _set_controls(self, enabled):
        state = "normal" if enabled else "disabled"
        for widget in (self.attack_btn, self.defend_btn, self.potion_btn, self.save_btn):
            widget.configure(state=state)

    def save_current(self):
        if not self.battle:
            return
        save_game(self.battle.snapshot())
        self.status.configure(text=self.status.cget("text") + "   •   Saved")
        messagebox.showinfo("Save", "Game state saved to data/last_save.json")

    def load_last_save(self):
        state = load_game()
        if not state:
            messagebox.showwarning("Load save", "No saved game was found.")
            return
        hero = next((c for c in self._all_characters() if c.name == state.get("hero_name")), None)
        if not hero:
            messagebox.showwarning("Load save", "The saved character is not in the current catalog.")
            return
        enemy = Character("saved-enemy", state.get("enemy_name", "Opponent"), rarity=4)
        self.battle = Battle(hero, enemy, state=state)
        self._render_battle("Saved battle loaded.")
        self.tabs.select(self.game_tab)

def run():
    root = tk.Tk()
    RPGApp(root)
    root.mainloop()
