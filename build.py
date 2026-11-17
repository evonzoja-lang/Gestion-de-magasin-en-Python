# build.py — Compile Gestion Magasin PRO en .exe + prépare dist_final pour Inno Setup
# Usage :  python build.py          -> ouvre la fenêtre (comme le générateur de licence)
#          python build.py --cli     -> mode console, sans fenêtre
# Résultat : dossier dist_final/  ->  puis setup.iss avec Inno Setup -> Compile
import warnings
warnings.filterwarnings('ignore', category=SyntaxWarning)  # ignore le SyntaxWarning de mysql-connector (lib externe, pas ton code)
import os, shutil, sys, time, threading, subprocess

# Liste EXACTE des fichiers utilisés par main.py / login.py aujourd'hui
# (le backup est DANS main.py, pas de fichier backup séparé)
files = [
    "login.py",
    "main.py",
    "produits.py",
    "categories.py",
    "fournisseur.py",      # singulier, comme dans main.py
    "achats.py",
    "detail_achats.py",
    "ventes.py",
    "detail_ventes.py",
    "benefices.py",
    "rapports.py",
    "utilisateurs.py",
    "depenses.py",
    "dettes.py",
    "capital.py",
    "licence.py",          # INDISPENSABLE : login.py fait "import licence"
    "protection.py",
    "database.py",         # ignoré si absent
    "fix_db.py",           # ignoré si absent
]

# Images du login, embarquées DANS login.exe (pas de fichiers séparés à livrer)
IMAGES_LOGIN = [
    "fond_magasin.png",     # panneau gauche
    "fond_clair.png",       # côté formulaire
    "fond_activation.png",  # fenêtre d'activation
]

ICON_NAME = "login.ico"
BASE = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(BASE, ICON_NAME)
SEP = ";" if os.name == 'nt' else ":"   # ; sur Windows, : sur Linux/Mac
DIST_FINAL = os.path.join(BASE, "dist_final")

def compiler_un_fichier(py_file, log):
    """Compile UN .py en .exe. Retourne True si OK."""
    import PyInstaller.__main__
    exe_name = py_file.replace(".py", "")
    spec = f"{exe_name}.spec"
    if os.path.exists(spec):
        os.remove(spec)
    args = [
        py_file,
        '--onefile',
        '--windowed',
        f'--name={exe_name}',
        '--hidden-import=sqlite3',
        '--hidden-import=PIL',
        '--hidden-import=PIL.Image',
        '--clean',
        '--noconfirm',
        '--log-level=ERROR',  # ERROR au lieu de WARN : cache les WARNING 'Hidden import not found'
        # Modules que ton app n'utilise PAS (tu utilises sqlite3, pas MySQL/PostgreSQL) :
        '--exclude-module=mysql',
        '--exclude-module=mysql.connector',
        '--exclude-module=psycopg2',
        '--exclude-module=pysqlite2',
        '--exclude-module=pyodbc',
    ]
    if os.path.exists(ICON_PATH):
        args.append(f'--icon={ICON_PATH}')
        args.append(f'--add-data={ICON_PATH}{SEP}.')
    if os.path.exists(os.path.join(BASE, "icon.png")):
        args.append(f'--add-data=icon.png{SEP}.')
    # Images du login : UNIQUEMENT pour login.exe (les autres exe n'en ont pas besoin,
    # les mettre partout dupliquerait les images dans chaque exe pour rien)
    if py_file == "login.py":
        for img in IMAGES_LOGIN:
            chemin_img = os.path.join(BASE, img)
            if os.path.exists(chemin_img):
                args.append(f'--add-data={chemin_img}{SEP}.')
            else:
                log(f"  ⚠ Image manquante : {img} (le login tombera sur les couleurs unies)")
    try:
        PyInstaller.__main__.run(args)
    except SystemExit:
        pass  # PyInstaller termine par SystemExit, c'est normal
    except Exception as e:
        log(f"  ❌ Erreur compilation {py_file} : {e}")
        return False
    src = os.path.join(BASE, "dist", f"{exe_name}.exe")
    dst = os.path.join(DIST_FINAL, f"{exe_name}.exe")
    if os.path.exists(src):
        shutil.copy2(src, dst)
        log(f"  ✅ {exe_name}.exe ({os.path.getsize(dst)/(1024*1024):.1f} MB)")
        return True
    log(f"  ❌ ERREUR : {src} non trouvé")
    return False

