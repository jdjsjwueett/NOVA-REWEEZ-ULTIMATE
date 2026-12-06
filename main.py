import json
import os
import queue
import shutil
import subprocess
import threading
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import minecraft_launcher_lib as mcl
except ImportError:
    mcl = None

APP_NAME = "NOVA REWEEZ"
BASE = Path(os.getenv("APPDATA", str(Path.home()))) / "NOVA-REWEEZ"
GAME = BASE / ".minecraft"
CONFIG = BASE / "settings.json"
LOADERS = ["Vanilla", "Fabric", "Forge", "NeoForge", "Quilt"]

def load_config():
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {"nickname": "Player", "ram": "4", "java": "", "profile": "Balanced"}

def save_config(data):
    BASE.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

class Launcher:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("940x650")
        self.root.minsize(820, 570)
        self.root.configure(bg="#101014")
        self.cfg = load_config()
        self.events = queue.Queue()
        self.versions = []
        self.fabric_versions = []
        self.installed_id = None
        self._style()
        self._build()
        self.root.after(150, self._poll)
        self.refresh_versions()

    def _style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", background="#17171d", foreground="#eeeeee", fieldbackground="#24242c")
        s.configure("TFrame", background="#17171d")
        s.configure("TLabel", background="#17171d", foreground="#eeeeee")
        s.configure("TButton", background="#30303a", foreground="#ffffff", padding=8)
        s.map("TButton", background=[("active", "#b21f35")])
        s.configure("TEntry", fieldbackground="#24242c", foreground="#ffffff")
        s.configure("TCombobox", fieldbackground="#24242c", foreground="#ffffff", arrowcolor="#ffffff")
        s.configure("TNotebook", background="#101014", borderwidth=0)
        s.configure("TNotebook.Tab", background="#25252d", foreground="#eeeeee", padding=(14, 8))
        s.map("TNotebook.Tab", background=[("selected", "#9d1c30")])

    def _build(self):
        header = tk.Frame(self.root, bg="#101014")
        header.pack(fill="x", padx=22, pady=(18, 8))
        tk.Label(header, text="♛ NOVA REWEEZ", bg="#101014", fg="#ed334d",
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(header, text="MINECRAFT JAVA LAUNCHER", bg="#101014", fg="#9b9ba5",
                 font=("Segoe UI", 9, "bold")).pack(side="right", pady=10)

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=8)
        self.play_tab = ttk.Frame(self.tabs, padding=18)
        self.versions_tab = ttk.Frame(self.tabs, padding=18)
        self.mods_tab = ttk.Frame(self.tabs, padding=18)
        self.packs_tab = ttk.Frame(self.tabs, padding=18)
        self.optim_tab = ttk.Frame(self.tabs, padding=18)
        self.settings_tab = ttk.Frame(self.tabs, padding=18)
        for tab, name in [(self.play_tab,"Играть"),(self.versions_tab,"Версии и загрузчики"),
                          (self.mods_tab,"Моды"),(self.packs_tab,"Ресурспаки"),
                          (self.optim_tab,"FPS / Оптимизация"),(self.settings_tab,"Настройки")]:
            self.tabs.add(tab, text=name)
        self._play_ui()
        self._versions_ui()
        self._file_ui(self.mods_tab, "mods", "JAR-моды")
        self._file_ui(self.packs_tab, "resourcepacks", "Ресурспаки")
        self._optimization_ui()
        self._settings_ui()
        self.status = tk.StringVar(value="Готов к работе")
        tk.Label(self.root, textvariable=self.status, anchor="w", bg="#0b0b0e", fg="#c7c7cf",
                 padx=18, pady=8).pack(fill="x", side="bottom")

    def _play_ui(self):
        ttk.Label(self.play_tab, text="Запуск Minecraft", font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(0,16))
        self.play_version = tk.StringVar()
        self.play_loader = tk.StringVar(value="Fabric")
        self.nickname = tk.StringVar(value=self.cfg.get("nickname","Player"))
        self.play_ram = tk.StringVar(value=self.cfg.get("ram","4"))
        row = ttk.Frame(self.play_tab); row.pack(fill="x", pady=7)
        ttk.Label(row, text="Версия игры").pack(side="left")
        self.version_box = ttk.Combobox(row, textvariable=self.play_version, width=22, state="readonly")
        self.version_box.pack(side="left", padx=10)
        ttk.Label(row, text="Загрузчик").pack(side="left", padx=(18,0))
        self.loader_box = ttk.Combobox(row, textvariable=self.play_loader, values=LOADERS, width=16, state="readonly")
        self.loader_box.pack(side="left", padx=10)
        ttk.Label(self.play_tab, text="Ник (офлайн-режим)").pack(anchor="w", pady=(18,4))
        ttk.Entry(self.play_tab, textvariable=self.nickname, width=34).pack(anchor="w")
        ttk.Label(self.play_tab, text="Оперативная память (ГБ)").pack(anchor="w", pady=(14,4))
        ttk.Combobox(self.play_tab, textvariable=self.play_ram, values=["2","3","4","5","6","8","10","12"], width=12, state="readonly").pack(anchor="w")
        ttk.Button(self.play_tab, text="▶  УСТАНОВИТЬ И ЗАПУСТИТЬ", command=self.install_and_launch).pack(anchor="w", pady=24)
        ttk.Label(self.play_tab, text="Игровые файлы скачиваются автоматически при первой установке.\n"
                  "Для запуска требуется Java подходящей версии и интернет.", foreground="#b7b7c0").pack(anchor="w")

    def _versions_ui(self):
        ttk.Label(self.versions_tab, text="Каталог версий", font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0,12))
        ttk.Label(self.versions_tab, text="Список версий Minecraft, поддерживаемых выбранным загрузчиком.").pack(anchor="w")
        row = ttk.Frame(self.versions_tab); row.pack(fill="x", pady=12)
        self.catalog_loader = tk.StringVar(value="Fabric")
        ttk.Label(row, text="Загрузчик:").pack(side="left")
        cb = ttk.Combobox(row, textvariable=self.catalog_loader, values=LOADERS, state="readonly", width=16)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_versions())
        ttk.Button(row, text="Обновить список", command=self.refresh_versions).pack(side="left", padx=8)
        self.catalog = tk.Listbox(self.versions_tab, bg="#202028", fg="white", selectbackground="#9d1c30",
                                  relief="flat", height=17)
        self.catalog.pack(fill="both", expand=True, pady=6)
        ttk.Button(self.versions_tab, text="Выбрать версию для запуска", command=self.select_catalog_version).pack(anchor="w", pady=8)

    def _file_ui(self, tab, folder, title):
        ttk.Label(tab, text=title, font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0,12))
        box = tk.Listbox(tab, bg="#202028", fg="white", selectbackground="#9d1c30", relief="flat")
        box.pack(fill="both", expand=True, pady=8)
        setattr(self, folder+"_list", box)
        row = ttk.Frame(tab); row.pack(fill="x", pady=6)
        ttk.Button(row, text="Добавить файл", command=lambda: self.add_file(folder)).pack(side="left")
        ttk.Button(row, text="Удалить выбранное", command=lambda: self.remove_file(folder)).pack(side="left", padx=8)
        ttk.Button(row, text="Обновить", command=lambda: self.refresh_files(folder)).pack(side="left")
        self.refresh_files(folder)

    def _optimization_ui(self):
        ttk.Label(self.optim_tab, text="Профили производительности", font=("Segoe UI",18,"bold")).pack(anchor="w",pady=(0,12))
        self.profile = tk.StringVar(value=self.cfg.get("profile","Balanced"))
        for value, desc in [("Potato","Минимум графических эффектов"),("Balanced","Баланс качества и производительности"),
                            ("Quality","Более высокая графика")]:
            row=ttk.Frame(self.optim_tab); row.pack(anchor="w",fill="x",pady=8)
            ttk.Radiobutton(row,text=value,variable=self.profile,value=value).pack(side="left")
            ttk.Label(row,text=desc,foreground="#b7b7c0").pack(side="left",padx=12)
        ttk.Button(self.optim_tab,text="Применить профиль к options.txt",command=self.apply_profile).pack(anchor="w",pady=20)
        ttk.Label(self.optim_tab,text="Профили меняют стандартные графические настройки Minecraft. "
                  "Они не гарантируют одинаковый прирост FPS на каждом ПК.").pack(anchor="w")

    def _settings_ui(self):
        ttk.Label(self.settings_tab,text="Настройки лаунчера",font=("Segoe UI",18,"bold")).pack(anchor="w",pady=(0,12))
        self.java = tk.StringVar(value=self.cfg.get("java",""))
        ttk.Label(self.settings_tab,text="Путь к Java (оставь пустым для Java из PATH)").pack(anchor="w")
        row=ttk.Frame(self.settings_tab); row.pack(fill="x",pady=8)
        ttk.Entry(row,textvariable=self.java).pack(side="left",fill="x",expand=True)
        ttk.Button(row,text="Обзор",command=self.choose_java).pack(side="left",padx=8)
        ttk.Button(self.settings_tab,text="Сохранить настройки",command=self.save_settings).pack(anchor="w",pady=14)
        ttk.Label(self.settings_tab,text=f"Папка игры: {GAME}",foreground="#b7b7c0").pack(anchor="w",pady=8)
        ttk.Label(self.settings_tab,text="Авторизация Microsoft не реализована в этой сборке. "
                  "Офлайн-ник работает только на серверах, разрешающих offline-mode.").pack(anchor="w",pady=8)

    def say(self, text):
        self.events.put(("status", text))

    def work(self, fn):
        def run():
            try: fn()
            except Exception as e: self.events.put(("error", str(e)))
        threading.Thread(target=run, daemon=True).start()

    def _poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind=="status": self.status.set(value)
                elif kind=="error":
                    self.status.set("Ошибка")
                    messagebox.showerror(APP_NAME, value)
                elif kind=="versions":
                    self.versions=value
                    self.catalog.delete(0,tk.END)
                    for v in value: self.catalog.insert(tk.END,v)
                    if value:
                        self.version_box["values"]=value
                        if self.play_version.get() not in value: self.play_version.set(value[0])
                    self.status.set(f"Загружено версий: {len(value)}")
                elif kind=="loaders":
                    self.fabric_versions=value
        except queue.Empty: pass
        self.root.after(150,self._poll)

    def refresh_versions(self):
        if not mcl:
            messagebox.showerror(APP_NAME,"Установи зависимости из requirements.txt")
            return
        loader=self.catalog_loader.get()
        def task():
            self.say("Получаем каталог версий...")
            if loader=="Vanilla":
                versions=[v["id"] for v in mcl.utils.get_version_list() if v.get("type") in ("release","snapshot")]
            else:
                mod=mcl.mod_loader.get_mod_loader(loader.lower())
                versions=mod.get_minecraft_versions(False)
            self.events.put(("versions",versions))
        self.work(task)

    def select_catalog_version(self):
        sel=self.catalog.curselection()
        if not sel: return
        v=self.catalog.get(sel[0])
        self.play_version.set(v)
        self.play_loader.set(self.catalog_loader.get())
        self.tabs.select(self.play_tab)

    def install_and_launch(self):
        version=self.play_version.get().strip()
        loader=self.play_loader.get()
        nick=self.nickname.get().strip()
        if not version:
            messagebox.showwarning(APP_NAME,"Сначала выбери версию Minecraft.")
            return
        if not nick or len(nick)>16 or not nick.replace("_","").isalnum():
            messagebox.showwarning(APP_NAME,"Ник должен содержать 1–16 латинских букв, цифр или _.")
            return
        if mcl is None:
            messagebox.showerror(APP_NAME,"Не установлена библиотека minecraft-launcher-lib.")
            return
        ram=self.play_ram.get()
        self.cfg.update({"nickname":nick,"ram":ram,"java":self.java.get(),"profile":self.profile.get()})
        save_config(self.cfg)
        def task():
            GAME.mkdir(parents=True,exist_ok=True)
            self.say(f"Устанавливаем Minecraft {version}...")
            callback={"setStatus":lambda s:self.say(str(s)),
                      "setProgress":lambda p:self.say(f"Загрузка: {p}%"),
                      "setMax":lambda m:None}
            java=self.java.get().strip() or None
            if loader=="Vanilla":
                mcl.install.install_minecraft_version(version,str(GAME),callback=callback)
                launch_id=version
            else:
                mod=mcl.mod_loader.get_mod_loader(loader.lower())
                if not mod.is_minecraft_version_supported(version):
                    raise RuntimeError(f"{loader} не поддерживает Minecraft {version}.")
                loader_versions=mod.get_loader_versions(version,False)
                if not loader_versions:
                    raise RuntimeError("Для этой версии не найден загрузчик.")
                loader_version=loader_versions[0]
                self.say(f"Устанавливаем {loader} {loader_version}...")
                launch_id=mod.install(version,str(GAME),loader_version=loader_version,callback=callback,java=java)
            options={"username":nick,"uuid":str(uuid.uuid4()),"token":"",
                     "gameDirectory":str(GAME),"jvmArguments":[f"-Xmx{ram}G",f"-Xms1G"]}
            if java: options["executablePath"]=java
            self.say("Запускаем игру...")
            command=mcl.command.get_minecraft_command(launch_id,str(GAME),options)
            subprocess.Popen(command,cwd=str(GAME))
            self.say(f"Запущено: {launch_id}")
        self.work(task)

    def refresh_files(self, folder):
        path=GAME/folder; path.mkdir(parents=True,exist_ok=True)
        box=getattr(self,folder+"_list"); box.delete(0,tk.END)
        for p in sorted(path.iterdir()):
            if p.is_file(): box.insert(tk.END,p.name)

    def add_file(self, folder):
        file=filedialog.askopenfilename(title="Выбери файл")
        if not file: return
        src=Path(file); dest=GAME/folder/src.name
        try:
            shutil.copy2(src,dest); self.refresh_files(folder)
            self.status.set(f"Добавлено: {src.name}")
        except Exception as e: messagebox.showerror(APP_NAME,str(e))

    def remove_file(self, folder):
        box=getattr(self,folder+"_list"); sel=box.curselection()
        if not sel: return
        name=box.get(sel[0])
        try:
            (GAME/folder/name).unlink(); self.refresh_files(folder)
        except Exception as e: messagebox.showerror(APP_NAME,str(e))

    def apply_profile(self):
        profile=self.profile.get()
        options=GAME/"options.txt"
        GAME.mkdir(parents=True,exist_ok=True)
        values={"graphics":"0","renderDistance":"4","simulationDistance":"4","entityDistanceScaling":"0.5",
                "particles":"2","clouds":"false","mipmapLevels":"0","biomeBlendRadius":"0","maxFps":"120"}
        if profile=="Balanced":
            values.update({"graphics":"1","renderDistance":"8","simulationDistance":"6","entityDistanceScaling":"0.75",
                           "particles":"1","clouds":"fast","mipmapLevels":"2","biomeBlendRadius":"2","maxFps":"144"})
        elif profile=="Quality":
            values.update({"graphics":"2","renderDistance":"16","simulationDistance":"10","entityDistanceScaling":"1.0",
                           "particles":"0","clouds":"true","mipmapLevels":"4","biomeBlendRadius":"5","maxFps":"240"})
        current={}
        if options.exists():
            for line in options.read_text(encoding="utf-8",errors="ignore").splitlines():
                if ":" in line:
                    k,v=line.split(":",1); current[k]=v
        current.update(values)
        options.write_text("\n".join(f"{k}:{v}" for k,v in current.items())+"\n",encoding="utf-8")
        self.cfg["profile"]=profile; save_config(self.cfg)
        messagebox.showinfo(APP_NAME,"Профиль применён. Перезапусти Minecraft, чтобы настройки вступили в силу.")

    def choose_java(self):
        p=filedialog.askopenfilename(title="Выбери javaw.exe или java.exe",filetypes=[("Java","java.exe javaw.exe"),("Все файлы","*.*")])
        if p: self.java.set(p)

    def save_settings(self):
        self.cfg.update({"nickname":self.nickname.get(),"ram":self.play_ram.get(),"java":self.java.get(),"profile":self.profile.get()})
        save_config(self.cfg)
        self.status.set("Настройки сохранены")

if __name__=="__main__":
    if mcl is None:
        print("Install requirements: pip install -r requirements.txt")
    root=tk.Tk()
    app=Launcher(root)
    root.mainloop()
