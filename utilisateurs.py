import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3, hashlib, os, json, sys
from datetime import datetime

try:
    import protection
    protection.proteger()
except:
    pass

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
# Ancien nom conservé pour compatibilité
DB = DB_PATH

# ==========================================
# PALETTE OFFICIELLE ADMINLTE COULEURS VIVES
# ==========================================
BG = "#EEF2FF"
CARD = "#FFFFFF"
BORDER = "#CBD5E1"
TEXT_MAIN = "#1E1B4B"
TEXT_SOFT = "#64748B"

VIVID = {
    "blue": "#2563EB",        # AdminLTE Primary / Cyan vif
    "blue_dark": "#1D4ED8",
    "emerald": "#10B981",     # AdminLTE Success / Émeraude
    "emerald_dark": "#059669",
    "amber": "#F59E0B",       # AdminLTE Warning / Orange
    "amber_dark": "#D97706",
    "rose": "#F43F5E",        # AdminLTE Danger / Rouge
    "rose_dark": "#E11D48",
    "cyan": "#06B6D4",
    "cyan_dark": "#0891B2",
    "violet": "#8B5CF6",      # AdminLTE Indigo / Violet
    "violet_dark": "#7C3AED",
    "dark": "#1E1B4B",        # Header ardoise foncé
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "bg_app": "#EEF2FF"
}