def run_build(log, on_progress=None):
    """Toute la compilation. log(msg) affiche, on_progress(i, total, nom) avance la barre."""
    for d in ["build", "dist", "dist_final"]:
        p = os.path.join(BASE, d)
        if os.path.exists(p):
            shutil.rmtree(p)
            log(f"Supprime {d}/")
    os.makedirs(DIST_FINAL, exist_ok=True)
    if os.path.exists(ICON_PATH):
        log(f"Icône trouvée : {ICON_NAME}")
    else:
        log(f"{ICON_NAME} introuvable — compilation sans icône")

    presents = [f for f in files if os.path.exists(os.path.join(BASE, f))]
    total = len(presents)
    log(f"\n=== COMPILATION : {total} fichiers ===\n")
    ok = 0
    for i, py_file in enumerate(files, 1):
        if not os.path.exists(os.path.join(BASE, py_file)):
            log(f"{py_file} introuvable, ignoré")
            continue
        log(f"[{i}/{len(files)}] {py_file} -> {py_file.replace('.py', '')}.exe")
        if on_progress:
            on_progress(i, len(files), py_file)
        if compiler_un_fichier(py_file, log):
            ok += 1
        if os.path.exists(os.path.join(BASE, "build")):
            shutil.rmtree(os.path.join(BASE, "build"))
        time.sleep(0.3)

    # Base vide : on NE copie PAS une base avec des données client
    vide = os.path.join(BASE, "gestion_benefices_vide.db")
    if os.path.exists(vide):
        shutil.copy2(vide, os.path.join(DIST_FINAL, "gestion_benefices.db"))
        log("\nBase vide copiée")
    else:
        log("\nPas de base vide — la base sera créée au 1er lancement")
    if os.path.exists(ICON_PATH):
        shutil.copy2(ICON_PATH, os.path.join(DIST_FINAL, ICON_NAME))
    if os.path.exists(os.path.join(BASE, "icon.png")):
        shutil.copy2(os.path.join(BASE, "icon.png"), os.path.join(DIST_FINAL, "icon.png"))
    for d in ["build", "dist"]:
        p = os.path.join(BASE, d)
        if os.path.exists(p):
            shutil.rmtree(p)
    for f in files:
        spec = os.path.join(BASE, f.replace(".py", ".spec"))
        if os.path.exists(spec):
            os.remove(spec)

    log("\n" + "=" * 50)
    log(f"TERMINÉ !  {ok}/{total} .exe compilés")
    log("=" * 50)
    log(f"\nDossier final : {DIST_FINAL}")
    for item in sorted(os.listdir(DIST_FINAL)):
        path = os.path.join(DIST_FINAL, item)
        if os.path.isfile(path):
            log(f"  - {item} ({os.path.getsize(path)/(1024*1024):.1f} MB)")
    log("\n>>> Étape suivante : ouvre setup.iss avec Inno Setup -> Compile (F9) <<<")
    return ok, total

# ================= MODE CONSOLE (python build.py --cli) =================
if "--cli" in sys.argv:
    run_build(print)
    sys.exit(0)

# ================= FENÊTRE (comme le générateur de licence) =================
import tkinter as tk
from tkinter import ttk, messagebox

VIVID = {
    "blue": "#2563EB", "blue_dark": "#1D4ED8",
    "emerald": "#10B981", "emerald_dark": "#059669",
    "amber": "#F59E0B", "amber_dark": "#D97706",
    "rose": "#F43F5E", "rose_dark": "#E11D48",
    "dark": "#1E1B4B", "card": "#FFFFFF",
    "border": "#CBD5E1", "bg_app": "#EEF2FF",
}

win = tk.Tk()
win.title("Build - Gestion Magasin PRO (Compiler en .exe)")
win.geometry("680x760")
win.configure(bg=VIVID["dark"])
win.resizable(True, True)  # agrandissable : si ton écran est petit, étire pour voir les boutons
win.update_idletasks()
w, h = 680, 760
win.geometry(f"{w}x{h}+{(win.winfo_screenwidth()//2)-(w//2)}+{(win.winfo_screenheight()//2)-(h//2)}")

tk.Frame(win, bg=VIVID["blue"], height=6).pack(fill="x")
tk.Label(win, text="🔨  BUILD — COMPILER EN .EXE", font=("Segoe UI Black", 17), bg=VIVID["dark"], fg=VIVID["blue"]).pack(pady=(18, 2))
tk.Label(win, text="Compile tous les .py en .exe, puis prépare dist_final/ pour Inno Setup.",
         font=("Segoe UI", 9), bg=VIVID["dark"], fg="#94A3B8").pack(pady=(0, 10))

