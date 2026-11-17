import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import random, sys, os, sqlite3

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

# ==========================================
# PALETTE OFFICIELLE ADMINLTE COULEURS VIVES
# (identique à ventes.py / utilisateurs.py / main.py)
# ==========================================
VIVID = {
    "blue": "#0284C7",        # AdminLTE Primary / Cyan vif
    "blue_hover": "#0369A1",  # = blue_dark
    "blue_dark": "#0369A1",
    "emerald": "#16A34A",     # AdminLTE Success / Émeraude
    "emerald_hover": "#15803D",
    "emerald_dark": "#15803D",
    "orange": "#EA580C",      # AdminLTE Warning / Orange (ex-"amber")
    "orange_hover": "#C2410C",
    "amber": "#EA580C",
    "amber_dark": "#C2410C",
    "red": "#DC2626",         # AdminLTE Danger / Rouge (ex-"rose")
    "red_hover": "#B91C1C",
    "rose": "#DC2626",
    "rose_dark": "#B91C1C",
    "indigo": "#7C3AED",      # AdminLTE Indigo / Violet (ex-"violet")
    "indigo_hover": "#6D28D9",
    "violet": "#7C3AED",
    "violet_dark": "#6D28D9",
    "cyan": "#0891B2",
    "cyan_dark": "#0E7490",
    "dark": "#0F172A",        # Header ardoise foncé
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "bg_app": "#F1F5F9",
}

PASTEL = {
    # Fond clair + bordure + texte foncé, déclinés de la palette AdminLTE
    "blue":    {"bg": "#E0F2FE", "bd": "#7DD3FC", "fg": "#0369A1"},
    "emerald": {"bg": "#DCFCE7", "bd": "#86EFAC", "fg": "#15803D"},
    "orange":  {"bg": "#FFEDD5", "bd": "#FDBA74", "fg": "#C2410C"},
    "red":     {"bg": "#FEE2E2", "bd": "#FCA5A5", "fg": "#B91C1C"},
    "indigo":  {"bg": "#EDE9FE", "bd": "#C4B5FD", "fg": "#6D28D9"},
}