def darken_color(hex_color, factor=0.82):
    try:
        hc = hex_color.lstrip('#')
        r, g, b = tuple(int(hc[i:i+2], 16) for i in (0, 2, 4))
        r = max(0, min(255, int(r * factor)))
        g = max(0, min(255, int(g * factor)))
        b = max(0, min(255, int(b * factor)))
        return f"#{r:02x}{g:02x}{b:02x}"
    except:
        return hex_color

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Dessine un polygone à coins arrondis par interpolation de Bézier"""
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

def hash_password(pw):
    salt = os.urandom(16).hex()
    return f"{salt}${hashlib.sha256((salt + pw).encode()).hexdigest()}"

MODULES = ["produits", "categories", "fournisseurs", "achats", "ventes", "benefices", "rapports", "utilisateurs", "depenses", "dettes", "capital"]

# ==========================================
# COMPOSANT : CARTE SMALL-BOX ADMINLTE
# ==========================================
class AdminLteSmallBox(tk.Frame):
    """Véritable Small-Box AdminLTE à fond plein vif avec icône en filigrane et footer."""
    def __init__(self, parent, title, value="0", subtitle="", icon="💰",
                 bg_color=VIVID["blue"], footer_text="Statistiques", **kwargs):
        super().__init__(parent, bg=bg_color, highlightbackground=VIVID["border"], highlightthickness=0, **kwargs)
        self.bg_color = bg_color
        footer_bg = darken_color(bg_color, 0.80)

        body = tk.Frame(self, bg=bg_color)
        body.pack(fill="both", expand=True, padx=14, pady=(10, 6))

        top_row = tk.Frame(body, bg=bg_color)
        top_row.pack(fill="x")

        self.lbl_val = tk.Label(top_row, text=value, font=("Segoe UI", 17, "bold"), bg=bg_color, fg="#FFFFFF")
        self.lbl_val.pack(side="left", anchor="w")

        tk.Label(top_row, text=icon, font=("Segoe UI", 24), bg=bg_color, fg="#FFFFFF").pack(side="right", anchor="e")

        tk.Label(body, text=title.upper(), font=("Segoe UI", 8, "bold"), bg=bg_color, fg="#EEF2FF").pack(anchor="w", pady=(2, 0))
        self.lbl_sub = tk.Label(body, text=subtitle, font=("Segoe UI", 8), bg=bg_color, fg="#E2E8F0")
        self.lbl_sub.pack(anchor="w")

        footer = tk.Frame(self, bg=footer_bg, height=22)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self.lbl_footer = tk.Label(footer, text=footer_text + "  ›", font=("Segoe UI", 7, "bold"), bg=footer_bg, fg="#FFFFFF")
        self.lbl_footer.pack(expand=True)

    def set_val(self, val, sub=""):
        self.lbl_val.config(text=str(val))
        if sub:
            self.lbl_sub.config(text=str(sub))

# ==========================================
# BOUTON MODERNE ARRONDI
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, icon="", bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"],
                 text_color="white", width=130, height=36, radius=10, font=("Segoe UI", 9, "bold"), bg_parent=VIVID["card"]):
        super().__init__(parent, width=width, height=height, bg=bg_parent, highlightthickness=0, bd=0, cursor="hand2")
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.radius = radius
        self.font = font
        self.full_text = f"{icon}  {text}".strip() if icon else text
        self.w = width
        self.h = height

        self.poly = draw_rounded_rect(self, 1, 1, width - 1, height - 1, radius=self.radius, fill=self.bg_color, outline="")
        self.txt = self.create_text(width // 2, height // 2, text=self.full_text, fill=self.text_color, font=self.font)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", lambda e: self.command() if self.command else None)

    def _on_enter(self, e):
        self.itemconfig(self.poly, fill=self.hover_color)

    def _on_leave(self, e):
        self.itemconfig(self.poly, fill=self.bg_color)

# ==========================================
# COMPOSANT PRINCIPAL : GESTION DES UTILISATEURS
# S'ouvre DANS main.py comme ventes.py (PageUtilisateurs)
# ==========================================
class PageUtilisateurs(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=BG)
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        # Connexion SQLite dédiée, propre et indépendante
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cur = self.conn.cursor()

        self.selected_id = None

        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.charger()

    # ============================================================
    # MIGRATION AUTO : crée la table utilisateurs si elle n'existe pas,
    # et ajoute les colonnes manquantes sans effacer les données.
    # Évite les erreurs "no such table / no such column".
    # ============================================================
    def _colonnes(self, table):
        try:
            self.cur.execute(f"PRAGMA table_info({table})")
            return [r[1] for r in self.cur.fetchall()]
        except:
            return []

    def _assurer_colonnes(self, table, colonnes):
        exist = self._colonnes(table)
        for nom, typ, defaut in colonnes:
            if nom not in exist:
                try:
                    self.cur.execute(f"ALTER TABLE {table} ADD COLUMN {nom} {typ} DEFAULT {defaut}")
                except Exception as e:
                    print(f"Migration {table}.{nom} impossible: {e}")
        try:
            self.conn.commit()
        except:
            pass

    def verifier_schema(self):
        # Créer la table si elle n'existe pas du tout
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS utilisateurs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom_complet TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'Vendeur',
                telephone TEXT DEFAULT '',
                permissions TEXT DEFAULT 'all',
                actif INTEGER DEFAULT 1
            )
        """)
        self.conn.commit()
        # Ajouter les colonnes manquantes sur les anciennes bases
        self._assurer_colonnes("utilisateurs", [
            ("nom_complet", "TEXT", "''"),
            ("username", "TEXT", "''"),
            ("password", "TEXT", "''"),
            ("role", "TEXT", "'Vendeur'"),
            ("telephone", "TEXT", "''"),
            ("permissions", "TEXT", "'all'"),
            ("actif", "INTEGER", "1"),
        ])

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except:
            pass
        style.configure("Treeview", rowheight=38, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure(
            "AdminLTE.Treeview",
            background="#FFFFFF",
            foreground=VIVID["dark"],
            rowheight=38,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 10),
            borderwidth=0
        )
        style.configure(
            "AdminLTE.Treeview.Heading",
            background=VIVID["dark"],
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(6, 8)
        )
        style.map(
            "AdminLTE.Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", VIVID["blue"])]
        )

    def _on_molette_form(self, event=None):
        # Garde-fou : si la page / le canvas n'existe plus, on ne fait rien
        # et on détache le bind global pour ne plus jamais être rappelé.
        try:
            if not self.winfo_exists():
                raise tk.TclError("page détruite")
            canvas = getattr(self, "_canvas_left_ref", None)
            if canvas is None or not canvas.winfo_exists():
                raise tk.TclError("canvas détruit")
            delta = getattr(event, "delta", 0) or 0
            if delta == 0:
                # Linux : Button-4 / Button-5
                return
            canvas.yview_scroll(int(-1 * (delta / 120)), "units")
        except Exception:
            try:
                self.unbind_all("<MouseWheel>")
            except Exception:
                pass

    def detruire(self):
        # Détacher la molette globale AVANT de détruire le canvas,
        # sinon le scroll dans main.py rappelle un widget mort.
        try:
            self.unbind_all("<MouseWheel>")
        except Exception:
            pass
        try:
            self.conn.close()
        except:
            pass
        self.destroy()

    def action_retour(self):
        if self.on_retour:
            self.on_retour()

    def creer_interface(self):
        # 1. EN-TÊTE SUPÉRIEUR SLATE AVEC BOUTON RETOUR (comme ventes.py)
        header = tk.Frame(self, bg=VIVID["dark"], height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        left_zone = tk.Frame(header, bg=VIVID["dark"])
        left_zone.pack(side="left", fill="y", padx=16)

        # Bouton Retour interactif
        if self.on_retour:
            btn_box = tk.Canvas(left_zone, width=175, height=36, bg=VIVID["dark"], bd=0, highlightthickness=0, cursor="hand2")
            btn_box.pack(side="left", pady=14)
            poly = draw_rounded_rect(btn_box, 1, 1, 174, 35, radius=10, fill="#312E81", outline="#334155")
            text_icon = btn_box.create_text(22, 18, text="←", fill="#60A5FA", font=("Segoe UI", 12, "bold"))
            text_lbl = btn_box.create_text(85, 18, text="Tableau de bord", fill="#F8FAFC", font=("Segoe UI", 9, "bold"))
            badge_rect = draw_rounded_rect(btn_box, 136, 6, 166, 30, radius=5, fill="#1E1B4B", outline="#475569")
            text_badge = btn_box.create_text(151, 18, text="Échap", fill="#94A3B8", font=("Segoe UI", 7, "bold"))

            def _on_enter(e):
                btn_box.itemconfig(poly, fill=VIVID["blue"], outline="#60A5FA")
                btn_box.itemconfig(text_icon, fill="#FFFFFF")
                btn_box.itemconfig(text_lbl, fill="#FFFFFF")

            def _on_leave(e):
                btn_box.itemconfig(poly, fill="#312E81", outline="#334155")
                btn_box.itemconfig(text_icon, fill="#60A5FA")
                btn_box.itemconfig(text_lbl, fill="#F8FAFC")

            btn_box.bind("<Enter>", _on_enter)
            btn_box.bind("<Leave>", _on_leave)
            btn_box.bind("<Button-1>", lambda e: self.action_retour())

            sep = tk.Frame(left_zone, bg="#334155", width=1, height=26)
            sep.pack(side="left", padx=14, pady=19)

        titre_box = tk.Frame(left_zone, bg=VIVID["dark"])
        titre_box.pack(side="left", fill="y", pady=11)
        tk.Label(titre_box, text="👥 GESTION DES UTILISATEURS", font=("Segoe UI", 13, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(titre_box, text="Création, rôles, permissions par module & blocage - Admin uniquement", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        right_zone = tk.Frame(header, bg=VIVID["dark"])
        right_zone.pack(side="right", padx=16)
        tk.Label(right_zone, text="Admin uniquement", font=("Segoe UI", 9, "bold"), bg="#312E81", fg="#60A5FA", padx=10, pady=4).pack(side="right")

        # 2. CARTES STATISTIQUES EN LIGNE ADMINLTE (couleurs vives)
        kpi_bar = tk.Frame(self, bg=BG)
        kpi_bar.pack(fill="x", padx=20, pady=(12, 4))
        for i in range(4):
            kpi_bar.columnconfigure(i, weight=1, uniform="kpi")

        self.box_total = AdminLteSmallBox(kpi_bar, "Total Utilisateurs", "0", "Comptes créés", icon="👥", bg_color=VIVID["blue"], footer_text="Registre Global")
        self.box_total.grid(row=0, column=0, padx=4, sticky="nsew")

        self.box_actifs = AdminLteSmallBox(kpi_bar, "Comptes Actifs", "0", "Peuvent se connecter", icon="✅", bg_color=VIVID["emerald"], footer_text="Comptes Actifs")
        self.box_actifs.grid(row=0, column=1, padx=4, sticky="nsew")

        self.box_bloques = AdminLteSmallBox(kpi_bar, "Comptes Bloqués", "0", "Accès suspendu", icon="🚫", bg_color=VIVID["rose"], footer_text="Comptes Bloqués")
        self.box_bloques.grid(row=0, column=2, padx=4, sticky="nsew")

        self.box_admins = AdminLteSmallBox(kpi_bar, "Admins", "0", "Accès complet", icon="🛡️", bg_color=VIVID["violet"], footer_text="Rôle Admin")
        self.box_admins.grid(row=0, column=3, padx=4, sticky="nsew")

        # 3. CORPS DIVISÉ EN DEUX COLONNES
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=10)

        # ================= FORM AVEC SCROLLBAR (GAUCHE) =================
        left_container = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=380)
        left_container.pack(side="left", fill="y", padx=(0, 12))
        left_container.pack_propagate(False)

        canvas_left = tk.Canvas(left_container, bg=CARD, highlightthickness=0)
        self._canvas_left_ref = canvas_left
        scroll_left = tk.Scrollbar(left_container, orient="vertical", command=canvas_left.yview)
        canvas_left.configure(yscrollcommand=scroll_left.set)

        scroll_left.pack(side="right", fill="y")
        canvas_left.pack(side="left", fill="both", expand=True)

        left = tk.Frame(canvas_left, bg=CARD)
        win_left = canvas_left.create_window((0, 0), window=left, anchor="nw")

        def update_scroll_left(event=None):
            canvas_left.configure(scrollregion=canvas_left.bbox("all"))
            canvas_left.itemconfig(win_left, width=canvas_left.winfo_width())

        left.bind("<Configure>", update_scroll_left)
        canvas_left.bind("<Configure>", update_scroll_left)
        # Molette sur le formulaire - CORRECTION : PAS de bind_all !
        # bind_all reste actif même après destruction de la page (main.py),
        # et Tkinter appelle alors un canvas détruit -> "invalid command name".
        # On n'active la molette que quand la souris est SUR ce canvas.
        def _on_enter_molette(e=None):
            canvas_left.bind_all("<MouseWheel>", self._on_molette_form, add="+")

        def _on_leave_molette(e=None):
            try:
                canvas_left.unbind_all("<MouseWheel>")
            except Exception:
                pass

        canvas_left.bind("<Enter>", _on_enter_molette)
        canvas_left.bind("<Leave>", _on_leave_molette)
        left.bind("<Enter>", _on_enter_molette)
        left.bind("<Leave>", _on_leave_molette)
        self._molette_active = True

        # Contenu fiche
        tk.Label(left, text="FICHE UTILISATEUR", font=("Segoe UI", 11, "bold"), bg=CARD, fg=TEXT_MAIN).pack(anchor="w", padx=18, pady=(15, 10))

        def field(parent, label):
            tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=18, pady=(10, 2))
            e = tk.Entry(parent, font=("Segoe UI", 11), bg="#F8FAFC", bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
            e.pack(fill="x", padx=18, ipady=8)
            return e

        self.txtNom = field(left, "Nom complet *")
        self.txtUsername = field(left, "Username *")
        self.txtPhone = field(left, "Téléphone")
        self.txtPass = field(left, "Mot de passe (laisser vide pour garder)")
        self.txtPass.config(show="•")

        tk.Label(left, text="Rôle *", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=18, pady=(10, 2))
        self.comboRole = ttk.Combobox(left, values=["Admin", "Vendeur", "Gestionnaire"], state="readonly", font=("Segoe UI", 11))
        self.comboRole.pack(fill="x", padx=18, pady=2)
        self.comboRole.set("Vendeur")

        tk.Label(left, text="Permissions", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=18, pady=(12, 5))
        perm_frame = tk.Frame(left, bg=CARD)
        perm_frame.pack(fill="x", padx=18)
        self.vars_perm = {}
        for mod in MODULES:
            var = tk.BooleanVar(value=True)
            tk.Checkbutton(perm_frame, text=mod.capitalize(), variable=var, font=("Segoe UI", 9), bg=CARD, anchor="w").pack(anchor="w", pady=1)
            self.vars_perm[mod] = var

        self.comboRole.bind("<<ComboboxSelected>>", self.set_perms_from_role)

        btns = tk.Frame(left, bg=CARD)
        btns.pack(fill="x", padx=18, pady=15)

        # Boutons vifs AdminLTE - même ordre et mêmes couleurs que ton code, en RoundedButton
        RoundedButton(btns, "Ajouter", command=self.ajouter, icon="＋", bg_color=VIVID["emerald"], hover_color=VIVID["emerald_dark"],
                      width=320, height=38, radius=8, bg_parent=CARD).pack(fill="x", pady=3)
        RoundedButton(btns, "Modifier", command=self.modifier, icon="✎", bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"],
                      width=320, height=38, radius=8, bg_parent=CARD).pack(fill="x", pady=3)
        RoundedButton(btns, "Bloquer / Débloquer", command=self.toggle_actif, icon="🚫", bg_color=VIVID["amber"], hover_color=VIVID["amber_dark"],
                      width=320, height=38, radius=8, bg_parent=CARD).pack(fill="x", pady=3)
        RoundedButton(btns, "Supprimer", command=self.supprimer, icon="🗑", bg_color=VIVID["rose"], hover_color=VIVID["rose_dark"],
                      width=320, height=38, radius=8, bg_parent=CARD).pack(fill="x", pady=3)
        RoundedButton(btns, "Vider", command=self.vider, icon="↺", bg_color="#64748B", hover_color="#475569",
                      width=320, height=38, radius=8, bg_parent=CARD).pack(fill="x", pady=3)

        # DROITE - TABLE
        right = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)

        top_r = tk.Frame(right, bg=CARD)
        top_r.pack(fill="x", padx=12, pady=10)
        tk.Label(top_r, text="Liste des utilisateurs", font=("Segoe UI", 12, "bold"), bg=CARD, fg=TEXT_MAIN).pack(side="left")
        tk.Label(top_r, text="Clique sur une ligne", font=("Segoe UI", 9), bg=CARD, fg=TEXT_SOFT).pack(side="right")

        # Recherche rapide
        search_frame = tk.Frame(right, bg=CARD)
        search_frame.pack(fill="x", padx=12, pady=(0, 6))
        tk.Label(search_frame, text="🔍", font=("Segoe UI", 10), bg=CARD).pack(side="left", padx=(0, 4))
        self.txtRecherche = tk.Entry(search_frame, font=("Segoe UI", 10), bg="#F8FAFC", bd=0, highlightbackground=BORDER, highlightthickness=1)
        self.txtRecherche.pack(side="left", fill="x", expand=True, ipady=5)
        self.txtRecherche.bind("<KeyRelease>", lambda e: self.charger())

        cols = ("ID", "Nom complet", "Username", "Rôle", "Téléphone", "Statut")
        self.table = ttk.Treeview(right, columns=cols, show="headings", style="AdminLTE.Treeview")
        for c in cols:
            self.table.heading(c, text=c)
        self.table.column("ID", width=50, anchor="center")
        self.table.column("Nom complet", width=200)
        self.table.column("Username", width=120)
        self.table.column("Rôle", width=110, anchor="center")
        self.table.column("Téléphone", width=120)
        self.table.column("Statut", width=100, anchor="center")
        self.table.pack(fill="both", expand=True, padx=10, pady=10)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        self.table.bind("<Double-1>", self.selection)

        # Références pour les méthodes (compatibilité avec l'ancien code)
        self.table_ref = self.table

    # ================= LOGIQUE MÉTIER (inchangée) =================
    def set_perms_from_role(self, e=None):
        role = self.comboRole.get()
        if role == "Admin":
            for v in self.vars_perm.values():
                v.set(True)
        elif role == "Vendeur":
            for k, v in self.vars_perm.items():
                v.set(k in ["produits", "ventes", "achats"])
        else:
            for k, v in self.vars_perm.items():
                v.set(k not in ["utilisateurs", "benefices"])

    def vider(self, clear_selection=True):
        self.selected_id = None
        for e in [self.txtNom, self.txtUsername, self.txtPhone, self.txtPass]:
            e.delete(0, tk.END)
        self.comboRole.set("Vendeur")
        if clear_selection:
            try:
                self.table.selection_remove(self.table.selection())
            except:
                pass
        self.set_perms_from_role()

    def charger(self):
        self.table.delete(*self.table.get_children())
        try:
            filtre = ""
            params = []
            if hasattr(self, "txtRecherche") and self.txtRecherche.get().strip():
                q = f"%{self.txtRecherche.get().strip().lower()}%"
                filtre = "WHERE LOWER(nom_complet) LIKE ? OR LOWER(username) LIKE ? OR LOWER(role) LIKE ?"
                params = [q, q, q]
            self.cur.execute(f"SELECT id, nom_complet, username, role, telephone, actif FROM utilisateurs {filtre} ORDER BY role DESC, nom_complet", params)
            rows = self.cur.fetchall()
            for row in rows:
                actif = "✅ Actif" if row[5] == 1 else "❌ Bloqué"
                self.table.insert("", tk.END, values=(row[0], row[1], row[2], row[3], row[4] or "", actif))
            # Statistiques pour les Small-Boxes
            total = len(rows)
            actifs = sum(1 for r in rows if r[5] == 1)
            bloques = total - actifs
            admins = sum(1 for r in rows if str(r[3]).lower() == "admin")
            self.box_total.set_val(str(total), "Comptes créés")
            self.box_actifs.set_val(str(actifs), "Peuvent se connecter")
            self.box_bloques.set_val(str(bloques), "Accès suspendu")
            self.box_admins.set_val(str(admins), "Accès complet")
        except Exception as e:
            print("charger utilisateurs:", e)

    def selection(self, e=None):
        if not self.table.selection():
            return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.selected_id = vals[0]
        self.cur.execute("SELECT nom_complet, username, telephone, role, permissions FROM utilisateurs WHERE id=?", (self.selected_id,))
        r = self.cur.fetchone()
        if not r:
            return
        # Ne pas clear la selection ici
        self.vider(clear_selection=False)
        self.selected_id = vals[0]
        self.txtNom.insert(0, r[0])
        self.txtUsername.insert(0, r[1])
        self.txtPhone.insert(0, r[2] or "")
        self.comboRole.set(r[3])
        try:
            perms = json.loads(r[4]) if r[4] and r[4] != "all" else {m: True for m in MODULES}
            if r[4] == "all":
                perms = {m: True for m in MODULES}
            for k, v in perms.items():
                if k in self.vars_perm:
                    self.vars_perm[k].set(bool(v))
        except:
            pass

    def ajouter(self):
        if not self.txtNom.get().strip() or not self.txtUsername.get().strip() or not self.txtPass.get().strip():
            messagebox.showwarning("Champs", "Nom, username et mot de passe obligatoires")
            return
        perms = {k: v.get() for k, v in self.vars_perm.items()}
        perm_json = "all" if all(perms.values()) else json.dumps(perms)
        try:
            self.cur.execute("INSERT INTO utilisateurs (nom_complet, username, password, role, telephone, permissions) VALUES (?,?,?,?,?,?)",
                             (self.txtNom.get().strip(), self.txtUsername.get().strip().lower(), hash_password(self.txtPass.get().strip()), self.comboRole.get(), self.txtPhone.get().strip(), perm_json))
            self.conn.commit()
            self.charger()
            self.vider()
            messagebox.showinfo("OK", "Utilisateur créé ✓")
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Username existe déjà")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def modifier(self):
        if self.selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne un utilisateur dans la table")
            return
        if not self.txtNom.get().strip() or not self.txtUsername.get().strip():
            messagebox.showwarning("Champs", "Nom et username obligatoires")
            return
        perms = {k: v.get() for k, v in self.vars_perm.items()}
        perm_json = "all" if all(perms.values()) else json.dumps(perms)
        try:
            if self.txtPass.get().strip():
                self.cur.execute("UPDATE utilisateurs SET nom_complet=?, username=?, password=?, role=?, telephone=?, permissions=? WHERE id=?",
                                 (self.txtNom.get().strip(), self.txtUsername.get().strip().lower(), hash_password(self.txtPass.get().strip()), self.comboRole.get(), self.txtPhone.get().strip(), perm_json, self.selected_id))
            else:
                self.cur.execute("UPDATE utilisateurs SET nom_complet=?, username=?, role=?, telephone=?, permissions=? WHERE id=?",
                                 (self.txtNom.get().strip(), self.txtUsername.get().strip().lower(), self.comboRole.get(), self.txtPhone.get().strip(), perm_json, self.selected_id))
            self.conn.commit()
            self.charger()
            self.vider()
            messagebox.showinfo("OK", "Modifié ✓")
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Username existe déjà")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def supprimer(self):
        if self.selected_id is None:
            if not self.table.selection():
                return
            self.selected_id = self.table.item(self.table.selection()[0])["values"][0]
        nom = self.txtNom.get() or "cet utilisateur"
        if not messagebox.askyesno("Supprimer", f"Supprimer {nom}?"):
            return
        if self.selected_id == 1:
            messagebox.showerror("Bloqué", "Impossible de supprimer l'admin principal")
            return
        self.cur.execute("DELETE FROM utilisateurs WHERE id=?", (self.selected_id,))
        self.conn.commit()
        self.charger()
        self.vider()

    def toggle_actif(self):
        if self.selected_id is None:
            if not self.table.selection():
                return
            self.selected_id = self.table.item(self.table.selection()[0])["values"][0]
        self.cur.execute("SELECT actif FROM utilisateurs WHERE id=?", (self.selected_id,))
        row = self.cur.fetchone()
        if not row:
            return
        actif = row[0]
        self.cur.execute("UPDATE utilisateurs SET actif=? WHERE id=?", (0 if actif == 1 else 1, self.selected_id))
        self.conn.commit()
        self.charger()
        self.vider()

# Alias multi-import
PageUtilisateur = PageUtilisateurs
PageUser = PageUtilisateurs

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Gestion Utilisateurs - Admin")
    fenetre.geometry("1150x680")
    fenetre.configure(bg=BG)
    fenetre.state('zoomed')

    app = PageUtilisateurs(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