# Liste des fichiers avec ✅ / ❌
tk.Label(win, text="Fichiers à compiler :", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w", padx=24, pady=(4, 2))
cadre_liste = tk.Frame(win, bg=VIVID["dark"], padx=24)
cadre_liste.pack(fill="x")
liste_txt = tk.Text(cadre_liste, height=6, font=("Consolas", 9), bg="#312E81", fg="#CBD5E1", bd=0, wrap="word")
liste_txt.pack(fill="x", ipady=4)
for f in files:
    etat = "✅" if os.path.exists(os.path.join(BASE, f)) else "❌ absent (ignoré)"
    liste_txt.insert("end", f"  {etat}  {f}\n")
# Images du login : visibles tout de suite, avant de lancer le build
liste_txt.insert("end", "\n  Images login (embarquées dans login.exe) :\n")
for img in IMAGES_LOGIN:
    etat_img = "✅" if os.path.exists(os.path.join(BASE, img)) else "❌ absente (couleurs unies)"
    liste_txt.insert("end", f"  {etat_img}  {img}\n")
liste_txt.config(state="disabled")

# Barre de progression
lbl_etape = tk.Label(win, text="Prêt.", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="white")
lbl_etape.pack(anchor="w", padx=24, pady=(12, 4))
style = ttk.Style()
style.theme_use("clam")
style.configure("Build.Horizontal.TProgressbar", troughcolor="#312E81", background=VIVID["emerald"], bordercolor=VIVID["dark"], thickness=18)
barre = ttk.Progressbar(win, style="Build.Horizontal.TProgressbar", maximum=100, length=600)
barre.pack(fill="x", padx=24)

# Journal
tk.Label(win, text="Journal :", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w", padx=24, pady=(12, 4))
txt_log = tk.Text(win, height=10, font=("Consolas", 9), bg="#EEF2FF", fg="#1E1B4B", bd=0,
                  highlightbackground="#CBD5E1", highlightthickness=1, wrap="word")
txt_log.pack(fill="both", expand=True, padx=24)

en_cours = {"val": False}

def log(msg):
    txt_log.insert("end", msg + "\n")
    txt_log.see("end")
    win.update_idletasks()

def on_progress(i, total, nom):
    barre["value"] = (i / max(1, total)) * 100
    lbl_etape.config(text=f"Compilation {i}/{total} : {nom}")
    win.update_idletasks()

def lancer_build():
    if en_cours["val"]:
        messagebox.showinfo("Build", "Une compilation est déjà en cours, attends.")
        return
    en_cours["val"] = True
    btn_build.config(state="disabled")
    txt_log.delete("1.0", "end")
    barre["value"] = 0
    lbl_etape.config(text="Compilation en cours... ne ferme pas la fenêtre.")
    def travail():
        try:
            ok, total = run_build(log, on_progress)
            barre["value"] = 100
            lbl_etape.config(text=f"✅ Terminé : {ok}/{total} .exe dans dist_final/")
            btn_setup.config(state="normal")
            btn_ouvrir.config(state="normal")
            messagebox.showinfo("Build terminé", f"{ok}/{total} .exe compilés.\n\nDossier : dist_final/\n\nÉtape suivante : setup.iss -> F9 dans Inno Setup.")
        except Exception as e:
            lbl_etape.config(text=f"❌ Erreur : {e}")
            messagebox.showerror("Erreur build", str(e))
        finally:
            en_cours["val"] = False
            btn_build.config(state="normal")
    threading.Thread(target=travail, daemon=True).start()

def ouvrir_dist_final():
    if not os.path.exists(DIST_FINAL):
        messagebox.showwarning("dist_final", "dist_final/ n'existe pas encore.\nLance d'abord la compilation.")
        return
    if os.name == 'nt':
        os.startfile(DIST_FINAL)
    else:
        subprocess.Popen(["xdg-open", DIST_FINAL])

def ouvrir_setup_iss():
    iss = os.path.join(BASE, "setup.iss")
    if not os.path.exists(iss):
        messagebox.showwarning("setup.iss", "setup.iss introuvable dans le dossier projet.\nTélécharge-le et mets-le à côté de build.py.")
        return
    if os.name == 'nt':
        os.startfile(iss)  # ouvre dans Inno Setup Compiler
    else:
        subprocess.Popen(["xdg-open", iss])

btn_build = tk.Button(win, text="🔨  Compiler tout en .exe", bg=VIVID["emerald"], fg="white",
                      font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=12, cursor="hand2", command=lancer_build)
btn_build.pack(fill="x", padx=24, pady=(12, 0))

ligne2 = tk.Frame(win, bg=VIVID["dark"])
ligne2.pack(fill="x", padx=24, pady=(8, 12))
btn_ouvrir = tk.Button(ligne2, text="📂  Ouvrir dist_final", bg=VIVID["blue"], fg="white",
                       font=("Segoe UI", 10, "bold"), bd=0, padx=12, pady=10, cursor="hand2", command=ouvrir_dist_final)
btn_ouvrir.pack(side="left", fill="x", expand=True, padx=(0, 6))
btn_setup = tk.Button(ligne2, text="📦  Ouvrir setup.iss", bg="#7C3AED", fg="white",
                      font=("Segoe UI", 10, "bold"), bd=0, padx=12, pady=10, cursor="hand2", command=ouvrir_setup_iss)
btn_setup.pack(side="left", fill="x", expand=True, padx=(6, 0))

win.update_idletasks()
win.geometry(f"{max(680, win.winfo_reqwidth())}x{max(760, win.winfo_reqheight())}")
win.mainloop()
