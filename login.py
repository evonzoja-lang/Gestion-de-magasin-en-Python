import tkinter as tk
from tkinter import messagebox
import sqlite3, hashlib, subprocess, sys, os
import math
import licence

# Création / mise à jour de la base à CHAQUE lancement : database.py crée
# les tables manquantes (depenses, dettes, restitutions_dettes, capital)
# sans jamais toucher aux tables existantes.
try:
    import database
except Exception as e:
    print("database.py non chargé :", e)

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(BASE_DIR, "session.txt")

# Palette "Nuit Royale" : indigo profond, violet et or (inchangée)
ROYAL = {
    "deep": "#16123A",
    "deep2": "#221D55",
    "indigo": "#1E1B4B",
    "violet": "#7C3AED",
    "violet_dark": "#6D28D9",
    "gold": "#FBBF24",
    "gold_dark": "#F59E0B",
    "emerald": "#10B981", "emerald_dark": "#059669",
    "amber": "#F59E0B",
    "rose": "#F43F5E", "rose_dark": "#E11D48",
    "lavender": "#C4B5FD",
    "muted": "#94A3B8",
    "card": "#FFFFFF",
    "bg_app": "#EEF2FF",
    "border": "#E2E8F0",
    "ink": "#1E1B4B",
    "ink_soft": "#64748B",
}

valide, msg_licence, jours_restants, id_machine = licence.verifier_licence()

# ==========================================
# IMAGES DE FOND (gardées en mémoire)
# ==========================================
IMG_GAUCHE = None
IMG_DROIT = None
IMG_ACTIVATION = None

def chemin_ressource(nom):
    # En .exe PyInstaller, les fichiers sont dans sys._MEIPASS ; sinon à côté du .py
    base = getattr(sys, "_MEIPASS", BASE_DIR)
    chemin = os.path.join(base, nom)
    if os.path.exists(chemin):
        return chemin
    return os.path.join(BASE_DIR, nom)

def charger_image(nom):
    try:
        return tk.PhotoImage(file=chemin_ressource(nom))
    except Exception as e:
        print(f"Image {nom} introuvable :", e)
        return None

# ==========================================
# DÉGRADÉS ET DESSIN
# ==========================================
def _hex_to_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))

def _rgb_to_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(v))) for v in rgb)

def _lerp(c1, c2, t):
    a, b = _hex_to_rgb(c1), _hex_to_rgb(c2)
    return _rgb_to_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))

def dessiner_degrade_vertical(canvas, x1, y1, x2, y2, c_haut, c_bas, pas=2):
    """Fond en dégradé vertical (secours si la photo est absente)."""
    h = max(1, y2 - y1)
    y = y1
    while y < y2:
        t = (y - y1) / h
        canvas.create_rectangle(x1, y, x2, min(y2, y + pas),
                                fill=_lerp(c_haut, c_bas, t), outline="")
        y += pas

