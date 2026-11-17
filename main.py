import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess, sys, os, sqlite3, json, shutil, glob
from datetime import datetime, timedelta

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(BASE_DIR, "session.txt")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")

def retour_login_et_quitte():
    try:
        login_exe = os.path.join(BASE_DIR, "login.exe")
        if os.path.exists(login_exe):
            if os.name == 'nt':
                subprocess.Popen([login_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
            else:
                subprocess.Popen([login_exe], cwd=BASE_DIR)
        else:
            subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
    except: pass
    os._exit(0)

try:
    import licence
    valide, msg_lic, jours, mid = licence.verifier_licence()
    if not valide: retour_login_et_quitte()
except ImportError: pass
if not os.path.exists(SESSION_PATH): retour_login_et_quitte()
try:
    with open(SESSION_PATH, "r", encoding="utf-8") as f:
        lines = [l.strip() for l in f.readlines()]
        user_id, nom_complet, username, role = lines[0], lines[1], lines[2], lines[3]
except:
    try: os.remove(SESSION_PATH)
    except: pass
    retour_login_et_quitte()

def get_file_path(fn):
    p1 = os.path.join(BASE_DIR, fn)
    if os.path.exists(p1): return p1
    p2 = os.path.join(BASE_DIR, "_internal", fn)
    if os.path.exists(p2): return p2
    if getattr(sys, 'frozen', False):
        meipass = getattr(sys, '_MEIPASS', BASE_DIR)
        p3 = os.path.join(meipass, fn)
        if os.path.exists(p3): return p3
    return p1

permissions = {}
try:
    conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
    cur.execute("SELECT permissions FROM utilisateurs WHERE id=?", (user_id,))
    row = cur.fetchone()
    if row and row[0]:
        if row[0]=="all": permissions = {m:True for m in ["produits","categories","fournisseurs","achats","detail_achats","ventes","detail_ventes","benefices","rapports","utilisateurs","depenses","dettes","capital"]}
        else: permissions=json.loads(row[0])
    conn.close()
except: permissions = {}

# Bénéfices = Admin UNIQUEMENT : un vendeur ne doit jamais voir la marge,
# même si ses permissions contiennent "all" ou "benefices".
VOIR_BENEFICES = (role == "Admin")
# Dépenses + Capital = infos sensibles comme les bénéfices -> Admin uniquement.
# Dettes = le vendeur encaisse les restitutions des clients, il y a accès via ses permissions.
VOIR_SENSIBLE = (role == "Admin")

def has_perm(mod):
    if mod == "benefices" and not VOIR_BENEFICES:
        return False
    if mod in ("depenses", "capital") and not VOIR_SENSIBLE:
        return False
    if role=="Admin": return True
    if not permissions: return True
    return permissions.get(mod, False)

# ==========================================
# PALETTE OFFICIELLE ADMINLTE COULEURS VIVES
# (identique à produits.py / ventes.py / utilisateurs.py)
# ==========================================
VIVID = {
    "blue": "#0057FF",        # Bleu électrique vif
    "blue_dark": "#0047D6",
    "emerald": "#00C853",     # Vert vif fluo
    "emerald_dark": "#00943A",
    "amber": "#FF9500",       # Orange doré vif
    "amber_dark": "#E67E00",
    "rose": "#FF1744",        # Rose-rouge vif
    "rose_dark": "#D5002A",
    "violet": "#7C00FF",      # Violet électrique
    "violet_dark": "#6600D6",
    "cyan": "#00BFFF",        # Cyan électrique
    "cyan_dark": "#0099E6",
    # --- Couleurs vives ajoutées : rouge pur, orange vif, jaune vif ---
    "rouge": "#FF0000",       # Rouge pur et vif (alertes, stock faible)
    "rouge_dark": "#D50000",
    "orange_vif": "#FF6A00",  # Orange vif et saturé
    "orange_vif_dark": "#E55E00",
    "jaune_vif": "#FFC400",   # Jaune vif (texte sombre auto, voir _draw)
    "jaune_vif_dark": "#E6AC00",
    # --- Nouvelles couleurs variées (chaque carte / menu a la sienne) ---
    "teal": "#00B8A9",        # Sarcelle vive
    "teal_dark": "#00998D",
    "pink": "#FF2D78",        # Rose flash vif
    "pink_dark": "#E01E65",
    "orange": "#FF6A00",      # Orange vif (même famille qu'orange_vif)
    "orange_dark": "#E55E00",
    "lime": "#6DBE00",        # Vert citron vif
    "lime_dark": "#5AA800",
    "indigo": "#4D00FF",      # Indigo électrique
    "indigo_dark": "#3D00D6",
    "fuchsia": "#D600FF",     # Fuchsia vif
    "fuchsia_dark": "#B400E0",
    "sky": "#0091FF",         # Bleu ciel vif
    "sky_dark": "#0077D6",
    "slate": "#64748B",       # Gris ardoise
    "slate_dark": "#475569",
    "purple": "#8A00FF",      # Pourpre vif (distinct de violet et de fuchsia)
    "purple_dark": "#7000D6",
    "forest": "#00A651",      # Vert forêt vif (distinct d'émeraude)
    "forest_dark": "#008A43",
    "mustard": "#E6B800",     # Moutarde vive (distinct d'ambre et d'orange)
    "mustard_dark": "#C69E00",
    "chocolate": "#92400E",   # Chocolat / marron (distinct d'orange et d'ambre)
    "chocolate_dark": "#78350F",
    "dark": "#1E1B4B",
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "bg_app": "#EEF2FF"
}

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Dessine un rectangle à coins arrondis par interpolation de Bézier"""
    r = radius
    max_r = min(abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    r = max(2, min(r, max_r))
    points = [
        x1 + r, y1,
        x1 + r, y1,
        x2 - r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1 + r,
        x1, y1
    ]
    return canvas.create_polygon(points, **kwargs, smooth=True)

# ==========================================
# COMPOSANT : SMALL-BOX ADMINLTE COLORÉE
# ==========================================
class AdminLteSmallBox(tk.Canvas):
    def __init__(self, parent, title, value="0", subtitle="", icon="📦",
                 bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"], height=120, **kwargs):
        super().__init__(parent, height=height, bg=VIVID["bg_app"], highlightthickness=0, bd=0, **kwargs)
        self.title = title
        self.value = value
        self.subtitle = subtitle
        self.icon = icon
        self.bg_color = bg_color
        self.footer_color = footer_color
        self.bind("<Configure>", self._draw)

    def _texte_sombre(self, hex_couleur):
        # Vrai pour les fonds clairs et vifs (ex : jaune vif) : le texte blanc
        # y serait illisible, on passe le texte en indigo foncé à la place.
        try:
            h = hex_couleur.lstrip("#")
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            return luminance > 0.6
        except Exception:
            return False

    def _valeur_compacte(self, texte, largeur):
        # Téléphone : "1 250 000 FBu" (13 caractères) ne tient pas dans une carte de 160 px.
        # On l'abrège : "1,25 M FBu" / "850 k FBu" — la valeur reste visible et exacte à l'arrondi près.
        if largeur >= 230:
            return texte
        import re as _re
        chiffres = _re.sub(r"[^0-9]", "", str(texte))
        if not chiffres:
            return texte
        v = float(chiffres)
        suffixe = " FBu" if "FBu" in str(texte) else ""
        if v >= 1_000_000:
            return f"{v / 1_000_000:.3g} M{suffixe}".replace(".", ",")
        if v >= 10_000:
            return f"{v / 1_000:g} k{suffixe}".replace(".", ",")
        return texte

    def _taille_texte(self, texte, taille_max, taille_min, largeur_max):
        # Rétrécit la police jusqu'à ce que le texte tienne dans largeur_max.
        # C'est ça qui garde le chiffre visible sur un petit écran au lieu
        # de le laisser déborder / se faire couper par l'icône.
        import tkinter.font as _tkfont
        taille = taille_max
        while taille > taille_min:
            f = _tkfont.Font(family="Segoe UI", size=taille, weight="bold")
            if f.measure(str(texte)) <= largeur_max:
                return taille
            taille -= 1
        return taille_min

    def _draw(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1: return
        self.delete("all")

        # 1. Corps principal arrondi coloré
        draw_rounded_rect(self, 2, 2, w - 3, h - 3, radius=12, fill=self.bg_color, outline="")

        # 2. Bandeau inférieur AdminLTE sombre
        footer_h = 26
        draw_rounded_rect(self, 2, h - footer_h - 2, w - 3, h - 3, radius=12, fill=self.footer_color, outline="")
        self.create_rectangle(2, h - footer_h - 2, w - 3, h - footer_h + 8, fill=self.footer_color, outline="")

        # 3. Texte du bandeau inférieur (sombre si le fond est clair, ex : jaune vif)
        coul_texte = "#1E1B4B" if self._texte_sombre(self.bg_color) else "white"
        coul_texte_soft = "#475569" if self._texte_sombre(self.bg_color) else "#E2E8F0"
        self.create_text(w // 2, h - (footer_h // 2) - 2, text="Détails en direct  ›", fill=coul_texte, font=("Segoe UI", 7, "bold"))

        # 4. Grand Chiffre Blanc — taille adaptative : 18 -> 9 selon la place.
        #    Sur une carte étroite on cache l'icône pour laisser toute la place au chiffre.
        icone_visible = w >= 200
        largeur_chiffre = (w - 32) if not icone_visible else (w - 90)
        valeur_affichee = self._valeur_compacte(str(self.value), w)
        taille_chiffre = self._taille_texte(valeur_affichee, 18, 9, max(40, largeur_chiffre))
        self.create_text(20, 30, text=valeur_affichee, fill=coul_texte, font=("Segoe UI", taille_chiffre, "bold"), anchor="w")

        # 5. Titre en blanc — tronqué si la carte est trop étroite
        import tkinter.font as _tkfont
        titre = self.title.upper()
        f_titre = _tkfont.Font(family="Segoe UI", size=8, weight="bold")
        while len(titre) > 3 and f_titre.measure(titre) > w - 32:
            titre = titre[:-1]
        if titre != self.title.upper():
            titre = titre[:-1] + "…"
        self.create_text(20, 62, text=titre, fill=coul_texte, font=("Segoe UI", 8, "bold"), anchor="w")

        # 6. Sous-titre (caché sur les très petites cartes : le chiffre passe d'abord)
        if w >= 170:
            self.create_text(20, 80, text=self.subtitle, fill=coul_texte_soft, font=("Segoe UI", 7), anchor="w")

        # 7. Grande Icône à droite (cachée sur les petites cartes)
        if icone_visible:
            self.create_text(w - 30, 46, text=self.icon, fill=coul_texte, font=("Segoe UI Emoji", 24), anchor="center")

    def set_val(self, val):
        self.value = val
        self._draw()

    def set_sub(self, sub):
        self.subtitle = sub
        self._draw()

# INITIALISATION DE L'APPLICATION
root = tk.Tk()
root.title(f"GESTION PRO - {nom_complet} ({role})")
root.configure(bg=VIVID["bg_app"])
root.state('zoomed')

# ========================================================
# ÉCHELLE SELON LE TYPE D'ÉCRAN DE L'ORDINATEUR
# Toutes les responsivités du bas se calent sur la taille RÉELLE de l'écran,
# pas sur des seuils fixes pensés pour un seul écran : petit portable 1366x768
# -> seuils plus bas, cartes plus compactes ; grand écran 1920x1080+ -> seuils pleins.
# ========================================================
LARGEUR_ECRAN_PC = root.winfo_screenwidth()
HAUTEUR_ECRAN_PC = root.winfo_screenheight()
ECHELLE_ECRAN = max(0.62, min(1.1, LARGEUR_ECRAN_PC / 1920))
# Seuils de bascule de la grille du bas, proportionnels à l'écran :
SEUIL_BOTTOM_4 = int(900 * ECHELLE_ECRAN)   # 4 cartes de front au-dessus
SEUIL_BOTTOM_2 = int(520 * ECHELLE_ECRAN)   # 2x2 entre les deux, 1 colonne en dessous

current_embedded_page = None

# ========================================================
# SAUVEGARDE / RESTAURATION DE LA BASE DE DONNÉES
# Menu remis dans la sidebar (Admin uniquement)
# ========================================================
def sauvegarder_backup():
    """Copie gestion_benefices.db dans backups/ avec horodatage + copie de sécurité avant écrasement."""
    if role != "Admin":
        messagebox.showwarning("Accès refusé", "Seul l'Admin peut faire une sauvegarde.")
        return
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        if not os.path.exists(DB_PATH):
            messagebox.showerror("Erreur", "Base de données introuvable :\n" + DB_PATH)
            return
        horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(BACKUP_DIR, f"gestion_benefices_{horodatage}.db")
        shutil.copy2(DB_PATH, dest)
        # Nettoyage : on ne garde que les 20 dernières sauvegardes
        anciens = sorted(glob.glob(os.path.join(BACKUP_DIR, "gestion_benefices_*.db")), key=os.path.getmtime)
        for vieux in anciens[:-20]:
            try: os.remove(vieux)
            except: pass
        messagebox.showinfo("Sauvegarde réussie ✓", f"Sauvegarde créée :\n{os.path.basename(dest)}\n\nDossier : {BACKUP_DIR}")
    except Exception as e:
        messagebox.showerror("Erreur sauvegarde", str(e))

def restaurer_backup():
    """Restaure une sauvegarde .db choisie (après sauvegarde auto de l'état actuel)."""
    if role != "Admin":
        messagebox.showwarning("Accès refusé", "Seul l'Admin peut restaurer une sauvegarde.")
        return
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        chemin = filedialog.askopenfilename(
            title="Choisir une sauvegarde à restaurer",
            initialdir=BACKUP_DIR,
            filetypes=[("Base de données", "*.db"), ("Tous les fichiers", "*.*")]
        )
        if not chemin:
            return
        if not messagebox.askyesno("Restauration ⚠",
                                   f"Restaurer cette sauvegarde ?\n\n{os.path.basename(chemin)}\n\n"
                                   "La base actuelle sera remplacée.\n"
                                   "Une copie de sécurité de l'état actuel sera faite avant."):
            return
        # 1. Sauvegarde de sécurité de l'état actuel avant écrasement
        horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
        if os.path.exists(DB_PATH):
            shutil.copy2(DB_PATH, os.path.join(BACKUP_DIR, f"avant_restauration_{horodatage}.db"))
        # 2. Vérifier que le fichier choisi est bien une base SQLite valide
        test = sqlite3.connect(chemin)
        test.execute("SELECT name FROM sqlite_master LIMIT 1")
        test.close()
        # 3. Remplacer la base actuelle
        shutil.copy2(chemin, DB_PATH)
        messagebox.showinfo("Restauration réussie ✓", "Base restaurée.\nLe tableau de bord va se recharger.")
        load()
    except Exception as e:
        messagebox.showerror("Erreur restauration", f"Fichier invalide ou restauration impossible :\n{e}")

def ouvrir_dossier_backups():
    """Ouvre le dossier backups/ dans l'explorateur."""
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        if os.name == 'nt':
            os.startfile(BACKUP_DIR)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", BACKUP_DIR])
        else:
            subprocess.Popen(["xdg-open", BACKUP_DIR])
    except Exception as e:
        messagebox.showerror("Erreur", str(e))

# ========================================================
# GESTION DES PAGES EMBARQUÉES DANS LE MAIN
# ========================================================
def retour_dashboard(event=None):
    """Ferme la page active et réaffiche immédiatement le tableau de bord sans gel."""
    global current_embedded_page
    if current_embedded_page is None: return

    page_a_fermer = current_embedded_page
    current_embedded_page = None

    try:
        if hasattr(page_a_fermer, 'detruire'):
            page_a_fermer.detruire()
        else:
            page_a_fermer.destroy()
    except Exception:
        pass

    main_v_scroll.pack(side="right", fill="y")
    main_canvas.pack(side="left", fill="both", expand=True)
    root.update_idletasks()
    root.after(30, load)

def afficher_page_produits():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from produits import PageProduits
        current_embedded_page = PageProduits(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Produits : {e}"); retour_dashboard()

def afficher_page_achats():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from achats import PageAchats
        current_embedded_page = PageAchats(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Achats : {e}"); retour_dashboard()

def afficher_page_benefices():
    if not VOIR_BENEFICES:
        messagebox.showwarning("Accès refusé", "Seul l'Admin peut voir les bénéfices.")
        return
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from benefices import PageBenefices
        current_embedded_page = PageBenefices(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Bénéfices : {e}"); retour_dashboard()

def afficher_page_categories():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from categories import PageCategories
        current_embedded_page = PageCategories(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Catégories : {e}"); retour_dashboard()

def afficher_page_fournisseur():
    """Affiche la page fournisseurs directement dans le conteneur principal."""
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from fournisseur import PageFournisseurs
        current_embedded_page = PageFournisseurs(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Fournisseurs : {e}"); retour_dashboard()

afficher_page_fournisseurs = afficher_page_fournisseur

def afficher_page_detail_achats():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from detail_achats import PageDetailAchats
        current_embedded_page = PageDetailAchats(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Détail Achats : {e}"); retour_dashboard()

def afficher_page_ventes():
    """Affiche la caisse de vente directement dans le conteneur principal."""
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from ventes import PageVentes
        current_embedded_page = PageVentes(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Ventes : {e}"); retour_dashboard()

afficher_page_vente = afficher_page_ventes

def afficher_page_detail_ventes():
    """Affiche le journal détaillé des ventes directement dans le conteneur principal."""
    global current_embedded_page
    if current_embedded_page is not None:
        retour_dashboard()
    main_canvas.pack_forget()
    main_v_scroll.pack_forget()
    try:
        from detail_ventes import PageDetailVentes
        current_embedded_page = PageDetailVentes(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Détail Ventes : {e}")
        retour_dashboard()

afficher_page_detail_vente = afficher_page_detail_ventes

def afficher_page_rapports():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from rapports import PageRapports
        current_embedded_page = PageRapports(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Rapports : {e}"); retour_dashboard()

def afficher_page_utilisateurs():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from utilisateurs import PageUtilisateurs
        current_embedded_page = PageUtilisateurs(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Utilisateurs : {e}"); retour_dashboard()

def afficher_page_depenses():
    if not VOIR_SENSIBLE:
        messagebox.showwarning("Accès refusé", "Seul l'Admin peut voir les dépenses.")
        return
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from depenses import PageDepenses
        current_embedded_page = PageDepenses(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Dépenses : {e}"); retour_dashboard()

def afficher_page_dettes():
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from dettes import PageDettes
        current_embedded_page = PageDettes(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Dettes : {e}"); retour_dashboard()

def afficher_page_capital():
    if not VOIR_SENSIBLE:
        messagebox.showwarning("Accès refusé", "Seul l'Admin peut voir le capital.")
        return
    global current_embedded_page
    if current_embedded_page is not None: retour_dashboard()
    main_canvas.pack_forget(); main_v_scroll.pack_forget()
    try:
        from capital import PageCapital
        current_embedded_page = PageCapital(main_container, on_retour=retour_dashboard, db_path=DB_PATH)
        current_embedded_page.pack(fill="both", expand=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        messagebox.showerror("Erreur", f"Impossible d'ouvrir Capital : {e}"); retour_dashboard()

def ouvrir(fichier):
    mod = fichier.replace(".py", "")
    if not has_perm(mod):
        messagebox.showwarning("Accès refusé", f"{role} n'a pas accès à {mod}"); return

    if fichier == "main.py": retour_dashboard(); return
    if fichier == "produits.py": afficher_page_produits(); return
    if fichier == "achats.py": afficher_page_achats(); return
    if fichier == "benefices.py": afficher_page_benefices(); return
    if fichier == "categories.py": afficher_page_categories(); return
    if fichier in ("fournisseur.py", "fournisseurs.py"): afficher_page_fournisseur(); return
    if fichier in ("detail_achats.py", "detail_achat.py"): afficher_page_detail_achats(); return
    if fichier == "ventes.py": afficher_page_ventes(); return
    if fichier in ("detail_ventes.py", "detail_vente.py"): afficher_page_detail_ventes(); return
    if fichier == "rapports.py": afficher_page_rapports(); return
    if fichier == "utilisateurs.py": afficher_page_utilisateurs(); return
    if fichier == "depenses.py": afficher_page_depenses(); return
    if fichier == "dettes.py": afficher_page_dettes(); return
    if fichier == "capital.py": afficher_page_capital(); return

    try:
        if getattr(sys, 'frozen', False):
            exe_name = fichier.replace(".py", ".exe")
            exe_path = os.path.join(BASE_DIR, exe_name)
            if os.path.exists(exe_path):
                if os.name == 'nt': subprocess.Popen([exe_path], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
                else: subprocess.Popen([exe_path], cwd=BASE_DIR)
            else:
                py_path = get_file_path(fichier)
                if os.path.exists(py_path): subprocess.Popen([sys.executable, py_path], cwd=BASE_DIR)
        else:
            py_path = os.path.join(BASE_DIR, fichier)
            if os.path.exists(py_path): subprocess.Popen([sys.executable, py_path], cwd=BASE_DIR)
    except Exception as e:
        messagebox.showerror("Erreur", f"{e}")

def fmt_full(n):
    try:
        v=float(n or 0); return f"{int(v):,}".replace(",", " ") if v==int(v) else f"{v:,.2f}".replace(",", " ")
    except: return "0"

def fmt_qte(q, unite="pièce"):
    try: return f"{float(q or 0):g} {unite}"
    except: return f"{q} {unite}"

def deconnexion():
    if messagebox.askyesno("Déconnexion", f"Se déconnecter de {nom_complet}?"):
        try:
            if os.path.exists(SESSION_PATH): os.remove(SESSION_PATH)
        except: pass
        root.destroy()
        try:
            login_exe = os.path.join(BASE_DIR, "login.exe")
            if os.path.exists(login_exe):
                if os.name == 'nt': subprocess.Popen([login_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
                else: subprocess.Popen([login_exe], cwd=BASE_DIR)
            else: subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
        except: pass
        os._exit(0)

# Raccourcis clavier Retour
def on_key_retour(event):
    if current_embedded_page is not None:
        if event.keysym in ("Escape", "Left"):
            retour_dashboard()
        elif event.keysym == "BackSpace":
            focus_widget = root.focus_get()
            if not isinstance(focus_widget, (tk.Entry, ttk.Entry)):
                retour_dashboard()

root.bind("<Escape>", on_key_retour)
root.bind("<Alt-Left>", on_key_retour)
root.bind("<BackSpace>", on_key_retour)

# ==========================================
# SIDEBAR GAUCHE SLATE ADMINLTE
# ==========================================
sidebar_container = tk.Frame(root, bg=VIVID["dark"], width=270)
sidebar_container.pack(side="left", fill="y")
sidebar_container.pack_propagate(False)
# ==========================================
# SIDEBAR RESPONSIVE : complet (270px) / icônes (68px)
# - AUTO : en dessous de 1000px de largeur de fenêtre, la sidebar se replie
#   en icônes toute seule ; au-dessus, elle se rouvre toute seule.
# - MANUEL : le bouton hamburger ☰ de l'en-tête force un mode ; la bascule
#   auto ne reprend la main que tant que l'utilisateur n'a rien forcé.
# En mode icônes, les libellés sont masqués (pas coupés) et une infobulle
# affiche le nom de l'item au survol.
# ==========================================
SIDEBAR_LARGE = 270
SIDEBAR_MINI = 68
SEUIL_SIDEBAR_MINI = 1000
_sidebar_mini = False
_sidebar_force = None  # None = auto, True/False = choix manuel de l'utilisateur
_sidebar_applied = False
_sidebar_text_items = []   # (widget, texte d'origine) : libellés vidés en mode mini.
# On ne les dépacke JAMAIS : vider le texte garde l'ordre du menu intact,
# alors que pack_forget + pack renvoyait chaque libellé à la fin de la sidebar.
_sidebar_item_frames = []  # cadres des items (on resserre leur padx en mode mini)
_sidebar_quick = []        # (bouton, texte complet) : boutons "Actions rapides"
_sidebar_bottom_btn = None
_lbl_logo_mini = None
_tooltip_win = None

def _sidebar_tooltip_show(widget, texte):
    global _tooltip_win
    if not _sidebar_mini or not texte:
        return
    _sidebar_tooltip_hide()
    try:
        x = widget.winfo_rootx() + widget.winfo_width() + 6
        y = widget.winfo_rooty() + 4
        _tooltip_win = tk.Toplevel(widget)
        _tooltip_win.wm_overrideredirect(True)
        _tooltip_win.wm_geometry(f"+{x}+{y}")
        _tooltip_win.attributes("-topmost", True)
        tk.Label(_tooltip_win, text=texte, font=("Segoe UI", 9, "bold"), bg="#1E1B4B",
                 fg="white", padx=10, pady=5).pack()
    except Exception:
        pass

def _sidebar_tooltip_hide(e=None):
    global _tooltip_win
    try:
        if _tooltip_win is not None:
            _tooltip_win.destroy()
    except Exception:
        pass
    _tooltip_win = None

def apply_sidebar_mode(mini):
    """Bascule la sidebar entre mode complet et mode icônes."""
    global _sidebar_mini, _sidebar_applied
    if _sidebar_applied and mini == _sidebar_mini:
        return
    _sidebar_mini = bool(mini)
    _sidebar_applied = True
    sidebar_container.config(width=SIDEBAR_MINI if _sidebar_mini else SIDEBAR_LARGE)
    for w, texte_origine in _sidebar_text_items:
        w.config(text="" if _sidebar_mini else texte_origine)
    for b in _sidebar_item_frames:
        b.pack_configure(padx=6 if _sidebar_mini else 12)
    for btn, texte_complet in _sidebar_quick:
        btn.config(text="＋" if _sidebar_mini else texte_complet,
                   anchor="center" if _sidebar_mini else "w")
        btn.pack_configure(padx=6 if _sidebar_mini else 12)
    if _sidebar_bottom_btn is not None:
        _sidebar_bottom_btn.config(text="⏻" if _sidebar_mini else "⏻ Déconnexion")
    # Le "G" mini se glisse AVANT le logo complet (toujours packé, jamais
    # dépacké), donc il reste en haut, il ne part pas en bas de la sidebar.
    if _lbl_logo_mini is not None:
        if _sidebar_mini:
            _lbl_logo_mini.pack(before=_lbl_logo_big, anchor="center", pady=(18, 10))
        else:
            _lbl_logo_mini.pack_forget()
    try:
        sidebar_container.update_idletasks()
        sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all"))
    except Exception:
        pass

def toggle_sidebar():
    """Bouton hamburger ☰ : force le mode inverse et garde ce choix."""
    global _sidebar_force
    _sidebar_force = not _sidebar_mini
    apply_sidebar_mode(_sidebar_force)

def _on_root_resize(e=None):
    if e is not None and e.widget is not root:
        return
    if _sidebar_force is not None:
        return  # choix manuel : la bascule auto ne l'écrase pas
    apply_sidebar_mode(root.winfo_width() < SEUIL_SIDEBAR_MINI)

root.bind("<Configure>", _on_root_resize, add="+")

sidebar_canvas = tk.Canvas(sidebar_container, bg=VIVID["dark"], highlightthickness=0)
sidebar_scrollbar = tk.Scrollbar(sidebar_container, orient="vertical", command=sidebar_canvas.yview)
sidebar_canvas.configure(yscrollcommand=sidebar_scrollbar.set)
sidebar_scrollbar.pack(side="right", fill="y")
sidebar_canvas.pack(side="left", fill="both", expand=True)

sidebar = tk.Frame(sidebar_canvas, bg=VIVID["dark"])
sidebar_win = sidebar_canvas.create_window((0,0), window=sidebar, anchor="nw")
def on_sidebar_conf(e): sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all")); sidebar_canvas.itemconfig(sidebar_win, width=e.width)
sidebar.bind("<Configure>", lambda e: sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all")))
sidebar_canvas.bind("<Configure>", on_sidebar_conf)

_lbl_logo_mini = tk.Label(sidebar, text="G", font=("Segoe UI Black", 20), bg=VIVID["dark"], fg="white")
_lbl_logo_big = tk.Label(sidebar, text="GESTION", font=("Segoe UI Black", 18), bg=VIVID["dark"], fg="white")
_lbl_logo_big.pack(anchor="w", padx=24, pady=(24, 0))
_sidebar_text_items.append((_lbl_logo_big, "GESTION"))
_lbl_logo_small = tk.Label(sidebar, text="DE MAGASIN PRO", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="#60A5FA")
_lbl_logo_small.pack(anchor="w", padx=24, pady=(0, 18))
_sidebar_text_items.append((_lbl_logo_small, "DE MAGASIN PRO"))

def menu_item(icon, title, file, color, active=False):
    mod = file.replace(".py", "")
    disabled = not has_perm(mod) and not active
    bg = "#312E81" if active else VIVID["dark"]
    fg = "#475569" if disabled else ("white" if active else "#CBD5E1")
    btn = tk.Frame(sidebar, bg=bg, cursor="hand2" if not disabled else "")
    btn.pack(fill="x", padx=12, pady=2)
    tk.Frame(btn, bg="#475569" if disabled else color, width=4, height=32).pack(side="left")
    tk.Label(btn, text=icon, font=("Segoe UI", 11), bg=bg, fg=fg, width=3).pack(side="left")
    texte_titre = title + (" 🔒" if disabled else "")
    lbl_titre = tk.Label(btn, text=texte_titre, font=("Segoe UI", 10, "bold" if active else ""), bg=bg, fg=fg, anchor="w")
    lbl_titre.pack(side="left", fill="x", pady=8)
    _sidebar_text_items.append((lbl_titre, texte_titre))
    _sidebar_item_frames.append(btn)
    btn.bind("<Enter>", lambda e, t=title: _sidebar_tooltip_show(btn, t))
    btn.bind("<Leave>", _sidebar_tooltip_hide)
    if not disabled:
        def go(e=None): ouvrir(file)
        btn.bind("<Button-1>", go)
        for w in btn.winfo_children(): w.bind("<Button-1>", go)

def menu_action(icon, title, color, command):
    """Item de sidebar qui exécute une action (pas une page) - ex: Sauvegarde."""
    bg = VIVID["dark"]
    btn = tk.Frame(sidebar, bg=bg, cursor="hand2")
    btn.pack(fill="x", padx=12, pady=2)
    tk.Frame(btn, bg=color, width=4, height=32).pack(side="left")
    tk.Label(btn, text=icon, font=("Segoe UI", 11), bg=bg, fg="white", width=3).pack(side="left")
    lbl_titre = tk.Label(btn, text=title, font=("Segoe UI", 10), bg=bg, fg="#CBD5E1", anchor="w")
    lbl_titre.pack(side="left", fill="x", pady=8)
    _sidebar_text_items.append((lbl_titre, title))
    _sidebar_item_frames.append(btn)
    btn.bind("<Enter>", lambda e, t=title: _sidebar_tooltip_show(btn, t))
    btn.bind("<Leave>", _sidebar_tooltip_hide)
    def go(e=None): command()
    btn.bind("<Button-1>", go)
    for w in btn.winfo_children(): w.bind("<Button-1>", go)
    return btn

def section_sidebar(titre):
    """Titre de groupe du menu (vidé en mode icônes, jamais dépacké)."""
    lbl = tk.Label(sidebar, text=titre, font=("Segoe UI", 8, "bold"), bg=VIVID["dark"], fg="#64748B")
    lbl.pack(anchor="w", padx=24, pady=(10, 4))
    _sidebar_text_items.append((lbl, titre))
    return lbl

def separateur_sidebar(pady=8):
    tk.Frame(sidebar, bg="#312E81", height=1).pack(fill="x", padx=20, pady=pady)

# --- Groupe NAVIGATION ---
section_sidebar("NAVIGATION")
menu_item("◉", "Tableau de bord", "main.py", VIVID["indigo"], active=True)

# --- Groupe STOCK ---
section_sidebar("STOCK")
menu_item("📂", "Catégories", "categories.py", VIVID["violet"])
menu_item("🏢", "Fournisseurs", "fournisseur.py", VIVID["cyan"])
menu_item("📦", "Produits", "produits.py", VIVID["sky"])

# --- Groupe ACHATS & VENTES (le cœur du métier, dans l'ordre du flux) ---
section_sidebar("ACHATS & VENTES")
menu_item("🛒", "Achats", "achats.py", VIVID["orange_vif"])
menu_item("📋", "Détail Achats", "detail_achats.py", VIVID["amber"])
menu_item("💰", "Ventes", "ventes.py", VIVID["emerald"])
menu_item("📊", "Détail Ventes", "detail_ventes.py", VIVID["teal"])

# --- Groupe FINANCES ---
section_sidebar("FINANCES")
if VOIR_BENEFICES:
    menu_item("📈", "Bénéfices", "benefices.py", VIVID["pink"])
if VOIR_SENSIBLE:
    menu_item("💸", "Dépenses", "depenses.py", VIVID["rouge"])
menu_item("🤝", "Dettes & Restitutions", "dettes.py", VIVID["jaune_vif"])
if VOIR_SENSIBLE:
    menu_item("🏦", "Capital", "capital.py", VIVID["fuchsia"])

# --- Groupe SYSTÈME ---
section_sidebar("SYSTÈME")
menu_item("📑", "Rapports", "rapports.py", VIVID["slate"])
if role == "Admin":
    menu_item("👥", "Utilisateurs", "utilisateurs.py", VIVID["blue"])

separateur_sidebar(pady=12)
_lbl_actions = tk.Label(sidebar, text="ACTIONS RAPIDES", font=("Segoe UI", 8, "bold"), bg=VIVID["dark"], fg="#64748B")
_lbl_actions.pack(anchor="w", padx=24, pady=(4, 6))
_sidebar_text_items.append((_lbl_actions, "ACTIONS RAPIDES"))

def quick_sidebar(text, file, bg):
    if not has_perm(file.replace(".py","")): return
    b = tk.Button(sidebar, text=text, font=("Segoe UI", 9, "bold"), bg=bg, fg="white", bd=0, anchor="w", padx=14, pady=8, cursor="hand2", command=lambda: ouvrir(file))
    b.pack(fill="x", padx=12, pady=3)
    _sidebar_quick.append((b, text))
    b.bind("<Enter>", lambda e, t=text: _sidebar_tooltip_show(b, t))
    b.bind("<Leave>", _sidebar_tooltip_hide)

quick_sidebar("＋ Nouvelle Vente", "ventes.py", VIVID["emerald"])
quick_sidebar("＋ Nouvel Achat", "achats.py", VIVID["sky"])
if role == "Admin":
    # --- TOUT LE CONTENU SAUVEGARDE BASE : EN BAS, ADMIN UNIQUEMENT ---
    # (le bouton en doublon a été supprimé à la demande)
    tk.Frame(sidebar, bg="#312E81", height=1).pack(fill="x", padx=20, pady=(10, 4))
    _lbl_sauv = tk.Label(sidebar, text="SAUVEGARDE BASE", font=("Segoe UI", 8, "bold"), bg=VIVID["dark"], fg="#64748B")
    _lbl_sauv.pack(anchor="w", padx=24, pady=(4, 4))
    _sidebar_text_items.append((_lbl_sauv, "SAUVEGARDE BASE"))
    menu_action("💾", "Sauvegarder la base", VIVID["emerald"], sauvegarder_backup)
    menu_action("♻", "Restaurer une sauvegarde", VIVID["orange_vif"], restaurer_backup)
    menu_action("📂", "Ouvrir dossier backups", VIVID["cyan"], ouvrir_dossier_backups)

bottom_side = tk.Frame(sidebar, bg=VIVID["dark"])
bottom_side.pack(side="bottom", fill="x", pady=10)
_lbl_user = tk.Label(bottom_side, text=f"👤 {nom_complet}", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="white")
_lbl_user.pack(anchor="w", padx=20)
_sidebar_text_items.append((_lbl_user, f"👤 {nom_complet}"))
_lbl_role = tk.Label(bottom_side, text=f"{role}", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8")
_lbl_role.pack(anchor="w", padx=20)
_sidebar_text_items.append((_lbl_role, f"{role}"))
tk.Frame(bottom_side, bg="#312E81", height=1).pack(fill="x", padx=20, pady=8)
_sidebar_bottom_btn = tk.Button(bottom_side, text="⏻ Déconnexion", font=("Segoe UI", 9, "bold"), bg=VIVID["rouge"], fg="white", bd=0, padx=10, pady=5, cursor="hand2", command=deconnexion)
_sidebar_bottom_btn.pack(anchor="w", padx=20, pady=6)
_sidebar_bottom_btn.bind("<Enter>", lambda e: _sidebar_tooltip_show(_sidebar_bottom_btn, "Déconnexion"))
_sidebar_bottom_btn.bind("<Leave>", _sidebar_tooltip_hide)
# Premier rendu : mode complet, puis la bascule auto (fenêtre étroite)
# corrigera au premier événement <Configure>.
apply_sidebar_mode(False)

# ==========================================
# CONTENEUR PRINCIPAL DU DASHBOARD
# ==========================================
main_container = tk.Frame(root, bg=VIVID["bg_app"])
main_container.pack(side="left", fill="both", expand=True)

main_canvas = tk.Canvas(main_container, bg=VIVID["bg_app"], highlightthickness=0)
main_v_scroll = tk.Scrollbar(main_container, orient="vertical", command=main_canvas.yview)
main_canvas.configure(yscrollcommand=main_v_scroll.set)
main_v_scroll.pack(side="right", fill="y")
main_canvas.pack(side="left", fill="both", expand=True)

main = tk.Frame(main_canvas, bg=VIVID["bg_app"])
main_win = main_canvas.create_window((0,0), window=main, anchor="nw")
def on_main_canvas_conf(e):
    # Largeur : toute la fenêtre. Hauteur : au moins toute la fenêtre,
    # pour que la grille du bas s'étire jusqu'en bas même si le contenu est court.
    # Si le contenu dépasse, on garde sa hauteur naturelle (scroll).
    main_canvas.itemconfig(main_win, width=e.width, height=max(main.winfo_reqheight(), e.height))
def on_main_frame_conf(e): main_canvas.configure(scrollregion=main_canvas.bbox("all"))
main.bind("<Configure>", on_main_frame_conf)
main_canvas.bind("<Configure>", on_main_canvas_conf)

def _on_wheel(event):
    if current_embedded_page is not None: return
    x, y = event.x_root, event.y_root
    try:
        if sidebar_canvas.winfo_containing(x,y): sidebar_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        else: main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    except: pass
root.bind("<MouseWheel>", _on_wheel)

# EN-TÊTE PRINCIPAL
header = tk.Frame(main, bg="white", height=64, highlightbackground=VIVID["border"], highlightthickness=1)
header.pack(fill="x")
tk.Button(header, text="☰", bg="white", fg=VIVID["dark"], font=("Segoe UI", 13, "bold"), bd=0, padx=10, pady=4, cursor="hand2", command=toggle_sidebar).pack(side="left", padx=(12, 0), pady=16)
tk.Label(header, text="TABLEAU DE BORD EXÉCUTIF", font=("Segoe UI", 14, "bold"), bg="white", fg=VIVID["dark"]).pack(side="left", padx=20, pady=16)

tk.Button(header, text="⏻ Déconnexion", bg=VIVID["rouge"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=16, pady=7, cursor="hand2", command=deconnexion).pack(side="right", padx=16)
tk.Button(header, text="↻ Actualiser", bg=VIVID["dark"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=16, pady=7, cursor="hand2", command=lambda: root.after(10, load)).pack(side="right", padx=(0, 8))
lbl_header_user = tk.Label(header, text=f"{nom_complet} ({role}) • 📅 {datetime.now().strftime('%d/%m/%Y')}", font=("Segoe UI", 9, "bold"), bg="white", fg="#2563EB")
lbl_header_user.pack(side="right", padx=10)
def _adapter_header(e=None):
    # Sur petit écran, on cache "Nom (rôle) • date" pour laisser la place
    # aux boutons Actualiser / Déconnexion et au titre.
    if header.winfo_width() < 1150:
        lbl_header_user.pack_forget()
    elif not lbl_header_user.winfo_ismapped():
        lbl_header_user.pack(side="right", padx=10)
header.bind("<Configure>", _adapter_header)

# ==========================================
# 1. LES 5 SMALL-BOXES ADMINLTE (COULEURS VIVES)
# ==========================================
stats = tk.Frame(main, bg=VIVID["bg_app"])
stats.pack(fill="x", padx=20, pady=14)
# RANGÉE 1 : TOUJOURS 4 cards (Admin comme Vendeur).
# Admin : Produits / Stock / Ventes / Bénéfice Net (Total Achats est dans la rangée 2).
# Vendeur : Produits / Stock / Achats / Ventes (jamais de bénéfice).
configs_stat = [
    ("Produits", "0", "Références actives", "📦", VIVID["indigo"], VIVID["indigo_dark"]),
    ("Stock Total", "0", "Unités physiques", "📊", VIVID["cyan"], VIVID["cyan_dark"]),
]
if VOIR_BENEFICES:
    configs_stat.append(("Total Ventes", "0", "Chiffre d'Affaires", "💰", VIVID["emerald"], VIVID["emerald_dark"]))
    configs_stat.append(("Bénéfice Net", "0", "Marge globale", "📈", VIVID["fuchsia"], VIVID["fuchsia_dark"]))
else:
    configs_stat.append(("Total Achats", "0", "Investissement", "🛒", VIVID["mustard"], VIVID["mustard_dark"]))
    configs_stat.append(("Total Ventes", "0", "Chiffre d'Affaires", "💰", VIVID["emerald"], VIVID["emerald_dark"]))
for i in range(len(configs_stat)): stats.grid_columnconfigure(i, weight=1, uniform="stat")

cards = []

def _regriller_4(frame, widgets, hauteur=105):
    # 4 cards sur une rangée si la fenêtre est large, sinon 2x2 :
    # les chiffres restent grands et lisibles au lieu d'être écrasés à 4 de front.
    largeur = frame.winfo_width()
    nb_cols = 1 if largeur < 480 else 2 if largeur < 760 else 4
    for i in range(4):
        frame.grid_columnconfigure(i, weight=1 if i < nb_cols else 0, uniform="stat")
    for idx, wdg in enumerate(widgets):
        wdg.grid(row=idx // nb_cols, column=idx % nb_cols, sticky="nsew", padx=6, pady=5)

for idx, (titre, val, sub, ico, bg_c, f_c) in enumerate(configs_stat):
    card = AdminLteSmallBox(stats, title=titre, value=val, subtitle=sub, icon=ico, bg_color=bg_c, footer_color=f_c, height=118)
    card.grid(row=0, column=idx, sticky="nsew", padx=6)
    cards.append(card)
stats.bind("<Configure>", lambda e: _regriller_4(stats, cards))

# ==========================================
# 2. STATS DU JOUR ADMINLTE (3 CARTES VIVES)
# ==========================================
stats_jour = tk.Frame(main, bg=VIVID["bg_app"])
stats_jour.pack(fill="x", padx=20, pady=(0, 14))
# RANGÉE 2 (jour) : TOUJOURS 4 cards.
# Admin : CA Jour / Bénéfice Jour / Ventes Jour / Valeur Stock.
# Vendeur : CA Jour / Ventes Jour / Valeur Stock / Créances impayées.
configs_jour = [
    ("CA Aujourd'hui", "0", "Ventes enregistrées", "💵", VIVID["sky"], VIVID["sky_dark"]),
]
if VOIR_BENEFICES:
    configs_jour.append(("Bénéfice Jour", "0", "Profits nets du jour", "💹", VIVID["lime"], VIVID["lime_dark"]))
    configs_jour.append(("Ventes Jour", "0", "Nombre de ventes", "🧾", VIVID["amber"], VIVID["amber_dark"]))
    configs_jour.append(("Valeur Stock", "0", "Au prix de vente", "📦", VIVID["pink"], VIVID["pink_dark"]))
else:
    configs_jour.append(("Ventes Jour", "0", "Nombre de ventes", "🧾", VIVID["amber"], VIVID["amber_dark"]))
    configs_jour.append(("Valeur Stock", "0", "Au prix de vente", "📦", VIVID["pink"], VIVID["pink_dark"]))
    configs_jour.append(("Créances", "0", "Clients qui doivent", "🤝", VIVID["teal"], VIVID["teal_dark"]))
for i in range(len(configs_jour)): stats_jour.grid_columnconfigure(i, weight=1, uniform="jour")

cards_jour = []

for idx, (titre, val, sub, ico, bg_c, f_c) in enumerate(configs_jour):
    card = AdminLteSmallBox(stats_jour, title=titre, value=val, subtitle=sub, icon=ico, bg_color=bg_c, footer_color=f_c, height=112)
    card.grid(row=0, column=idx, sticky="nsew", padx=6)
    cards_jour.append(card)
stats_jour.bind("<Configure>", lambda e: _regriller_4(stats_jour, cards_jour))

# ==============================================================================
# 3. GRILLE DE DONNÉES : 8 CARTES DESSINÉES SUR CANVAS (COMME LES 8 DU HAUT)
# ==============================================================================
# Pourquoi ça n'a pas marché avant : les 8 cartes du bas étaient des Frame +
# Label. En Tkinter, une grille S'ÉLARGIT pour faire tenir son contenu :
# weight ne distribue que l'espace EN PLUS, minsize=0 ne plafonne rien.
# Donc nom + montant trop larges -> colonne trop large -> grille qui déborde
# -> cartes de droite hors écran, quoi qu'on tronque.
# Les 8 small-boxes du haut marchent parce que ce sont des Canvas : elles
# DESSINENT leur contenu à la largeur réelle et ne demandent jamais plus
# d'1px de large. Les 8 du bas font maintenant exactement pareil.
# ==============================================================================
bottom = tk.Frame(main, bg=VIVID["bg_app"])
bottom.pack(fill="both", expand=True, padx=20, pady=(0, 20))
for i in range(4):
    bottom.grid_columnconfigure(i, weight=1, minsize=0, uniform="col4")
bottom.grid_rowconfigure(0, weight=1)
bottom.grid_rowconfigure(1, weight=1)

class CarteDonnees(tk.Canvas):
    """Carte de données dessinée sur Canvas, comme AdminLteSmallBox.
    Contenu = liste de lignes structurées, formatées AU MOMENT DU DESSIN
    selon la largeur réelle de la carte : rien ne peut déborder, jamais.
    Types de ligne :
      ("bar", rang, nom, ratio, valeur, coul_valeur, coul_barre, fond_barre)
      ("double", ligne1, ligne2_ou_None, valeur_ou_None, coul_valeur, fond_valeur)
      ("stock", nom, stock, stock_min, unite)
      ("jour", date_complete, nb_ventes, total, ratio)
      ("tendance", titre, valeur, evolution_%)
      ("alerte", texte)          -> texte replié à la largeur de la carte
      ("texte", texte, couleur)  -> ligne simple (ex : "Aucune donnée")
    valeur peut être un nombre (formaté argent, compact si carte étroite)
    ou une chaîne déjà formatée (ex : quantité "12 pièce").
    """
    def __init__(self, parent, titre, accent, bg_soft, bd_soft):
        super().__init__(parent, bg=bg_soft, highlightthickness=1,
                         highlightbackground=bd_soft, bd=0, width=1, height=1)
        self.titre = titre
        self.accent = accent
        self.bg_soft = bg_soft
        self.bd_soft = bd_soft
        self.lignes = []
        self.bind("<Configure>", self._draw)

    def set_lignes(self, lignes):
        self.lignes = lignes
        self._draw()

    @staticmethod
    def _font(taille, gras=True):
        import tkinter.font as _tkfont
        return _tkfont.Font(family="Segoe UI", size=taille, weight="bold" if gras else "normal")

    def _couper(self, texte, dispo, taille=8):
        f = self._font(taille)
        t = str(texte)
        while len(t) > 3 and f.measure(t) > max(30, dispo):
            t = t[:-1]
        if len(t) < len(str(texte)):
            t = t[:-1] + "…" if len(t) > 1 else "…"
        return t

    def _argent(self, val, largeur):
        if largeur >= 280:
            return f"{fmt_full(val)} FBu"
        v = float(val or 0)
        if abs(v) >= 1_000_000:
            return f"{v / 1_000_000:.3g} M FBu".replace(".", ",")
        if abs(v) >= 10_000:
            return f"{v / 1_000:g} k FBu".replace(".", ",")
        return f"{fmt_full(val)} FBu"

    def _compact(self, val):
        """Format court pour les étiquettes du graphique : '1,25 M', '850 k'."""
        v = float(val or 0)
        if abs(v) >= 1_000_000:
            return f"{v / 1_000_000:.3g} M".replace(".", ",")
        if abs(v) >= 1_000:
            return f"{v / 1_000:.3g} k".replace(".", ",")
        return f"{v:.0f}"

    def _titre_lisible(self):
        try:
            h = self.accent.lstrip("#")
            lum = (0.299 * int(h[0:2], 16) + 0.587 * int(h[2:4], 16) + 0.114 * int(h[4:6], 16)) / 255
            return "#1E1B4B" if lum > 0.6 else self.accent
        except Exception:
            return self.accent

    def _pilule(self, x_droit, y, texte, fg, bg):
        f = self._font(8)
        larg = f.measure(texte) + 18
        self.create_rectangle(x_droit - larg, y, x_droit, y + 20, fill=bg, outline="")
        self.create_text(x_droit - larg / 2, y + 10, text=texte, font=f, fill=fg)
        return larg

    def _draw(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return
        self.delete("all")
        # Liseré supérieur vif AdminLTE (3px)
        self.create_rectangle(0, 0, w, 3, fill=self.accent, outline="")
        # Titre tronqué à la largeur réelle
        self.create_text(18, 18, text=self._couper(self.titre, w - 36, 9),
                         font=self._font(9), fill=self._titre_lisible(), anchor="w")
        # Séparateur fin
        self.create_line(14, 36, w - 14, 36, fill=self.bd_soft)
        y = 46
        for ligne in self.lignes:
            kind = ligne[0]
            if kind == "bar":
                _, rang, nom, ratio, valeur, coul_val, coul_bar, fond_bar = ligne
                self.create_rectangle(14, y, w - 14, y + 38, fill="white", outline=self.bd_soft)
                self.create_rectangle(18, y + 6, 36, y + 22, fill=self.bg_soft, outline="")
                self.create_text(27, y + 14, text=str(rang), font=self._font(8), fill=coul_val, anchor="center")
                val_txt = self._argent(valeur, w) if isinstance(valeur, (int, float)) else str(valeur)
                f_val = self._font(8)
                self.create_text(w - 18, y + 6, text=val_txt, font=f_val, fill=coul_val, anchor="ne")
                nom_txt = self._couper(nom, w - 38 - f_val.measure(val_txt) - 24, 8)
                self.create_text(38, y + 6, text=nom_txt, font=self._font(8), fill=VIVID["dark"], anchor="nw")
                self.create_rectangle(38, y + 26, w - 18, y + 30, fill=fond_bar, outline="")
                bw = (w - 56) * max(0.0, min(1.0, ratio))
                if bw > 2:
                    self.create_rectangle(38, y + 26, 38 + bw, y + 30, fill=coul_bar, outline="")
                y += 46
            elif kind == "double":
                _, l1, l2, valeur, coul_val, fond_val = ligne
                self.create_rectangle(14, y, w - 14, y + 38, fill="white", outline=self.bd_soft)
                val_w = 0
                if valeur is not None:
                    val_txt = self._argent(valeur, w) if isinstance(valeur, (int, float)) else str(valeur)
                    val_w = self._pilule(w - 18, y + 10, val_txt, coul_val, fond_val)
                self.create_text(18, y + 6, text=self._couper(l1, w - 36 - val_w - 10, 8),
                                 font=self._font(8), fill=VIVID["dark"], anchor="nw")
                if l2:
                    self.create_text(18, y + 22, text=self._couper(l2, w - 36 - val_w - 10, 7),
                                     font=self._font(7, gras=False), fill="#64748B", anchor="nw")
                y += 44
            elif kind == "stock":
                _, nom, stock, stock_min, unite = ligne
                self.create_rectangle(14, y, w - 14, y + 38, fill="white", outline=self.bd_soft)
                # Plus d'icône de danger : le cadre rouge + la ligne rouge suffisent
                # à signaler l'alerte, et le nom gagne toute la largeur.
                self.create_text(18, y + 6, text=self._couper(nom, w - 36, 8),
                                 font=self._font(8), fill=VIVID["dark"], anchor="nw")
                if w >= 260:
                    ligne_stock = f"Stock: {fmt_qte(stock, unite)} / Min: {fmt_qte(stock_min, unite)}"
                else:
                    ligne_stock = f"{fmt_qte(stock, unite)} / min {fmt_qte(stock_min, unite)}"
                self.create_text(18, y + 22, text=self._couper(ligne_stock, w - 36, 7),
                                 font=self._font(7, gras=False), fill=VIVID["rouge"], anchor="nw")
                y += 44
            elif kind == "jour":
                _, date_txt, nb, total, ratio = ligne
                self.create_rectangle(14, y, w - 14, y + 38, fill="white", outline=self.bd_soft)
                f_date = self._font(7)
                badge_w = f_date.measure(date_txt) + 10
                self.create_rectangle(18, y + 6, 18 + badge_w, y + 22, fill=VIVID["dark"], outline="")
                self.create_text(18 + badge_w / 2, y + 14, text=date_txt, font=f_date, fill="white", anchor="center")
                self.create_text(18 + badge_w + 8, y + 6, text=f"{nb} vte(s)",
                                 font=self._font(7), fill=VIVID["forest"], anchor="nw")
                self.create_text(w - 18, y + 6, text=self._argent(total, w),
                                 font=self._font(8), fill=VIVID["dark"], anchor="ne")
                self.create_rectangle(18, y + 28, w - 18, y + 32, fill="#CBD5E1", outline="")
                bw = (w - 36) * max(0.0, min(1.0, ratio))
                if bw > 2:
                    self.create_rectangle(18, y + 28, 18 + bw, y + 32, fill=VIVID["forest"], outline="")
                y += 46
            elif kind == "tendance":
                _, titre_l, valeur, evol = ligne
                self.create_rectangle(14, y, w - 14, y + 46, fill="white", outline=self.bd_soft)
                self.create_text(18, y + 6, text=titre_l, font=self._font(7), fill="#64748B", anchor="nw")
                self.create_text(18, y + 20, text=self._argent(valeur, w),
                                 font=self._font(10), fill=VIVID["dark"], anchor="nw")
                coul = VIVID["emerald"] if evol >= 0 else VIVID["rose"]
                bg_pill = "#ECFDF5" if evol >= 0 else "#FFF1F2"
                fleche = "▲" if evol >= 0 else "▼"
                self._pilule(w - 18, y + 14, f"{fleche} {evol:.1f}%", coul, bg_pill)
                y += 52
            elif kind == "graph":
                # ("graph", valeurs, etiquettes, couleur) : mini-graphique en barres,
                # ex : CA par jour sur les 7 derniers jours, ordre chronologique.
                _, valeurs, etiquettes, coul = ligne
                if not valeurs:
                    continue
                self.create_rectangle(14, y, w - 14, y + 88, fill="white", outline=self.bd_soft)
                self.create_text(18, y + 6, text="CA par jour", font=self._font(6), fill="#64748B", anchor="nw")
                x0, x1 = 18, w - 18
                base = y + 68
                haut_max = 46
                maxi = max(valeurs) or 1
                n = len(valeurs)
                slot = (x1 - x0) / n
                larg_bar = max(6, slot * 0.6)
                f_val = self._font(6)
                f_lab = self._font(6, gras=False)
                for k, val in enumerate(valeurs):
                    cx = x0 + slot * k + slot / 2
                    hb = haut_max * (val / maxi)
                    self.create_rectangle(cx - larg_bar / 2, base - hb, cx + larg_bar / 2, base,
                                          fill=coul, outline="")
                    if hb > 14:
                        lab = self._compact(val)
                        if f_val.measure(lab) <= slot - 2:
                            self.create_text(cx, base - hb - 3, text=lab, font=f_val,
                                             fill=VIVID["dark"], anchor="s")
                    if k < len(etiquettes):
                        self.create_text(cx, base + 4, text=etiquettes[k], font=f_lab,
                                         fill="#64748B", anchor="n")
                self.create_line(x0, base, x1, base, fill="#CBD5E1")
                y += 94
            elif kind == "alerte":
                _, texte = ligne
                txt_id = self.create_text(18, y + 6, text=texte, font=self._font(8),
                                           fill="#D97706", anchor="nw", width=max(40, w - 36))
                bbox = self.bbox(txt_id)
                haut = (bbox[3] - bbox[1]) if bbox else 14
                self.create_rectangle(14, y, w - 14, y + haut + 14, fill="white", outline=self.bd_soft)
                self.tag_raise(txt_id)
                y += haut + 18
            elif kind == "texte":
                _, texte, coul = ligne
                self.create_rectangle(14, y, w - 14, y + 34, fill="white", outline=self.bd_soft)
                self.create_text(18, y + 9, text=self._couper(texte, w - 36, 9),
                                 font=self._font(9), fill=coul, anchor="nw")
                y += 38
        # La carte grandit pour son contenu (jamais coupée) : la fenêtre
        # défile si besoin au lieu d'écraser les dernières lignes.
        besoin = y + 6
        if besoin > h + 2:
            self.configure(height=besoin)

# --- RANGÉE 1 ---
if VOIR_BENEFICES:
    card_top = CarteDonnees(bottom, "🏆 Top Produits Rentables", VIVID["purple"], "#FAF5FF", "#D8B4FE")
else:
    card_top = CarteDonnees(bottom, "🏆 Top Produits Vendus", VIVID["purple"], "#FAF5FF", "#D8B4FE")
card_top.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=8)
card_last = CarteDonnees(bottom, "💳 Dernières Ventes", VIVID["blue"], "#EFF6FF", "#BFDBFE")
card_last.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
card_alert = CarteDonnees(bottom, "Articles Stock Faible", VIVID["rouge"], "#FFEAEA", "#FF9E9E")
card_alert.grid(row=0, column=2, sticky="nsew", padx=8, pady=8)
card_achats = CarteDonnees(bottom, "🛒 Derniers Achats", VIVID["orange_vif"], "#FFF3E0", "#FFB066")
card_achats.grid(row=0, column=3, sticky="nsew", padx=(8, 0), pady=8)

# --- RANGÉE 2 ---
card_7jours = CarteDonnees(bottom, "📊 Ventes 7 Derniers Jours", VIVID["forest"], "#F0FDF4", "#BBF7D0")
card_7jours.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=8)
if VOIR_BENEFICES:
    card_cats = CarteDonnees(bottom, "📂 Top Catégories", VIVID["chocolate"], "#FEFCE8", "#FEF08A")
    card_cats.grid(row=1, column=1, sticky="nsew", padx=8, pady=8)
else:
    card_cats = None
card_tendance = CarteDonnees(bottom, "📈 Tendances Ventes", VIVID["violet"], "#F5F3FF", "#DDD6FE")
card_tendance.grid(row=1, column=2, sticky="nsew", padx=8, pady=8)
card_faillite = CarteDonnees(bottom, "🚨 Santé & Risques Faillite", VIVID["jaune_vif"], "#FFFDE7", "#FFEB8A")
card_faillite.grid(row=1, column=3, sticky="nsew", padx=(8, 0), pady=8)
if not VOIR_BENEFICES:
    # Vendeur : la carte Créances prend la place de Top Catégories (colonne 1)
    card_creances = CarteDonnees(bottom, "💳 Créances Clients", VIVID["chocolate"], "#FDF2F8", "#FBCFE8")
    card_creances.grid(row=1, column=1, sticky="nsew", padx=8, pady=8)
else:
    card_creances = None

# --- Re-grillage responsive, seuils proportionnels au type d'écran ---
if VOIR_BENEFICES:
    bottom_cards = [card_top, card_last, card_alert, card_achats, card_7jours, card_cats, card_tendance, card_faillite]
else:
    bottom_cards = [card_top, card_last, card_alert, card_achats, card_7jours, card_tendance, card_faillite, card_creances]
def _regriller_bottom(e=None):
    largeur = bottom.winfo_width()
    nb = 1 if largeur < SEUIL_BOTTOM_2 else 2 if largeur < SEUIL_BOTTOM_4 else 4
    for i in range(4):
        bottom.grid_columnconfigure(i, weight=1 if i < nb else 0, minsize=0, uniform="col4")
    for idx, wdg in enumerate(bottom_cards):
        if wdg is None:
            continue
        wdg.grid(row=idx // nb, column=idx % nb, sticky="nsew", padx=8, pady=8)
    n_rows = (len(bottom_cards) + nb - 1) // nb
    for r in range(8):
        bottom.grid_rowconfigure(r, weight=1 if r < n_rows else 0)
bottom.bind("<Configure>", _regriller_bottom)

# ==========================================
# CHARGEMENT ET ACTUALISATION DES DONNÉES
# ==========================================
def load():
    try:
        conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row; cur = conn.cursor()
        today_ymd = datetime.now().strftime("%Y-%m-%d")
        today_dmy = datetime.now().strftime("%d-%m-%Y")
        today_dmy2 = datetime.now().strftime("%d/%m/%Y")

        def get_cols(table):
            try: cur.execute(f"PRAGMA table_info({table})"); return [c[1] for c in cur.fetchall()]
            except: return []

        cols_ben = get_cols("benefices")
        cols_ventes = get_cols("ventes")
        col_date_vente = next((c for c in ["date_vente","date","created_at"] if c in cols_ventes), "id")
        col_num_vente = next((c for c in ["numero_facture","numero","reference"] if c in cols_ventes), "id")

        cur.execute(f"""SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} LIKE ? OR {col_date_vente} LIKE ? OR {col_date_vente} LIKE ? OR {col_date_vente} >= ?""", (f"%{today_dmy}%", f"%{today_dmy2}%", f"%{today_ymd}%", today_ymd))
        ca_jour = cur.fetchone()[0] or 0
        cur.execute(f"""SELECT COUNT(*) FROM ventes WHERE {col_date_vente} LIKE ? OR {col_date_vente} LIKE ? OR {col_date_vente} LIKE ? OR {col_date_vente} >= ?""", (f"%{today_dmy}%", f"%{today_dmy2}%", f"%{today_ymd}%", today_ymd))
        nb_ventes_jour = cur.fetchone()[0] or 0
        try:
            cur.execute("SELECT IFNULL(SUM(reste),0) FROM ventes WHERE reste > 0")
            creances_total = cur.fetchone()[0] or 0
        except Exception:
            creances_total = 0

        cur.execute("""SELECT (SELECT COUNT(*) FROM produits), (SELECT IFNULL(SUM(stock),0) FROM produits), (SELECT IFNULL(SUM(montant),0) FROM achats), (SELECT IFNULL(SUM(montant),0) FROM ventes), (SELECT IFNULL(SUM(benefice),0) FROM benefices), (SELECT IFNULL(SUM(stock*prix_vente),0) FROM produits)""")
        r = cur.fetchone()
        ben_jour = 0
        for col in ["date_vente","date_calcul","date","created_at"]:
            if col in cols_ben:
                try:
                    cur.execute(f"SELECT IFNULL(SUM(benefice),0) FROM benefices WHERE {col} LIKE ? OR {col} LIKE ? OR {col} LIKE ? OR {col} >= ?", (f"%{today_dmy}%", f"%{today_dmy2}%", f"%{today_ymd}%", today_ymd))
                    ben_jour = cur.fetchone()[0] or 0
                    if ben_jour != 0: break
                except: pass

        # Mise à jour des Small-Boxes, rangée 1 : TOUJOURS 4 cards, dans l'ordre des configs.
        # r = (nb produits, stock, total achats, total ventes, bénéfice net, valeur stock)
        if VOIR_BENEFICES:
            vals = [
                (fmt_full(r[0]), f"{int(r[0] or 0)} articles"),
                (fmt_full(r[1]), f"{int(r[1] or 0)} unités"),
                (f"{fmt_full(r[3])} FBu", "Total encaissé"),
                (f"{fmt_full(r[4])} FBu", "Profit net"),
            ]
        else:
            vals = [
                (fmt_full(r[0]), f"{int(r[0] or 0)} articles"),
                (fmt_full(r[1]), f"{int(r[1] or 0)} unités"),
                (f"{fmt_full(r[2])} FBu", "Total dépensé"),
                (f"{fmt_full(r[3])} FBu", "Total encaissé"),
            ]
        for card_widget, (v, s) in zip(cards, vals):
            card_widget.set_val(v)
            card_widget.set_sub(s)

        # Mise à jour des cartes du jour, rangée 2 : TOUJOURS 4 cards, dans l'ordre des configs.
        # Admin : [CA, Bénéfice Jour, Ventes Jour, Valeur Stock]
        # Vendeur : [CA, Ventes Jour, Valeur Stock, Créances]
        cards_jour[0].set_val(f"{fmt_full(ca_jour)} FBu")
        cards_jour[0].set_sub(f"{int(nb_ventes_jour)} vente(s) aujourd'hui")
        if VOIR_BENEFICES:
            cards_jour[1].set_val(f"{fmt_full(ben_jour)} FBu")
            cards_jour[2].set_val(f"{int(nb_ventes_jour)}")
            cards_jour[2].set_sub("Nombre de ventes")
            cards_jour[3].set_val(f"{fmt_full(r[5])} FBu")
        else:
            cards_jour[1].set_val(f"{int(nb_ventes_jour)}")
            cards_jour[1].set_sub("Nombre de ventes")
            cards_jour[2].set_val(f"{fmt_full(r[5])} FBu")
            cards_jour[3].set_val(f"{fmt_full(creances_total)} FBu")
            cards_jour[3].set_sub("À récupérer chez les clients")

        # Les 8 cartes du bas sont des Canvas : on ne détruit plus de widgets,
        # on remplace juste leurs données ; chaque carte se redessine seule
        # à sa largeur réelle à chaque <Configure> (comme les 8 small-boxes).
        # 1. TOP PRODUITS RENTABLES (bénéfice -> Admin uniquement)
        if VOIR_BENEFICES:
            cur.execute("SELECT p.nom, IFNULL(p.unite,'pièce') as unite, SUM(b.benefice) as ben, SUM(b.quantite) as qte FROM benefices b JOIN produits p ON p.id=b.produit_id GROUP BY p.nom, p.unite ORDER BY ben DESC LIMIT 5")
            rows = cur.fetchall()
            max_ben = max([float(x["ben"] or 0) for x in rows], default=1) or 1
            card_top.set_lignes([("bar", i, f"{row['nom']} ({fmt_qte(row['qte'], row['unite'])})",
                                  float(row["ben"] or 0) / max_ben, float(row["ben"] or 0),
                                  VIVID["purple"], VIVID["purple"], "#D8B4FE")
                                 for i, row in enumerate(rows, 1)])

        # 1b. TOP PRODUITS VENDUS (Vendeur : quantités vendues, aucune marge affichée)
        if not VOIR_BENEFICES:
            try:
                cur.execute("SELECT p.nom, IFNULL(p.unite,'pièce') as unite, SUM(dv.quantite) as qte FROM detail_vente dv JOIN produits p ON p.id=dv.produit_id GROUP BY p.nom, p.unite ORDER BY qte DESC LIMIT 5")
                rows_v = cur.fetchall()
                max_qte = max([float(x["qte"] or 0) for x in rows_v], default=1) or 1
                if not rows_v:
                    card_top.set_lignes([("texte", "Aucune vente enregistrée", "#94A3B8")])
                else:
                    card_top.set_lignes([("bar", i, str(row['nom']),
                                          float(row["qte"] or 0) / max_qte, fmt_qte(row['qte'], row['unite']),
                                          VIVID["purple"], VIVID["purple"], "#D8B4FE")
                                         for i, row in enumerate(rows_v, 1)])
            except Exception as e:
                card_top.set_lignes([("texte", f"Erreur: {e}", VIVID["rouge"])])

        # 2. DERNIÈRES VENTES
        cur.execute(f"SELECT id, {col_num_vente} as num, client, montant FROM ventes ORDER BY id DESC LIMIT 5")
        card_last.set_lignes([("double", str(row['num'])[-8:], str(row['client']),
                               float(row['montant']), VIVID["blue"], "#EFF6FF")
                              for row in cur.fetchall()])

        # 3. ALERTES STOCK FAIBLE
        cur.execute("SELECT nom, stock, stock_min, IFNULL(unite,'pièce') as unite FROM produits WHERE stock <= stock_min ORDER BY stock ASC LIMIT 5")
        rows = cur.fetchall()
        if not rows:
            card_alert.set_lignes([("texte", "✓ Tous les stocks sont sains", VIVID["emerald"])])
        else:
            card_alert.set_lignes([("stock", row['nom'], row['stock'], row['stock_min'], row['unite']) for row in rows])

        # 4. DERNIERS ACHATS FOURNISSEURS
        try:
            cur.execute("SELECT a.id, a.date_achat, a.montant, f.nom as fourn FROM achats a LEFT JOIN fournisseurs f ON f.id=a.fournisseur ORDER BY a.id DESC LIMIT 5")
            achats = cur.fetchall()
            card_achats.set_lignes([("double", f"#{ach['id']} • {ach['fourn'] or 'Fournisseur'}",
                                     f"📅 {str(ach['date_achat'])[:10]}", float(ach['montant']),
                                     VIVID["amber"], "#FFFBEB") for ach in achats])
        except Exception as e:
            card_achats.set_lignes([("texte", f"Erreur: {e}", VIVID["rouge"])])

        # 5. VENTES 7 DERNIERS JOURS (AVEC DATE COMPLÈTE JJ/MM/AAAA)
        cur.execute(f"SELECT {col_date_vente} as d, id, montant, client FROM ventes ORDER BY id DESC LIMIT 150")
        ventes_raw = cur.fetchall()
        dates_dict = {}
        for v in ventes_raw:
            d = str(v["d"])[:10]
            if d not in dates_dict: dates_dict[d] = []
            dates_dict[d].append(v)
        sorted_dates = list(dates_dict.keys())[:5]
        max_total = max([sum([float(x["montant"] or 0) for x in dates_dict[d]]) for d in sorted_dates], default=1) or 1

        def formater_date_complete(d_raw):
            s_date = str(d_raw).strip()[:10]
            for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
                try:
                    return datetime.strptime(s_date, fmt).strftime("%d/%m/%Y")
                except: pass
            return s_date

        card_7jours.set_lignes([("jour", formater_date_complete(date_str), len(dates_dict[date_str]),
                                 sum([float(x["montant"] or 0) for x in dates_dict[date_str]]),
                                 sum([float(x["montant"] or 0) for x in dates_dict[date_str]]) / max_total)
                                for date_str in sorted_dates])

        # 6. TOP CATÉGORIES (bénéfice -> Admin uniquement)
        if VOIR_BENEFICES:
            try:
                cur.execute("SELECT c.nom as cat, SUM(b.benefice) as ben FROM benefices b JOIN produits p ON p.id=b.produit_id JOIN categories c ON c.id=p.categorie GROUP BY c.nom ORDER BY ben DESC LIMIT 4")
                card_cats.set_lignes([("double", str(row["cat"]), None, float(row['ben']),
                                       VIVID["chocolate"], "#FEFCE8") for row in cur.fetchall()])
            except:
                card_cats.set_lignes([("texte", "Aucune donnée", "#94A3B8")])

        # 7. TENDANCES VENTES
        ca_7j = 0
        try:
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} >= date('now','-7 days') OR {col_date_vente} LIKE ?", (f"%{datetime.now().strftime('%d-%m-%Y')}%",))
            ca_7j = cur.fetchone()[0] or 0
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} >= date('now','-14 days') AND {col_date_vente} < date('now','-7 days')")
            ca_7j_prev = cur.fetchone()[0] or 0
            evol_7 = ((ca_7j - ca_7j_prev)/ca_7j_prev*100) if ca_7j_prev else 0

            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} LIKE ? OR {col_date_vente} LIKE ?", (f"%{today_dmy}%", f"%{today_ymd}%"))
            ca_today = cur.fetchone()[0] or 0
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} LIKE ?", (f"%{(datetime.now()-timedelta(days=1)).strftime('%d-%m-%Y')}%",))
            ca_yest = cur.fetchone()[0] or 0
            evol_j = ((ca_today - ca_yest)/ca_yest*100) if ca_yest else (100 if ca_today>0 else 0)

            # Série quotidienne pour le mini-graphique : 7 derniers jours, ordre chrono
            cur.execute(f"SELECT {col_date_vente} as d, montant FROM ventes ORDER BY id DESC LIMIT 150")
            _par_jour = {}
            for _v in cur.fetchall():
                _d = str(_v["d"])[:10]
                _par_jour[_d] = _par_jour.get(_d, 0) + float(_v["montant"] or 0)
            def _cle_tri(_d):
                try:
                    return datetime.strptime(formater_date_complete(_d), "%d/%m/%Y")
                except Exception:
                    return datetime.min
            _jours_tries = sorted(_par_jour.keys(), key=_cle_tri)[-7:]
            _serie = [_par_jour[_d] for _d in _jours_tries]
            _etiquettes = [formater_date_complete(_d)[:5] for _d in _jours_tries]

            card_tendance.set_lignes([("tendance", "Aujourd'hui vs Hier", ca_today, evol_j),
                                       ("tendance", "7j vs 7j préc.", ca_7j, evol_7),
                                       ("graph", _serie, _etiquettes, VIVID["violet"])])
        except Exception as e:
            card_tendance.set_lignes([("texte", f"Erreur: {e}", VIVID["rouge"])])

        # 8. ALERTES SANTÉ FINANCIÈRE
        alertes = []
        try:
            cur.execute("SELECT IFNULL(SUM(stock*prix_achat),0) FROM produits"); stock_val_achat = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM produits WHERE stock<=0"); ruptures = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM produits WHERE stock <= stock_min"); nb_faible = cur.fetchone()[0] or 0
            cur.execute("SELECT IFNULL(SUM(reste),0) FROM ventes WHERE reste>0"); creances = cur.fetchone()[0] or 0

            if stock_val_achat < 50000: alertes.append(f"🔴 Capital: Stock {fmt_full(stock_val_achat)} FBu < 50k")
            if ruptures >= 10: alertes.append(f"🔴 Ruptures: {int(ruptures)} produits à 0")
            if nb_faible >= 10: alertes.append(f"🟠 Stock faible: {int(nb_faible)} articles")
            if creances > (ca_7j*2) and ca_7j > 0: alertes.append(f"🟠 Créances: {fmt_full(creances)} FBu impayés")
        except Exception as e: alertes.append(f"Erreur: {e}")

        if not alertes:
            card_faillite.set_lignes([("texte", "✓ Activité saine & sécurisée", VIVID["emerald"])])
        else:
            card_faillite.set_lignes([("alerte", al) for al in alertes])

        # 8b. CRÉANCES CLIENTS (Vendeur : restes à payer, sans marge)
        if not VOIR_BENEFICES:
            try:
                cur.execute("SELECT client, reste FROM ventes WHERE reste > 0 ORDER BY reste DESC LIMIT 5")
                rows_c = cur.fetchall()
                if not rows_c:
                    card_creances.set_lignes([("texte", "✓ Aucune créance en cours", VIVID["emerald"])])
                else:
                    card_creances.set_lignes([("double", str(row["client"]), None, float(row['reste']),
                                               VIVID["chocolate"], "#FDF2F8") for row in rows_c])
            except Exception as e:
                card_creances.set_lignes([("texte", f"Erreur: {e}", VIVID["rouge"])])

        conn.close()
    except Exception as e:
        print("Erreur load:", e); import traceback; traceback.print_exc()

root.after(80, load)
root.mainloop()