def fmt_num(val):
    try:
        v = float(val or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ")
    except:
        return "0"

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Dessine un rectangle à coins arrondis parfaits sur un Canvas Tkinter"""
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
# WIDGET 1 : CHAMP DE SAISIE À BORDS ARRONDIS
# ==========================================
class RoundedEntry(tk.Frame):
    def __init__(self, parent, bg_parent="white", entry_bg="#F1F5F9",
                 border_color="#CBD5E1", focus_color="#0284C7", radius=10, height=36,
                 font=("Segoe UI", 9), **kwargs):
        super().__init__(parent, bg=bg_parent)
        self.border_color = border_color
        self.focus_color = focus_color
        self.entry_bg = entry_bg
        self.radius = radius
        self.h = height

        self.canvas = tk.Canvas(self, bg=bg_parent, height=self.h, highlightthickness=0, bd=0)
        self.canvas.pack(fill="x", expand=True)

        self.entry = tk.Entry(self.canvas, bg=entry_bg, fg="#0F172A", relief="flat", bd=0,
                              font=font, insertbackground=focus_color, **kwargs)
        self.rect_id = None
        self.win_id = None

        self.canvas.bind("<Configure>", self._redraw)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def _redraw(self, event=None):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w <= 1 or h <= 1:
            return
        self.canvas.delete("all")
        self.rect_id = draw_rounded_rect(self.canvas, 2, 2, w - 3, h - 3,
                                         radius=self.radius, fill=self.entry_bg,
                                         outline=self.border_color, width=1)
        self.win_id = self.canvas.create_window(12, h // 2, window=self.entry, anchor="w", width=max(10, w - 24))

    def _on_focus_in(self, e):
        if self.rect_id:
            self.canvas.itemconfig(self.rect_id, outline=self.focus_color, width=2)

    def _on_focus_out(self, e):
        if self.rect_id:
            self.canvas.itemconfig(self.rect_id, outline=self.border_color, width=1)

    def get(self):
        return self.entry.get()

    def delete(self, *args):
        self.entry.delete(*args)

    def insert(self, *args):
        self.entry.insert(*args)

    def bind(self, *args, **kwargs):
        self.entry.bind(*args, **kwargs)

# ==========================================
# WIDGET 2 : BOUTON SAAS À BORDS ARRONDIS
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, bg_color=VIVID["blue"], hover_color=VIVID["blue_hover"],
                 fg_color="white", radius=10, height=36, width=140, font=("Segoe UI", 9, "bold"),
                 icon="", bg_parent="#F1F5F9", **kwargs):
        super().__init__(parent, width=width, height=height, bg=bg_parent, highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.icon = icon
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.fg_color = fg_color
        self.radius = radius
        self.font = font
        self.rect = None

        self.bind("<Configure>", self._draw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", lambda e: self.command() if self.command else None)

    def _draw(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return
        self.delete("all")
        self.rect = draw_rounded_rect(self, 2, 2, w - 3, h - 3, radius=self.radius, fill=self.bg_color, outline="")
        full_text = f"{self.icon} {self.text}".strip()
        self.create_text(w // 2, h // 2, text=full_text, fill=self.fg_color, font=self.font)

    def _on_enter(self, e):
        if self.rect:
            self.itemconfig(self.rect, fill=self.hover_color)

    def _on_leave(self, e):
        if self.rect:
            self.itemconfig(self.rect, fill=self.bg_color)

# ==========================================
# CLASSE PRINCIPALE : PAGE PRODUITS
# ==========================================
class PageProduits(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg="#F1F5F9")
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()

        self.categories_dict = {}
        self.fournisseurs_dict = {}
        self.filtre_actif = "TOUS"

        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.charger_categories()
        self.charger_fournisseurs()
        self.vider()
        self.charger()

    def verifier_schema(self):
        try:
            self.cur.execute("SELECT unite FROM produits LIMIT 1")
        except:
            self.cur.execute("ALTER TABLE produits ADD COLUMN unite TEXT DEFAULT 'pièce'")
            self.conn.commit()

        try:
            self.cur.execute("SELECT unite FROM unites LIMIT 1")
            self.cur.execute("SELECT nom FROM unites ORDER BY nom")
            self.UNITES_LIST = [r[0] for r in self.cur.fetchall()]
        except:
            self.UNITES_LIST = ["pièce", "kg", "g", "litre", "m", "boîte", "carton", "sachet", "paquet", "bouteille", "rouleau", "autre"]

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except:
            pass

        style.configure(
            "Color.Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            rowheight=34,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9),
            borderwidth=0
        )
        style.configure(
            "Color.Treeview.Heading",
            background="#0F172A",
            foreground="#FFFFFF",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(8, 10)
        )
        style.map(
            "Color.Treeview",
            background=[("selected", "#E0F2FE")],
            foreground=[("selected", "#0369A1")]
        )
        style.configure("Rounded.TCombobox", fieldbackground="#F1F5F9", padding=4)

    def detruire(self):
        try:
            self.conn.close()
        except:
            pass
        self.destroy()

    def action_retour(self):
        if self.on_retour:
            self.on_retour()

    def creer_interface(self):
        # 1. HEADER MODERNE AVEC BOUTON RETOUR ARRONDI
        header = tk.Frame(self, bg=VIVID["dark"], height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        h_inner = tk.Frame(header, bg=VIVID["dark"])
        h_inner.pack(fill="both", expand=True, padx=20)

        if self.on_retour:
            btn_retour = RoundedButton(
                h_inner, text="Tableau de bord", icon="←", command=self.action_retour,
                bg_color="#1E293B", hover_color=VIVID["blue"], fg_color="#F1F5F9",
                radius=14, height=36, width=160, bg_parent=VIVID["dark"]
            )
            btn_retour.pack(side="left", pady=14)
            tk.Frame(h_inner, bg="#334155", width=1, height=26).pack(side="left", padx=16, pady=18)

        t_box = tk.Frame(h_inner, bg=VIVID["dark"])
        t_box.pack(side="left", fill="y", pady=12)
        tk.Label(t_box, text="GESTION DU CATALOGUE & INVENTAIRE", font=("Segoe UI", 11, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Suivi des stocks en direct • Alertes réapprovisionnement • Tarification", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        # CONTENEUR PRINCIPAL
        container = tk.Frame(self, bg="#F1F5F9")
        container.pack(fill="both", expand=True, padx=20, pady=12)

        # 2. CARTES KPI AVEC CONTOURS ARRONDIS ET COULEURS VIVES
        kpi_row = tk.Frame(container, bg="#F1F5F9")
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        def creer_carte_kpi(col, titre, sub, icon, key):
            p = PASTEL[key]
            v = VIVID[key]
            card_canvas = tk.Canvas(kpi_row, height=80, bg="#F1F5F9", highlightthickness=0, bd=0)
            card_canvas.grid(row=0, column=col, sticky="nsew", padx=5)

            def redraw_card(event=None):
                w = card_canvas.winfo_width()
                h = card_canvas.winfo_height()
                if w <= 1: return
                card_canvas.delete("bg_shape")
                draw_rounded_rect(card_canvas, 2, 2, w - 3, h - 3, radius=14, fill=p["bg"], outline=p["bd"], tags="bg_shape")

            card_canvas.bind("<Configure>", redraw_card)

            inner = tk.Frame(card_canvas, bg=p["bg"])
            card_canvas.create_window(14, 10, window=inner, anchor="nw")

            top_f = tk.Frame(inner, bg=p["bg"]); top_f.pack(fill="x", anchor="w")
            tk.Label(top_f, text=f"{icon} {titre.upper()}", font=("Segoe UI", 8, "bold"), bg=p["bg"], fg=v).pack(side="left")

            lbl_val = tk.Label(inner, text="0", font=("Segoe UI", 16, "bold"), bg=p["bg"], fg="#0F172A")
            lbl_val.pack(anchor="w", pady=(2, 0))

            tk.Label(inner, text=sub, font=("Segoe UI", 7), bg=p["bg"], fg="#64748B").pack(anchor="w")
            return lbl_val

        self.kpi_total = creer_carte_kpi(0, "Total Produits", "Articles référencés", "📦", "blue")
        self.kpi_valeur = creer_carte_kpi(1, "Valeur Stock Vente", "Estimation au prix de vente", "💰", "emerald")
        self.kpi_faible = creer_carte_kpi(2, "Stock Faible", "Sous le seuil d'alerte", "⚠", "orange")
        self.kpi_rupture = creer_carte_kpi(3, "Rupture de Stock", "Réapprovisionnement requis", "🚨", "red")

        # 3. FICHE PRODUIT AVEC CHAMPS EN BORDURES ARRONDIES
        form_card = tk.Frame(container, bg="white", highlightbackground="#CBD5E1", highlightthickness=1)
        form_card.pack(fill="x", pady=(0, 12))

        f_top = tk.Frame(form_card, bg="#F1F5F9", padx=16, pady=8, highlightbackground="#CBD5E1", highlightthickness=1)
        f_top.pack(fill="x")
        tk.Label(f_top, text="📝 FICHE PRODUIT", font=("Segoe UI", 9, "bold"), bg="#F1F5F9", fg="#0F172A").pack(side="left")
        self.lbl_mode = tk.Label(f_top, text="● Nouveau Produit", font=("Segoe UI", 8, "bold"), bg=PASTEL["blue"]["bg"], fg=VIVID["blue"], padx=8, pady=2)
        self.lbl_mode.pack(side="left", padx=10)

        f_body = tk.Frame(form_card, bg="white", padx=14, pady=10)
        f_body.pack(fill="x")
        f_body.grid_columnconfigure((0, 1, 2), weight=1, uniform="col")

        # COLONNE 1 : IDENTITÉ (BLEU)
        b1 = tk.Frame(f_body, bg="white", padx=8); b1.grid(row=0, column=0, sticky="nsew")
        tag1 = tk.Frame(b1, bg=PASTEL["blue"]["bg"], padx=8, pady=2); tag1.pack(anchor="w", pady=(0, 6))
        tk.Label(tag1, text="🏷 IDENTITÉ DU PRODUIT", font=("Segoe UI", 7, "bold"), bg=PASTEL["blue"]["bg"], fg=VIVID["blue"]).pack()

        tk.Label(b1, text="Référence Produit", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        self.txtReference = RoundedEntry(b1, bg_parent="white", radius=10, height=34)
        self.txtReference.pack(fill="x", pady=(2, 6))

        tk.Label(b1, text="Nom de l'article *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["red"]).pack(anchor="w")
        self.txtNom = RoundedEntry(b1, bg_parent="white", focus_color=VIVID["blue"], radius=10, height=34)
        self.txtNom.pack(fill="x", pady=(2, 6))

        tk.Label(b1, text="Catégorie", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        f_cat_wrap = tk.Frame(b1, bg="#F1F5F9", highlightbackground="#CBD5E1", highlightthickness=1)
        f_cat_wrap.pack(fill="x", pady=(2, 4))
        self.comboCategorie = ttk.Combobox(f_cat_wrap, state="readonly", style="Rounded.TCombobox")
        self.comboCategorie.pack(fill="x", ipady=3)

        # COLONNE 2 : TARIFICATION & MARGE (VERT)
        b2 = tk.Frame(f_body, bg="white", padx=8); b2.grid(row=0, column=1, sticky="nsew")
        tag2 = tk.Frame(b2, bg=PASTEL["emerald"]["bg"], padx=8, pady=2); tag2.pack(anchor="w", pady=(0, 6))
        tk.Label(tag2, text="💰 TARIFICATION & RENTABILITÉ", font=("Segoe UI", 7, "bold"), bg=PASTEL["emerald"]["bg"], fg=VIVID["emerald"]).pack()

        tk.Label(b2, text="Prix d'Achat (FBu) *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["red"]).pack(anchor="w")
        self.txtAchat = RoundedEntry(b2, bg_parent="white", focus_color=VIVID["emerald"], radius=10, height=34)
        self.txtAchat.pack(fill="x", pady=(2, 6))

        tk.Label(b2, text="Prix de Vente (FBu) *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["red"]).pack(anchor="w")
        self.txtVente = RoundedEntry(b2, bg_parent="white", focus_color=VIVID["emerald"], radius=10, height=34)
        self.txtVente.pack(fill="x", pady=(2, 6))

        tk.Label(b2, text="Marge Commerciale en direct", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        self.badge_marge_canvas = tk.Canvas(b2, bg="white", height=34, highlightthickness=0, bd=0)
        self.badge_marge_canvas.pack(fill="x", pady=(2, 4))

        def redraw_marge_badge(event=None):
            w = self.badge_marge_canvas.winfo_width()
            if w <= 1: return
            self.badge_marge_canvas.delete("all")
            draw_rounded_rect(self.badge_marge_canvas, 1, 1, w - 2, 32, radius=8, fill=self.marge_bg, outline=self.marge_bd)
            self.badge_marge_canvas.create_text(w // 2, 16, text=self.marge_text, fill=self.marge_fg, font=("Segoe UI", 8, "bold"))

        self.marge_bg = PASTEL["emerald"]["bg"]
        self.marge_bd = PASTEL["emerald"]["bd"]
        self.marge_fg = VIVID["emerald"]
        self.marge_text = "Marge: 0 FBu (0%)"
        self.badge_marge_canvas.bind("<Configure>", redraw_marge_badge)

        # COLONNE 3 : STOCK & CONDITIONNEMENT (ORANGE)
        b3 = tk.Frame(f_body, bg="white", padx=8); b3.grid(row=0, column=2, sticky="nsew")
        tag3 = tk.Frame(b3, bg=PASTEL["orange"]["bg"], padx=8, pady=2); tag3.pack(anchor="w", pady=(0, 6))
        tk.Label(tag3, text="📦 GESTION DU STOCK", font=("Segoe UI", 7, "bold"), bg=PASTEL["orange"]["bg"], fg=VIVID["orange"]).pack()

        tk.Label(b3, text="Fournisseur", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        f_four_wrap = tk.Frame(b3, bg="#F1F5F9", highlightbackground="#CBD5E1", highlightthickness=1)
        f_four_wrap.pack(fill="x", pady=(2, 6))
        self.comboFournisseur = ttk.Combobox(f_four_wrap, state="readonly", style="Rounded.TCombobox")
        self.comboFournisseur.pack(fill="x", ipady=3)

        # Ligne triple : Stock Initial | Stock Min | Unité
        f_srow = tk.Frame(b3, bg="white")
        f_srow.pack(fill="x", pady=2)

        s1 = tk.Frame(f_srow, bg="white"); s1.pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Label(s1, text="Stock Initial", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        self.txtStock = RoundedEntry(s1, bg_parent="white", entry_bg="#E0F2FE", border_color="#7DD3FC", radius=8, height=34)
        self.txtStock.pack(fill="x", pady=(2, 0))

        s2 = tk.Frame(f_srow, bg="white"); s2.pack(side="left", fill="x", expand=True, padx=3)
        tk.Label(s2, text="Stock Min", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        self.txtStockMin = RoundedEntry(s2, bg_parent="white", entry_bg="#FFEDD5", border_color="#FDBA74", radius=8, height=34)
        self.txtStockMin.pack(fill="x", pady=(2, 0))

        s3 = tk.Frame(f_srow, bg="white"); s3.pack(side="left", fill="x", expand=True, padx=(3, 0))
        tk.Label(s3, text="Unité", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        f_u_wrap = tk.Frame(s3, bg="#F1F5F9", highlightbackground="#CBD5E1", highlightthickness=1)
        f_u_wrap.pack(fill="x", pady=(2, 0))
        self.comboUnite = ttk.Combobox(f_u_wrap, state="readonly", values=self.UNITES_LIST, style="Rounded.TCombobox")
        self.comboUnite.pack(fill="x", ipady=3)

        # BARRE D'ACTIONS AVEC BOUTONS ARRONDIS
        btn_bar = tk.Frame(form_card, bg="#F1F5F9", padx=16, pady=10, highlightbackground="#CBD5E1", highlightthickness=1)
        btn_bar.pack(fill="x")

        RoundedButton(btn_bar, "Nouveau Produit", icon="＋", command=self.ajouter,
                      bg_color=VIVID["blue"], hover_color=VIVID["blue_hover"], radius=10, width=150).pack(side="left", padx=4)

        RoundedButton(btn_bar, "Modifier Fiche", icon="✓", command=self.modifier,
                      bg_color=VIVID["indigo"], hover_color=VIVID["indigo_hover"], radius=10, width=140).pack(side="left", padx=4)

        RoundedButton(btn_bar, "Actualiser Prix", icon="💰", command=self.maj_prix,
                      bg_color=VIVID["orange"], hover_color=VIVID["orange_hover"], radius=10, width=140).pack(side="left", padx=4)

        RoundedButton(btn_bar, "Supprimer", icon="🗑", command=self.supprimer,
                      bg_color=VIVID["red"], hover_color=VIVID["red_hover"], radius=10, width=120).pack(side="left", padx=4)

        RoundedButton(btn_bar, "Vider", icon="↺", command=self.vider,
                      bg_color="#CBD5E1", hover_color="#94A3B8", fg_color="#334155", radius=10, width=100).pack(side="left", padx=4)

        # 4. TABLEAU DE DONNÉES AVEC ONGLETS ARRONDIS ET RECHERCHE
        table_card = tk.Frame(container, bg="white", highlightbackground="#CBD5E1", highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        tb = tk.Frame(table_card, bg="white", padx=14, pady=10)
        tb.pack(fill="x")

        # Filtres rapides Pills arrondis
        self.pills = {}
        items_pills = [
            ("TOUS", "Tous les produits", "blue"),
            ("DISPO", "● En stock", "emerald"),
            ("FAIBLE", "▲ Stock Faible", "orange"),
            ("RUPTURE", "✖ Ruptures", "red")
        ]
        for code, label, key in items_pills:
            btn = tk.Button(tb, text=label, font=("Segoe UI", 8, "bold"), bd=0, padx=12, pady=5, cursor="hand2",
                            command=lambda c=code: self.changer_filtre(c))
            btn.pack(side="left", padx=3)
            self.pills[code] = (btn, key)
        self.update_pills()

        # Champ recherche arrondi
        sbox = tk.Frame(tb, bg="white")
        sbox.pack(side="right")
        tk.Label(sbox, text="🔍", bg="white", fg=VIVID["blue"], font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
        self.txtRecherche = RoundedEntry(sbox, bg_parent="white", entry_bg="#F1F5F9", border_color="#7DD3FC",
                                         focus_color=VIVID["blue"], radius=12, height=34, width=24)
        self.txtRecherche.pack(side="left")

        # Treeview moderne
        tree_f = tk.Frame(table_card, bg="white")
        tree_f.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        colonnes = ("ID", "Ref", "Nom", "Catégorie", "Fournisseur", "Achat", "Vente", "Marge", "Stock", "Unité", "Statut")
        self.table = ttk.Treeview(tree_f, columns=colonnes, show="headings", style="Color.Treeview", height=12)

        self.table.heading("ID", text="#")
        self.table.heading("Ref", text="RÉFÉRENCE")
        self.table.heading("Nom", text="ARTICLE")
        self.table.heading("Catégorie", text="CATÉGORIE")
        self.table.heading("Fournisseur", text="FOURNISSEUR")
        self.table.heading("Achat", text="P. ACHAT")
        self.table.heading("Vente", text="P. VENTE")
        self.table.heading("Marge", text="MARGE")
        self.table.heading("Stock", text="STOCK")
        self.table.heading("Unité", text="UNITÉ")
        self.table.heading("Statut", text="STATUT")

        self.table.column("ID", width=40, anchor="center")
        self.table.column("Ref", width=110, anchor="w")
        self.table.column("Nom", width=220, anchor="w")
        self.table.column("Catégorie", width=110, anchor="w")
        self.table.column("Fournisseur", width=120, anchor="w")
        self.table.column("Achat", width=90, anchor="e")
        self.table.column("Vente", width=90, anchor="e")
        self.table.column("Marge", width=85, anchor="e")
        self.table.column("Stock", width=70, anchor="center")
        self.table.column("Unité", width=65, anchor="center")
        self.table.column("Statut", width=110, anchor="center")

        self.table.tag_configure("rupture", background="#FEE2E2", foreground=VIVID["red"])
        self.table.tag_configure("faible", background="#FFEDD5", foreground=VIVID["orange"])
        self.table.tag_configure("ok", background="#FFFFFF", foreground="#0F172A")

        scroll = ttk.Scrollbar(tree_f, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.txtAchat.bind("<KeyRelease>", self.calcul_marge)
        self.txtVente.bind("<KeyRelease>", self.calcul_marge)
        self.txtRecherche.bind("<KeyRelease>", lambda e: self.charger())
        self.table.bind("<<TreeviewSelect>>", self.selection)

    def changer_filtre(self, code):
        self.filtre_actif = code
        self.update_pills()
        self.charger()

    def update_pills(self):
        for code, (btn, key) in self.pills.items():
            p = PASTEL[key]
            v = VIVID[key]
            if code == self.filtre_actif:
                btn.config(bg=p["bg"], fg=v, highlightbackground=p["bd"], highlightthickness=1)
            else:
                btn.config(bg="#FFFFFF", fg="#64748B", highlightthickness=0)

    def generer_reference(self):
        return f"PRD-{datetime.now().strftime('%y%m%d')}-{random.randint(100,999)}"

    def charger_categories(self):
        self.cur.execute("SELECT id, nom FROM categories ORDER BY nom")
        data = self.cur.fetchall()
        self.categories_dict.clear()
        for id_, nom in data:
            self.categories_dict[nom] = id_
        self.comboCategorie["values"] = list(self.categories_dict.keys())

    def charger_fournisseurs(self):
        self.cur.execute("SELECT id, nom FROM fournisseurs ORDER BY nom")
        data = self.cur.fetchall()
        self.fournisseurs_dict.clear()
        for id_, nom in data:
            self.fournisseurs_dict[nom] = id_
        self.comboFournisseur["values"] = list(self.fournisseurs_dict.keys())

    def calcul_marge(self, event=None):
        try:
            achat = float(self.txtAchat.get().replace(" ", "") or 0)
            vente = float(self.txtVente.get().replace(" ", "") or 0)
            if achat > 0 and vente > 0:
                marge = vente - achat
                pourc = (marge / achat) * 100
                if marge >= 0:
                    self.marge_text = f"Marge: +{fmt_num(marge)} FBu (+{pourc:.1f}%)"
                    self.marge_bg = PASTEL["emerald"]["bg"]
                    self.marge_bd = PASTEL["emerald"]["bd"]
                    self.marge_fg = VIVID["emerald"]
                else:
                    self.marge_text = f"Perte: {fmt_num(marge)} FBu ({pourc:.1f}%)"
                    self.marge_bg = PASTEL["red"]["bg"]
                    self.marge_bd = PASTEL["red"]["bd"]
                    self.marge_fg = VIVID["red"]
            else:
                self.marge_text = "Marge: 0 FBu (0%)"
                self.marge_bg = "#F1F5F9"
                self.marge_bd = "#CBD5E1"
                self.marge_fg = "#64748B"
        except:
            self.marge_text = "Marge: 0 FBu (0%)"
            self.marge_bg = "#F1F5F9"
            self.marge_bd = "#CBD5E1"
            self.marge_fg = "#64748B"

        w = self.badge_marge_canvas.winfo_width()
        if w > 1:
            self.badge_marge_canvas.delete("all")
            draw_rounded_rect(self.badge_marge_canvas, 1, 1, w - 2, 32, radius=8, fill=self.marge_bg, outline=self.marge_bd)
            self.badge_marge_canvas.create_text(w // 2, 16, text=self.marge_text, fill=self.marge_fg, font=("Segoe UI", 8, "bold"))

    def charger(self):
        self.table.delete(*self.table.get_children())
        mot = f"%{self.txtRecherche.get().strip()}%"

        self.cur.execute("""
            SELECT p.id, p.reference, p.nom, c.nom, f.nom, p.prix_achat, p.prix_vente, p.stock, p.stock_min, p.unite
            FROM produits p
            LEFT JOIN categories c ON p.categorie = c.id
            LEFT JOIN fournisseurs f ON p.fournisseur = f.id
            WHERE p.nom LIKE ? OR p.reference LIKE ? OR p.unite LIKE ?
            ORDER BY p.id DESC
        """, (mot, mot, mot))

        total_valeur = 0
        nb_rupture = 0
        nb_faible = 0
        lignes = self.cur.fetchall()

        for row in lignes:
            id_, ref, nom, cat, four, pa, pv, stock, stock_min, unite = row
            pa = float(pa or 0)
            pv = float(pv or 0)
            stock = float(stock or 0)
            stock_min = float(stock_min or 5)
            unite = unite or "pièce"
            marge = pv - pa
            total_valeur += pv * stock

            if stock <= 0:
                statut = "✖ Rupture"
                tag = "rupture"
                nb_rupture += 1
            elif stock <= stock_min:
                statut = "▲ Faible"
                tag = "faible"
                nb_faible += 1
            else:
                statut = "● En stock"
                tag = "ok"

            if self.filtre_actif == "DISPO" and stock <= stock_min:
                continue
            if self.filtre_actif == "FAIBLE" and (stock <= 0 or stock > stock_min):
                continue
            if self.filtre_actif == "RUPTURE" and stock > 0:
                continue

            self.table.insert("", tk.END, values=(
                id_, ref, nom, cat or "-", four or "-",
                fmt_num(pa), fmt_num(pv), fmt_num(marge),
                f"{stock:g}", unite, statut
            ), tags=(tag,))

        self.kpi_total.config(text=str(len(lignes)))
        self.kpi_valeur.config(text=f"{fmt_num(total_valeur)} FBu")
        self.kpi_faible.config(text=str(nb_faible))
        self.kpi_rupture.config(text=str(nb_rupture))

    def vider(self):
        self.lbl_mode.config(text="● Nouveau Produit", bg=PASTEL["blue"]["bg"], fg=VIVID["blue"])
        self.txtReference.delete(0, tk.END)
        self.txtReference.insert(0, self.generer_reference())
        self.txtNom.delete(0, tk.END)
        self.txtAchat.delete(0, tk.END)
        self.txtVente.delete(0, tk.END)
        self.txtStock.delete(0, tk.END); self.txtStock.insert(0, "0")
        self.txtStockMin.delete(0, tk.END); self.txtStockMin.insert(0, "5")
        self.comboCategorie.set("")
        self.comboFournisseur.set("")
        self.comboUnite.set("pièce")
        self.calcul_marge()

    def selection(self, event):
        if not self.table.selection(): return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.lbl_mode.config(text=f"✎ Édition : #{vals[0]} - {vals[2][:20]}", bg=PASTEL["orange"]["bg"], fg=VIVID["orange"])

        self.txtReference.delete(0, tk.END); self.txtReference.insert(0, vals[1])
        self.txtNom.delete(0, tk.END); self.txtNom.insert(0, vals[2])
        self.comboCategorie.set(vals[3] if vals[3] != "-" else "")
        self.comboFournisseur.set(vals[4] if vals[4] != "-" else "")

        pa_clean = str(vals[5]).replace(" ", "").replace("\u202f", "")
        pv_clean = str(vals[6]).replace(" ", "").replace("\u202f", "")
        self.txtAchat.delete(0, tk.END); self.txtAchat.insert(0, pa_clean)
        self.txtVente.delete(0, tk.END); self.txtVente.insert(0, pv_clean)
        self.txtStock.delete(0, tk.END); self.txtStock.insert(0, vals[8])
        self.comboUnite.set(vals[9] if vals[9] else "pièce")

        self.cur.execute("SELECT stock_min FROM produits WHERE id=?", (vals[0],))
        r = self.cur.fetchone()
        self.txtStockMin.delete(0, tk.END); self.txtStockMin.insert(0, str(r[0] if r else 5))
        self.calcul_marge()

    def ajouter(self):
        if not self.txtNom.get().strip() or not self.txtAchat.get() or not self.txtVente.get():
            messagebox.showwarning("Champs requis", "Veuillez renseigner le Nom, le Prix d'achat et le Prix de vente.")
            return
        unite = self.comboUnite.get() or "pièce"
        try:
            pa = float(self.txtAchat.get().replace(" ", ""))
            pv = float(self.txtVente.get().replace(" ", ""))
            stock_initial = float(self.txtStock.get() or 0)
            stock_min = float(self.txtStockMin.get() or 5)
            if pa <= 0 or pv <= 0: raise ValueError("Les prix doivent être supérieurs à 0.")
        except Exception as e:
            messagebox.showerror("Erreur", f"Format invalide : {e}")
            return

        try:
            cat_id = self.categories_dict.get(self.comboCategorie.get())
            four_id = self.fournisseurs_dict.get(self.comboFournisseur.get())
            self.cur.execute("""
                INSERT INTO produits (reference, nom, categorie, fournisseur, prix_achat, prix_vente, stock, stock_min, unite)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (self.txtReference.get().strip(), self.txtNom.get().strip(), cat_id, four_id, pa, pv, stock_initial, stock_min, unite))
            prod_id = self.cur.lastrowid

            if stock_initial > 0:
                if not four_id:
                    self.cur.execute("SELECT id FROM fournisseurs WHERE nom='Stock Initial'")
                    r = self.cur.fetchone()
                    if r: four_id = r[0]
                    else:
                        self.cur.execute("INSERT INTO fournisseurs (nom, telephone) VALUES ('Stock Initial','-')")
                        four_id = self.cur.lastrowid
                montant = pa * stock_initial
                date_achat = datetime.now().strftime("%d-%m-%Y")
                self.cur.execute("INSERT INTO achats (date_achat, fournisseur, montant, unite) VALUES (?, ?, ?, ?)", (date_achat, four_id, montant, unite))
                achat_id = self.cur.lastrowid
                try:
                    self.cur.execute("INSERT INTO detail_achat (achat_id, produit_id, quantite, prix, total, unite) VALUES (?, ?, ?, ?, ?, ?)",
                                    (achat_id, prod_id, stock_initial, pa, montant, unite))
                except:
                    self.cur.execute("INSERT INTO detail_achats (achat_id, produit_id, quantite, prix, total, unite) VALUES (?, ?, ?, ?, ?, ?)",
                                    (achat_id, prod_id, stock_initial, pa, montant, unite))

            self.conn.commit()
            self.vider()
            self.charger()
            messagebox.showinfo("Succès", f"Produit créé avec succès !")
        except sqlite3.IntegrityError:
            messagebox.showerror("Erreur", "Cette référence existe déjà.")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur", str(e))

    def modifier(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection", "Veuillez sélectionner un produit.")
            return
        id_ = self.table.item(self.table.selection()[0])["values"][0]
        try:
            cat_id = self.categories_dict.get(self.comboCategorie.get())
            four_id = self.fournisseurs_dict.get(self.comboFournisseur.get())
            unite = self.comboUnite.get() or "pièce"
            pa = float(self.txtAchat.get().replace(" ", ""))
            pv = float(self.txtVente.get().replace(" ", ""))
            stock_min = float(self.txtStockMin.get() or 5)

            self.cur.execute("""
                UPDATE produits
                SET reference=?, nom=?, categorie=?, fournisseur=?, prix_achat=?, prix_vente=?, stock_min=?, unite=?
                WHERE id=?
            """, (self.txtReference.get().strip(), self.txtNom.get().strip(), cat_id, four_id, pa, pv, stock_min, unite, id_))
            self.conn.commit()
            self.charger()
            messagebox.showinfo("Succès", "Fiche modifiée avec succès.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def maj_prix(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection", "Veuillez sélectionner un produit.")
            return
        id_ = self.table.item(self.table.selection()[0])["values"][0]
        try:
            pa = float(self.txtAchat.get().replace(" ", ""))
            pv = float(self.txtVente.get().replace(" ", ""))
            self.cur.execute("UPDATE produits SET prix_achat=?, prix_vente=? WHERE id=?", (pa, pv, id_))
            self.conn.commit()
            self.charger()
            messagebox.showinfo("Succès", "Prix actualisés avec succès.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def supprimer(self):
        if not self.table.selection(): return
        if not messagebox.askyesno("Confirmation", "Supprimer définitivement cet article ?"): return
        id_ = self.table.item(self.table.selection()[0])["values"][0]
        try:
            self.cur.execute("DELETE FROM produits WHERE id=?", (id_,))
            self.conn.commit()
            self.charger()
            self.vider()
        except Exception as e:
            messagebox.showerror("Erreur", f"Suppression impossible :\n{e}")

# Alias multi-import
PageProduit = PageProduits

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Gestion des Produits - AdminLTE")
    fenetre.geometry("1480x880")
    fenetre.configure(bg="#F1F5F9")
    fenetre.state('zoomed')
    app = PageProduits(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