def dessiner_rect_arrondi_degrade(canvas, x1, y1, x2, y2, rayon, c_haut, c_bas, tag=None):
    """Rectangle arrondi en dégradé, sans contour (épuré)."""
    h = max(1, y2 - y1)
    y = y1
    while y < y2:
        t = (y - y1) / h
        ym = y + 1
        if ym < y1 + rayon:
            dy = (y1 + rayon) - ym
            dx = rayon - math.sqrt(max(0, rayon * rayon - dy * dy))
        elif ym > y2 - rayon:
            dy = ym - (y2 - rayon)
            dx = rayon - math.sqrt(max(0, rayon * rayon - dy * dy))
        else:
            dx = 0
        canvas.create_rectangle(x1 + dx, y, x2 - dx, min(y2, y + 2),
                                fill=_lerp(c_haut, c_bas, t), outline="", tags=tag)
        y += 2

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    r = radius
    max_r = min(abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    r = max(2, min(r, max_r))
    points = [x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r,
              x2, y1+r, x2, y2-r, x2, y2-r, x2, y2, x2-r, y2, x2-r, y2,
              x1+r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y2-r, x1, y1+r, x1, y1+r, x1, y1]
    return canvas.create_polygon(points, **kwargs, smooth=True)

class RoundedEntry(tk.Frame):
    def __init__(self, parent, bg_parent="white", entry_bg="#F8FAFC",
                 border_color="#CBD5E1", focus_color="#7C3AED", radius=10, height=44,
                 font=("Segoe UI", 11), show="", **kwargs):
        super().__init__(parent, bg=bg_parent)
        self.border_color = border_color; self.focus_color = focus_color; self.entry_bg = entry_bg; self.radius = radius
        self.canvas = tk.Canvas(self, bg=bg_parent, height=height, highlightthickness=0, bd=0)
        self.canvas.pack(fill="x", expand=True)
        self.entry = tk.Entry(self.canvas, bg=entry_bg, fg="#1E1B4B", relief="flat", bd=0,
                              font=font, insertbackground=focus_color, show=show, **kwargs)
        self.rect_id = None
        self.canvas.bind("<Configure>", self._redraw)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
    def _redraw(self, event=None):
        w = self.canvas.winfo_width(); h = self.canvas.winfo_height()
        if w <= 1 or h <= 1: return
        self.canvas.delete("all")
        self.rect_id = draw_rounded_rect(self.canvas, 2, 2, w-3, h-3, radius=self.radius,
                                         fill=self.entry_bg, outline=self.border_color, width=1)
        self.canvas.create_window(14, h//2, window=self.entry, anchor="w", width=max(10, w-28))
    def _on_focus_in(self, e):
        if self.rect_id: self.canvas.itemconfig(self.rect_id, outline=self.focus_color, width=2)
    def _on_focus_out(self, e):
        if self.rect_id: self.canvas.itemconfig(self.rect_id, outline=self.border_color, width=1)
    def get(self): return self.entry.get()
    def delete(self, *a): self.entry.delete(*a)
    def insert(self, *a): self.entry.insert(*a)
    def config(self, **kw): self.entry.config(**kw)
    def cget(self, k): return self.entry.cget(k)
    def bind(self, *a, **kw): self.entry.bind(*a, **kw)
    def focus(self): self.entry.focus()

def bouton_reel(parent, texte, commande, bg, bg_survol, fg="white",
                police=("Segoe UI", 11, "bold"), hauteur=2):
    """VRAI bouton Tkinter : il reçoit toujours le clic,
    contrairement à une forme dessinée sur un canvas."""
    return tk.Button(parent, text=texte, command=commande,
                     bg=bg, fg=fg, activebackground=bg_survol, activeforeground=fg,
                     font=police, relief="flat", bd=0, cursor="hand2",
                     highlightthickness=0, height=hauteur)

# ==========================================
# ACTIVATION LICENCE
# ==========================================
def fenetre_activation(parent=None, mode_blocage=False):
    global IMG_ACTIVATION
    win = tk.Toplevel() if parent else tk.Tk()
    win.title("Activation Licence")
    win.geometry("620x560")
    win.configure(bg=ROYAL["deep"])
    win.resizable(False, False)
    # La fenêtre d'activation reste TOUJOURS devant la fenêtre principale :
    # sinon elle peut s'ouvrir cachée derrière et tout sembler bloqué.
    if parent is not None:
        win.transient(parent)
    win.lift()
    win.grab_set()
    win.focus_force()
    win.update_idletasks()
    w, h = 620, 560
    win.geometry(f"{w}x{h}+{(win.winfo_screenwidth()//2)-(w//2)}+{(win.winfo_screenheight()//2)-(h//2)}")

    # Fond photo boutique
    if IMG_ACTIVATION is None:
        IMG_ACTIVATION = charger_image("fond_activation.png")
    if IMG_ACTIVATION is not None:
        tk.Label(win, image=IMG_ACTIVATION, bd=0).place(x=0, y=0, relwidth=1, relheight=1)

    # Carte centrale, sans bordure (épurée)
    boite = tk.Frame(win, bg="#1E1B4B")
    boite.place(relx=0.5, rely=0.5, anchor="center", width=520, height=480)
    boite.pack_propagate(False)

    tk.Frame(boite, bg=ROYAL["gold"], height=4).pack(fill="x")
    tk.Label(boite, text="🔑  ACTIVATION LICENCE" if not mode_blocage else "🔑  LICENCE REQUISE",
             font=("Segoe UI Black", 17), bg="#1E1B4B", fg=ROYAL["gold"]).pack(pady=(16, 4))
    tk.Label(boite, text=msg_licence, font=("Segoe UI", 10), bg="#1E1B4B", fg=ROYAL["lavender"],
             justify="center", wraplength=460).pack(pady=2, padx=16)

    tk.Label(boite, text="ID de ce PC (N° de série) :", font=("Segoe UI", 9, "bold"), bg="#1E1B4B", fg="white").pack(anchor="w", padx=20, pady=(12, 4))
    txt_id = tk.Entry(boite, font=("Consolas", 11, "bold"), bg=ROYAL["deep2"], fg=ROYAL["gold"],
                      bd=0, justify="center", readonlybackground=ROYAL["deep2"],
                      highlightbackground=ROYAL["gold"], highlightthickness=1)
    txt_id.pack(fill="x", padx=20, ipady=8)
    txt_id.insert(0, id_machine); txt_id.config(state="readonly")

    def copier_id():
        win.clipboard_clear(); win.clipboard_append(id_machine)
        messagebox.showinfo("Copié", f"ID copié :\n{id_machine}")

    tk.Button(boite, text="📋  Copier l'ID", bg=ROYAL["deep2"], fg=ROYAL["gold"], bd=0, padx=15, pady=7,
              cursor="hand2", command=copier_id, font=("Segoe UI", 9, "bold"),
              activebackground=ROYAL["indigo"], activeforeground=ROYAL["gold"]).pack(pady=6)

    tk.Label(boite, text="Clé de licence :", font=("Segoe UI", 9, "bold"), bg="#1E1B4B", fg="white").pack(anchor="w", padx=20, pady=(4, 4))
    txt_cle = tk.Text(boite, height=3, font=("Consolas", 10), bg="#FFFFFF", fg=ROYAL["ink"],
                      bd=0, highlightbackground=ROYAL["gold"], highlightthickness=1, wrap="word")
    txt_cle.pack(fill="x", padx=20, ipady=4)
    txt_cle.focus()

    def activer():
        cle = txt_cle.get("1.0", "end").strip()
        if not cle:
            messagebox.showwarning("Clé", "Entre une clé de licence.")
            return
        ok, msg = licence.activer_licence(cle)
        if ok:
            messagebox.showinfo("Succès", msg + "\n\nRedémarrage...")
            try: win.destroy()
            except: pass
            if parent:
                try:
                    if parent.winfo_exists(): parent.destroy()
                except: pass
            try:
                login_exe = os.path.join(BASE_DIR, "login.exe")
                if os.path.exists(login_exe):
                    subprocess.Popen([login_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS if os.name == 'nt' else 0)
                else:
                    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
            except: pass
            sys.exit(0)
        else:
            messagebox.showerror("Erreur", msg)

    bouton_reel(boite, "✅  Activer", activer, ROYAL["emerald"], ROYAL["emerald_dark"]).pack(fill="x", padx=20, pady=10)
    if not mode_blocage:
        tk.Button(boite, text="Continuer en essai →", bg=ROYAL["deep2"], fg=ROYAL["lavender"], font=("Segoe UI", 9),
                  bd=0, padx=15, pady=8, cursor="hand2", command=win.destroy,
                  activebackground=ROYAL["indigo"], activeforeground="white").pack()
    else:
        tk.Button(boite, text="Quitter", bg=ROYAL["rose"], fg="white", font=("Segoe UI", 9, "bold"),
                  bd=0, padx=15, pady=8, cursor="hand2", command=lambda: sys.exit(0)).pack()
        win.protocol("WM_DELETE_WINDOW", lambda: sys.exit(0))
        win.mainloop(); sys.exit(0)
    win.wait_window()

if not valide:
    fenetre_activation(mode_blocage=True)

def verify_password(stored, password):
    try:
        salt, hashed = stored.split("$")
        return hashlib.sha256((salt + password).encode()).hexdigest() == hashed
    except:
        return False

# ==========================================
# CONNEXION
# ==========================================
fenetre = tk.Tk()
fenetre.title("Connexion - Gestion Magasin PRO")
fenetre.geometry("1040x640")
fenetre.configure(bg=ROYAL["bg_app"])
fenetre.resizable(False, False)
fenetre.update_idletasks()
w, h = 1040, 640
fenetre.geometry(f"{w}x{h}+{(fenetre.winfo_screenwidth()//2)-(w//2)}+{(fenetre.winfo_screenheight()//2)-(h//2)}")

# Images de fond (après création de la fenêtre, sinon PhotoImage échoue)
IMG_GAUCHE = charger_image("fond_magasin.png")
IMG_DROIT = charger_image("fond_clair.png")

def on_close():
    try: fenetre.destroy()
    except: pass
    sys.exit(0)
fenetre.protocol("WM_DELETE_WINDOW", on_close)

tk.Frame(fenetre, bg=ROYAL["gold"], height=4).pack(side="top", fill="x")

# ---------- GAUCHE : panneau photo ----------
left_canvas = tk.Canvas(fenetre, width=420, bg=ROYAL["deep"], highlightthickness=0, bd=0)
left_canvas.pack(side="left", fill="y")

lic_texte_id = None
lic_accent_id = None

def dessiner_gauche():
    global lic_texte_id, lic_accent_id
    W = left_canvas.winfo_width() or 420
    H = left_canvas.winfo_height() or 636
    left_canvas.delete("all")
    # Fond photo boutique (ou dégradé si la photo est absente)
    if IMG_GAUCHE is not None:
        left_canvas.create_image(0, 0, anchor="nw", image=IMG_GAUCHE)
    else:
        dessiner_degrade_vertical(left_canvas, 0, 0, W, H, "#16123A", "#2E1065")
    # Badge (sans contour)
    dessiner_rect_arrondi_degrade(left_canvas, 36, 36, 196, 62, 13, ROYAL["gold"], ROYAL["gold_dark"])
    left_canvas.create_text(116, 49, text="✨  ÉDITION PRO", fill=ROYAL["deep"], font=("Segoe UI", 9, "bold"))
    # Titre avec ombre portée
    left_canvas.create_text(38, 94, text="GESTION DE", anchor="w", fill="#0B0930", font=("Segoe UI Black", 30))
    left_canvas.create_text(36, 92, text="GESTION DE", anchor="w", fill="white", font=("Segoe UI Black", 30))
    left_canvas.create_text(38, 132, text="MAGASIN", anchor="w", fill="#7A4D00", font=("Segoe UI Black", 34))
    left_canvas.create_text(36, 130, text="MAGASIN", anchor="w", fill=ROYAL["gold"], font=("Segoe UI Black", 34))
    # Filet doré sous le titre
    left_canvas.create_line(36, 176, 146, 176, fill=ROYAL["gold"], width=3, capstyle="round")
    left_canvas.create_oval(154, 173, 160, 179, fill=ROYAL["gold"], outline="")
    # Sous-titre
    left_canvas.create_text(36, 192, text="Stock, ventes et bénéfices\ngérés en toute simplicité.",
                             anchor="nw", fill=ROYAL["lavender"], font=("Segoe UI", 11))
    # Cartes fonctionnalités (sans contour)
    for i, (emoji, titre, desc) in enumerate([
        ("📦", "Stock", "Suivez vos produits en temps réel"),
        ("🧾", "Ventes", "Encaissez et éditez vos ventes"),
        ("📈", "Bénéfices", "Visualisez vos gains chaque jour"),
    ]):
        y1 = 252 + i * 60
        y2 = y1 + 52
        dessiner_rect_arrondi_degrade(left_canvas, 36, y1, 384, y2, 12, "#241E5C", "#1D1848")
        left_canvas.create_text(60, (y1 + y2) / 2, text=emoji, font=("Segoe UI", 16))
        left_canvas.create_text(84, y1 + 18, text=titre, anchor="w", fill="white", font=("Segoe UI", 10, "bold"))
        left_canvas.create_text(84, y1 + 36, text=desc, anchor="w", fill=ROYAL["lavender"], font=("Segoe UI", 9))
    # Carte licence (sans contour, juste la barre de statut)
    couleur_lic = ROYAL["emerald"] if jours_restants > 5 else ROYAL["amber"] if jours_restants > 0 else ROYAL["rose"]
    dessiner_rect_arrondi_degrade(left_canvas, 36, 444, 384, 534, 12, "#241E5C", "#1D1848")
    lic_accent_id = left_canvas.create_line(44, 474, 44, 520, fill=couleur_lic, width=5, capstyle="round")
    left_canvas.create_text(58, 458, text="LICENCE", anchor="nw", fill=ROYAL["muted"], font=("Segoe UI", 8, "bold"))
    left_canvas.create_oval(56, 482, 66, 492, fill=couleur_lic, outline="")
    lic_texte_id = left_canvas.create_text(74, 470, text=msg_licence, anchor="nw", fill=couleur_lic,
                                            font=("Segoe UI", 9, "bold"), width=296)
    # Bouton Activer Licence : VRAI bouton intégré au canvas (il répond toujours au clic)
    btn_activer = bouton_reel(left_canvas, "🔑  Activer Licence", ouvrir_activation,
                              ROYAL["gold"], ROYAL["gold_dark"], fg=ROYAL["deep"])
    left_canvas.create_window(210, 572, window=btn_activer, width=348, height=48, anchor="center")
    # Copyright
    left_canvas.create_text(210, 616, text="© 2026 Gestion Magasin PRO", fill=ROYAL["muted"], font=("Segoe UI", 8))

def ouvrir_activation():
    global valide, msg_licence, jours_restants, id_machine
    fenetre_activation(parent=fenetre, mode_blocage=False)
    try:
        if not fenetre.winfo_exists(): return
        valide, msg_licence, jours_restants, id_machine = licence.verifier_licence()
        if lic_texte_id is not None:
            couleur = ROYAL["emerald"] if jours_restants > 5 else ROYAL["amber"] if jours_restants > 0 else ROYAL["rose"]
            left_canvas.itemconfig(lic_texte_id, text=msg_licence, fill=couleur)
            left_canvas.itemconfig(lic_accent_id, fill=couleur)
    except tk.TclError: pass
    except Exception as e: print(f"Erreur refresh licence : {e}")

# ---------- DROITE : formulaire ----------
right = tk.Frame(fenetre, bg=ROYAL["bg_app"])
right.pack(side="left", fill="both", expand=True)
if IMG_DROIT is not None:
    tk.Label(right, image=IMG_DROIT, bd=0).place(x=0, y=0)

ombre = tk.Frame(right, bg="#E0E7FF")
ombre.place(relx=0.5, rely=0.5, x=4, y=5, anchor="center", width=476, height=546)
card = tk.Frame(right, bg=ROYAL["card"], highlightbackground="#C7D2FE", highlightthickness=1)
card.place(relx=0.5, rely=0.5, anchor="center", width=470, height=540)
card.pack_propagate(False)

tk.Frame(card, bg=ROYAL["violet"], height=4).pack(fill="x")

logo = tk.Canvas(card, width=64, height=64, bg="white", highlightthickness=0, bd=0)
logo.pack(pady=(24, 0))
logo.create_oval(2, 2, 62, 62, fill=ROYAL["violet"], outline="")
logo.create_oval(10, 8, 36, 34, fill="#8B5CF6", outline="")
logo.create_text(32, 34, text="🏪", font=("Segoe UI", 22))

tk.Label(card, text="Connexion", font=("Segoe UI", 24, "bold"), bg="white", fg=ROYAL["ink"]).pack(pady=(10, 2))
tk.Label(card, text="Entrez vos identifiants pour continuer.", font=("Segoe UI", 10), bg="white", fg=ROYAL["ink_soft"]).pack(pady=(0, 4))

def field(parent, label, is_pass=False):
    tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#475569").pack(anchor="w", padx=40, pady=(14, 6))
    wrap = tk.Frame(parent, bg="white"); wrap.pack(fill="x", padx=40)
    entry = RoundedEntry(wrap, bg_parent="white", show="•" if is_pass else ""); entry.pack(fill="x")
    if is_pass:
        def toggle():
            if entry.cget("show") == "":
                entry.config(show="•"); btn_eye.config(text="👁  Afficher")
            else:
                entry.config(show=""); btn_eye.config(text="🙈  Masquer")
        btn_eye = tk.Button(wrap, text="👁  Afficher", bg="white", fg=ROYAL["violet"],
                            bd=0, cursor="hand2", font=("Segoe UI", 8, "bold"), command=toggle, anchor="w",
                            activebackground="white")
        btn_eye.pack(anchor="w", pady=(4, 0))
    return entry

txtUser = field(card, "Nom d'utilisateur")
txtPass = field(card, "Mot de passe", True)
lbl_error = tk.Label(card, text="", font=("Segoe UI", 9, "bold"), bg="white", fg=ROYAL["rose"])
lbl_error.pack(pady=(12, 0))

def se_connecter(event=None):
    username = txtUser.get().strip(); password = txtPass.get().strip()
    if not username or not password:
        lbl_error.config(text="⚠  Remplis tous les champs"); return
    if not os.path.exists(DB_PATH):
        try: import database
        except:
            lbl_error.config(text="Base introuvable"); return
    try:
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT id, nom_complet, username, password, role, actif FROM utilisateurs WHERE username=?", (username,))
        row = cur.fetchone(); conn.close()
    except Exception as e:
        lbl_error.config(text=f"Erreur base : {e}"); return
    if not row:
        lbl_error.config(text="❌  Utilisateur introuvable"); return
    if row[5] == 0:
        lbl_error.config(text="❌  Compte désactivé"); return
    if not verify_password(row[3], password):
        lbl_error.config(text="❌  Mot de passe incorrect"); return
    with open(SESSION_PATH, "w", encoding="utf-8") as f:
        f.write(f"{row[0]}\n{row[1]}\n{row[2]}\n{row[4]}")
    try: fenetre.destroy()
    except: pass
    try:
        if getattr(sys, 'frozen', False):
            main_exe = os.path.join(BASE_DIR, "main.exe")
            if os.path.exists(main_exe):
                subprocess.Popen([main_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS if os.name == 'nt' else 0)
            else:
                subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "main.py")], cwd=BASE_DIR)
        else:
            subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "main.py")], cwd=BASE_DIR)
    except Exception as e:
        messagebox.showerror("Erreur", f"Impossible de lancer main :\n{e}")
    sys.exit(0)

bouton_reel(card, "→  Se connecter", se_connecter, "#5B21B6", "#4C1D95",
            police=("Segoe UI", 12, "bold")).pack(fill="x", padx=40, pady=(18, 0))

tk.Frame(card, bg="#E2E8F0", height=1).pack(fill="x", padx=40, pady=(10, 0))
tk.Label(card, text="🔒  Vos données restent sur ce PC  •  v2.0", font=("Segoe UI", 8),
         bg="white", fg=ROYAL["ink_soft"]).pack(side="bottom", pady=14)

fenetre.update_idletasks()
dessiner_gauche()
fenetre.bind("<Return>", se_connecter)
txtUser.focus()
fenetre.mainloop()
