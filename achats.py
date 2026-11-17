import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import calendar, sys, os, sqlite3

try:
    import protection
    protection.proteger()
except:
    pass

# Synchro des anciens achats vers le capital (fonction dans capital.py).
# Si capital.py est absent, on continue sans synchro : la validation enregistrera
# quand même chaque nouvel achat dans le capital.
try:
    from capital import synchroniser_achats_vers_capital
except Exception:
    synchroniser_achats_vers_capital = None

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")

# COULEURS SAAS / ADMINLTE - THÈME APPROVISIONNEMENT & ACHATS
VIVID = {
    "amber": "#D97706",        # Ambre / Orange Achat principal
    "amber_hover": "#B45309",
    "blue": "#2563EB",         # Bleu Royal
    "blue_hover": "#1D4ED8",
    "emerald": "#059669",      # Vert Succès
    "emerald_hover": "#047857",
    "red": "#DC2626",          # Rouge Action critique
    "red_hover": "#B91C1C",
    "indigo": "#4F46E5",
    "dark": "#0F172A",         # En-tête Slate foncé
}

PASTEL = {
    "amber":   {"bg": "#FFFBEB", "bd": "#FDE68A", "fg": "#B45309"},
    "blue":    {"bg": "#EFF6FF", "bd": "#BFDBFE", "fg": "#1D4ED8"},
    "emerald": {"bg": "#ECFDF5", "bd": "#A7F3D0", "fg": "#047857"},
    "red":     {"bg": "#FEF2F2", "bd": "#FECACA", "fg": "#B91C1C"},
}

def fmt_num(val):
    try:
        v = float(val or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ")
    except:
        return "0"

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Génère un rectangle à bordures arrondies par interpolation de Bézier"""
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
    def __init__(self, parent, bg_parent="white", entry_bg="#F8FAFC",
                 border_color="#CBD5E1", focus_color=VIVID["amber"], radius=10, height=36,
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

        self.canvas.bind("<Configure>", self._redraw)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def _redraw(self, event=None):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w <= 1 or h <= 1: return
        self.canvas.delete("all")
        self.rect_id = draw_rounded_rect(self.canvas, 2, 2, w - 3, h - 3,
                                         radius=self.radius, fill=self.entry_bg,
                                         outline=self.border_color, width=1)
        self.canvas.create_window(12, h // 2, window=self.entry, anchor="w", width=max(10, w - 24))

    def _on_focus_in(self, e):
        if self.rect_id:
            self.canvas.itemconfig(self.rect_id, outline=self.focus_color, width=2)

    def _on_focus_out(self, e):
        if self.rect_id:
            self.canvas.itemconfig(self.rect_id, outline=self.border_color, width=1)

    def get(self): return self.entry.get()
    def delete(self, *args): self.entry.delete(*args)
    def insert(self, *args): self.entry.insert(*args)
    def config(self, *args, **kwargs): self.entry.config(*args, **kwargs)
    def bind(self, *args, **kwargs): self.entry.bind(*args, **kwargs)

# ==========================================
# WIDGET 2 : BOUTON SAAS À BORDS ARRONDIS
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, bg_color=VIVID["amber"], hover_color=VIVID["amber_hover"],
                 fg_color="white", radius=10, height=36, width=140, font=("Segoe UI", 9, "bold"),
                 icon="", bg_parent="#F8FAFC", **kwargs):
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
        if w <= 1 or h <= 1: return
        self.delete("all")
        self.rect = draw_rounded_rect(self, 2, 2, w - 3, h - 3, radius=self.radius, fill=self.bg_color, outline="")
        full_text = f"{self.icon} {self.text}".strip()
        self.create_text(w // 2, h // 2, text=full_text, fill=self.fg_color, font=self.font)

    def _on_enter(self, e):
        if self.rect: self.itemconfig(self.rect, fill=self.hover_color)

    def _on_leave(self, e):
        if self.rect: self.itemconfig(self.rect, fill=self.bg_color)

# ==========================================
# CLASSE PRINCIPALE : PAGE ACHATS
# ==========================================
class PageAchats(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg="#F8FAFC")
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()

        self.panier = []
        self.produits_dict = {}
        self.fournisseurs_dict = {}
        self.historique_complet = []

        self.verifier_schema()
        # Achats déjà validés avant cette fonctionnalité : les enregistrer dans le capital
        if synchroniser_achats_vers_capital is not None:
            try:
                synchroniser_achats_vers_capital(self.cur, self.conn)
            except Exception as e:
                print("synchro achats -> capital:", e)
        self.configurer_styles()
        self.creer_interface()
        self.charger_fournisseurs()
        self.charger_produits()
        self.charger_historique()
        self.calcul_global()

    def verifier_schema(self):
        for t in ["produits", "achats", "detail_achat", "detail_achats"]:
            try:
                self.cur.execute(f"SELECT unite FROM {t} LIMIT 1")
            except:
                try:
                    self.cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'")
                    self.conn.commit()
                except:
                    pass

        try:
            self.cur.execute("SELECT nom FROM unites ORDER BY nom")
            self.UNITES = [r[0] for r in self.cur.fetchall()]
        except:
            self.UNITES = ["pièce", "kg", "g", "litre", "m", "boîte", "carton", "sachet", "paquet", "bouteille", "rouleau"]

        # Table capital : elle doit exister même si la page Capital n'a jamais été ouverte
        # (la validation d'un achat y enregistre le stock).
        try:
            self.cur.execute("""CREATE TABLE IF NOT EXISTS capital(
                id INTEGER PRIMARY KEY AUTOINCREMENT, date_mouvement TEXT NOT NULL DEFAULT (date('now','localtime')),
                type_mouvement TEXT NOT NULL CHECK(type_mouvement IN ('APPORT','RETRAIT')),
                montant REAL NOT NULL DEFAULT 0, libelle TEXT, utilisateur TEXT, observation TEXT,
                source TEXT DEFAULT 'MANUEL',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            cols = [r[1] for r in self.cur.execute("PRAGMA table_info(capital)")]
            if "source" not in cols:
                self.cur.execute("ALTER TABLE capital ADD COLUMN source TEXT DEFAULT 'MANUEL'")
            self.conn.commit()
        except Exception as e:
            print("capital (achats):", e)

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except:
            pass

        style.configure(
            "Achats.Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            rowheight=32,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9),
            borderwidth=0
        )
        style.configure(
            "Achats.Treeview.Heading",
            background="#0F172A",
            foreground="#FFFFFF",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(8, 9)
        )
        style.map(
            "Achats.Treeview",
            background=[("selected", "#FEF3C7")],
            foreground=[("selected", "#B45309")]
        )
        style.configure("Rounded.TCombobox", fieldbackground="#F8FAFC", padding=4)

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
        # 1. EN-TÊTE SUPÉRIEUR SLATE AVEC BOUTON RETOUR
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
        tk.Label(t_box, text="GESTION DES ACHATS & APPROVISIONNEMENTS", font=("Segoe UI", 11, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Entrées en stock • Réceptions commandes • Mises à jour des prix d'achat", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        # CONTENEUR PRINCIPAL
        container = tk.Frame(self, bg="#F8FAFC")
        container.pack(fill="both", expand=True, padx=20, pady=12)

        # 2. CARTES RÉSUMÉ KPI
        kpi_row = tk.Frame(container, bg="#F8FAFC")
        kpi_row.pack(fill="x", pady=(0, 10))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        def creer_carte_kpi(col, titre, sub, icon, key):
            p = PASTEL[key]
            v = VIVID[key]
            card_canvas = tk.Canvas(kpi_row, height=75, bg="#F8FAFC", highlightthickness=0, bd=0)
            card_canvas.grid(row=0, column=col, sticky="nsew", padx=4)

            def redraw(e=None):
                w = card_canvas.winfo_width()
                if w <= 1: return
                card_canvas.delete("bg")
                draw_rounded_rect(card_canvas, 2, 2, w - 3, 72, radius=12, fill=p["bg"], outline=p["bd"], tags="bg")

            card_canvas.bind("<Configure>", redraw)
            inner = tk.Frame(card_canvas, bg=p["bg"])
            card_canvas.create_window(14, 10, window=inner, anchor="nw")

            tk.Label(inner, text=f"{icon} {titre.upper()}", font=("Segoe UI", 8, "bold"), bg=p["bg"], fg=v).pack(anchor="w")
            lbl_val = tk.Label(inner, text="0", font=("Segoe UI", 16, "bold"), bg=p["bg"], fg="#0F172A")
            lbl_val.pack(anchor="w", pady=(2, 0))
            tk.Label(inner, text=sub, font=("Segoe UI", 7), bg=p["bg"], fg="#64748B").pack(anchor="w")
            return lbl_val

        self.kpi_articles_panier = creer_carte_kpi(0, "Lignes Bon", "Articles en cours d'ajout", "🛒", "amber")
        self.kpi_total_bon = creer_carte_kpi(1, "Total du Bon", "Montant d'achat total", "💰", "emerald")
        self.kpi_date = creer_carte_kpi(2, "Date Opération", "Date d'enregistrement", "📅", "blue")
        self.kpi_fourn = creer_carte_kpi(3, "Fournisseur", "Partenaire sélectionné", "🏢", "amber")

        self.kpi_date.config(text=datetime.now().strftime("%d-%m-%Y"))
        self.kpi_fourn.config(text="Aucun")

        # 3. ZONE DE COMMANDE : INFORMATIONS & AJOUT PRODUIT
        form_card = tk.Frame(container, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        form_card.pack(fill="x", pady=(0, 10))

        # Ligne 1 : Date & Fournisseur
        top_bar = tk.Frame(form_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground="#E2E8F0", highlightthickness=1)
        top_bar.pack(fill="x")

        tk.Label(top_bar, text="📅 Date :", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg="#334155").pack(side="left")
        self.txtDate = RoundedEntry(top_bar, bg_parent="#F8FAFC", radius=8, height=32, width=12)
        self.txtDate.pack(side="left", padx=6)
        self.txtDate.insert(0, datetime.now().strftime("%d-%m-%Y"))

        tk.Button(top_bar, text="📅 Choisir", font=("Segoe UI", 8, "bold"), bg="#E2E8F0", fg="#334155",
                  bd=0, padx=8, pady=4, cursor="hand2", command=self.ouvrir_calendrier).pack(side="left", padx=(0, 15))

        tk.Label(top_bar, text="🏢 Fournisseur * :", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg=VIVID["amber"]).pack(side="left", padx=(10, 4))
        f_wrap = tk.Frame(top_bar, bg="#F8FAFC", highlightbackground="#CBD5E1", highlightthickness=1)
        f_wrap.pack(side="left", padx=4)
        self.comboFournisseur = ttk.Combobox(f_wrap, width=28, state="readonly", style="Rounded.TCombobox")
        self.comboFournisseur.pack(fill="x", ipady=2)
        self.comboFournisseur.bind("<<ComboboxSelected>>", lambda e: self.kpi_fourn.config(text=self.comboFournisseur.get()[:14]))

        # Ligne 2 : Saisie des lignes de produits
        prod_bar = tk.Frame(form_card, bg="white", padx=14, pady=10)
        prod_bar.pack(fill="x")

        # Produit
        p_box = tk.Frame(prod_bar, bg="white"); p_box.pack(side="left", fill="x", expand=True, padx=4)
        tk.Label(p_box, text="Article / Produit *", font=("Segoe UI", 8, "bold"), bg="white", fg="#475569").pack(anchor="w")
        p_wrap = tk.Frame(p_box, bg="#F8FAFC", highlightbackground="#CBD5E1", highlightthickness=1)
        p_wrap.pack(fill="x", pady=(2, 0))
        self.comboProduit = ttk.Combobox(p_wrap, state="readonly", style="Rounded.TCombobox")
        self.comboProduit.pack(fill="x", ipady=3)
        self.comboProduit.bind("<<ComboboxSelected>>", self.on_produit_select)

        # Stock Actuel (Badge)
        stk_box = tk.Frame(prod_bar, bg="white"); stk_box.pack(side="left", padx=4)
        tk.Label(stk_box, text="Stock Actuel", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        self.lblStockActuel = tk.Label(stk_box, text="0 pièce", font=("Segoe UI", 9, "bold"), bg=PASTEL["blue"]["bg"], fg=VIVID["blue"],
                                      padx=10, pady=5, highlightbackground=PASTEL["blue"]["bd"], highlightthickness=1)
        self.lblStockActuel.pack(pady=(2, 0))

        # Quantité
        q_box = tk.Frame(prod_bar, bg="white"); q_box.pack(side="left", padx=4)
        tk.Label(q_box, text="Quantité *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["amber"]).pack(anchor="w")
        self.txtQuantite = RoundedEntry(q_box, bg_parent="white", radius=8, height=34, width=8)
        self.txtQuantite.pack(pady=(2, 0))
        self.txtQuantite.insert(0, "1")

        # Unité
        u_box = tk.Frame(prod_bar, bg="white"); u_box.pack(side="left", padx=4)
        tk.Label(u_box, text="Unité", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        u_wrap = tk.Frame(u_box, bg="#F8FAFC", highlightbackground="#CBD5E1", highlightthickness=1)
        u_wrap.pack(fill="x", pady=(2, 0))
        self.comboUnite = ttk.Combobox(u_wrap, width=8, state="readonly", values=self.UNITES, style="Rounded.TCombobox")
        self.comboUnite.pack(ipady=3)
        self.comboUnite.set("pièce")

        # Prix Achat
        pr_box = tk.Frame(prod_bar, bg="white"); pr_box.pack(side="left", padx=4)
        tk.Label(pr_box, text="P. Achat Unit. *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["amber"]).pack(anchor="w")
        self.txtPrix = RoundedEntry(pr_box, bg_parent="white", radius=8, height=34, width=12)
        self.txtPrix.pack(pady=(2, 0))

        # Total Ligne (Badge)
        tot_box = tk.Frame(prod_bar, bg="white"); tot_box.pack(side="left", padx=4)
        tk.Label(tot_box, text="Sous-total", font=("Segoe UI", 8), bg="white", fg="#475569").pack(anchor="w")
        self.lblTotalLigne = tk.Label(tot_box, text="0 FBu", font=("Segoe UI", 9, "bold"), bg=PASTEL["emerald"]["bg"], fg=VIVID["emerald"],
                                      padx=10, pady=5, highlightbackground=PASTEL["emerald"]["bd"], highlightthickness=1)
        self.lblTotalLigne.pack(pady=(2, 0))

        # Bouton Ajouter au bon
        b_add_box = tk.Frame(prod_bar, bg="white"); b_add_box.pack(side="left", padx=(10, 0), pady=(16, 0))
        RoundedButton(b_add_box, "Ajouter au bon", icon="＋", command=self.ajouter_au_panier,
                      bg_color=VIVID["amber"], hover_color=VIVID["amber_hover"], radius=8, height=34, width=140).pack()

        # 4. PANIER D'ACHATS (GRILLE TTK)
        grid_card = tk.Frame(container, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        grid_card.pack(fill="both", expand=True, pady=(0, 10))

        g_header = tk.Frame(grid_card, bg="#F8FAFC", padx=14, pady=8, highlightbackground="#E2E8F0", highlightthickness=1)
        g_header.pack(fill="x")
        tk.Label(g_header, text="📋 BON D'ACHAT EN COURS", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg="#0F172A").pack(side="left")

        # Boutons Panier
        RoundedButton(g_header, "Valider l'Achat", icon="✅", command=self.valider_achat,
                      bg_color=VIVID["emerald"], hover_color=VIVID["emerald_hover"], radius=8, height=30, width=140, bg_parent="#F8FAFC").pack(side="right", padx=4)
        RoundedButton(g_header, "Retirer ligne", icon="✕", command=self.retirer_panier,
                      bg_color=VIVID["red"], hover_color=VIVID["red_hover"], radius=8, height=30, width=110, bg_parent="#F8FAFC").pack(side="right", padx=4)
        RoundedButton(g_header, "Vider", icon="↺", command=self.vider_panier,
                      bg_color="#E2E8F0", hover_color="#CBD5E1", fg_color="#334155", radius=8, height=30, width=80, bg_parent="#F8FAFC").pack(side="right", padx=4)

        table_panier_frame = tk.Frame(grid_card, bg="white")
        table_panier_frame.pack(fill="both", expand=True, padx=12, pady=10)

        cols_panier = ("ID", "Article", "Quantité", "Unité", "Prix Achat", "Total Ligne", "Nouveau Stock")
        self.table = ttk.Treeview(table_panier_frame, columns=cols_panier, show="headings", style="Achats.Treeview", height=6)
        for c in cols_panier: self.table.heading(c, text=c)

        self.table.column("ID", width=40, anchor="center")
        self.table.column("Article", width=280, anchor="w")
        self.table.column("Quantité", width=90, anchor="center")
        self.table.column("Unité", width=80, anchor="center")
        self.table.column("Prix Achat", width=120, anchor="e")
        self.table.column("Total Ligne", width=130, anchor="e")
        self.table.column("Nouveau Stock", width=130, anchor="center")

        scr_p = ttk.Scrollbar(table_panier_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scr_p.set)
        self.table.pack(side="left", fill="both", expand=True)
        scr_p.pack(side="right", fill="y")

        # 5. HISTORIQUE DES ACHATS AVEC RECHERCHE EN DIRECT
        hist_card = tk.Frame(container, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        hist_card.pack(fill="both", expand=True)

        h_top = tk.Frame(hist_card, bg="#F8FAFC", padx=14, pady=8, highlightbackground="#E2E8F0", highlightthickness=1)
        h_top.pack(fill="x")
        tk.Label(h_top, text="📜 HISTORIQUE DES ENTRÉES & APPROVISIONNEMENTS", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg="#0F172A").pack(side="left")

        # Recherche
        s_box = tk.Frame(h_top, bg="#F8FAFC")
        s_box.pack(side="right")
        tk.Label(s_box, text="🔍", bg="#F8FAFC", fg=VIVID["amber"], font=("Segoe UI", 10)).pack(side="left", padx=4)
        self.txtRechercheHist = RoundedEntry(s_box, bg_parent="#F8FAFC", entry_bg="white", radius=8, height=30, width=24)
        self.txtRechercheHist.pack(side="left")
        self.txtRechercheHist.bind("<KeyRelease>", lambda e: self.filtrer_historique())

        table_hist_frame = tk.Frame(hist_card, bg="white")
        table_hist_frame.pack(fill="both", expand=True, padx=12, pady=10)

        cols_h = ("ID", "Date", "Fournisseur", "Article", "Qté", "Unité", "Prix", "Total")
        self.table_hist = ttk.Treeview(table_hist_frame, columns=cols_h, show="headings", style="Achats.Treeview", height=6)
        for c in cols_h:
            self.table_hist.heading(c, text=c)
            self.table_hist.column(c, width=100, anchor="center")
        self.table_hist.column("Article", width=250, anchor="w")
        self.table_hist.column("Fournisseur", width=180, anchor="w")

        scr_h = ttk.Scrollbar(table_hist_frame, orient="vertical", command=self.table_hist.yview)
        self.table_hist.configure(yscrollcommand=scr_h.set)
        self.table_hist.pack(side="left", fill="both", expand=True)
        scr_h.pack(side="right", fill="y")

        # Liaisons événements
        self.txtQuantite.bind("<KeyRelease>", self.calcul_total)
        self.txtPrix.bind("<KeyRelease>", self.calcul_total)

    def ouvrir_calendrier(self):
        top = tk.Toplevel(self); top.title("Choisir une date"); top.geometry("320x340"); top.configure(bg="white"); top.grab_set()
        now = datetime.now(); annee = now.year; mois = now.month
        frame_ctrl = tk.Frame(top, bg="white"); frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white"); lbl_mois.pack(side="left")
        frame_cal = tk.Frame(top, bg="white"); frame_cal.pack(padx=10, pady=10)

        def dessiner_calendrier(y, m):
            for w in frame_cal.winfo_children(): w.destroy()
            lbl_mois.config(text=f"{calendar.month_name[m]} {y}")
            for i, j in enumerate(["Lu", "Ma", "Me", "Je", "Ve", "Sa", "Di"]):
                tk.Label(frame_cal, text=j, font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B", width=4).grid(row=0, column=i)
            cal = calendar.monthcalendar(y, m)
            for r, semaine in enumerate(cal, 1):
                for c, jour in enumerate(semaine):
                    if jour == 0:
                        tk.Label(frame_cal, text="", bg="white", width=4).grid(row=r, column=c)
                    else:
                        btn = tk.Button(frame_cal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI", 9), command=lambda j=jour: choisir_date(y, m, j))
                        if y == now.year and m == now.month and jour == now.day:
                            btn.config(bg=VIVID["amber"], fg="white")
                        btn.grid(row=r, column=c, padx=1, pady=1)

        def choisir_date(y, m, d):
            self.txtDate.delete(0, tk.END); self.txtDate.insert(0, f"{d:02d}-{m:02d}-{y}")
            self.kpi_date.config(text=f"{d:02d}-{m:02d}-{y}")
            top.destroy()

        def mois_prec():
            nonlocal annee, mois; mois -= 1
            if mois < 1: mois = 12; annee -= 1
            dessiner_calendrier(annee, mois)

        def mois_suiv():
            nonlocal annee, mois; mois += 1
            if mois > 12: mois = 1; annee += 1
            dessiner_calendrier(annee, mois)

        tk.Button(frame_ctrl, text="<", bd=0, bg="#EEF2F7", command=mois_prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg="#EEF2F7", command=mois_suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg=VIVID["emerald"], fg="white", bd=0, font=("Segoe UI", 8, "bold"),
                  command=lambda: choisir_date(now.year, now.month, now.day)).pack(side="right")
        dessiner_calendrier(annee, mois)

    def charger_fournisseurs(self):
        self.cur.execute("SELECT id, nom FROM fournisseurs ORDER BY nom")
        fournisseurs = self.cur.fetchall()
        self.comboFournisseur["values"] = [f[1] for f in fournisseurs]
        self.fournisseurs_dict = {nom: id_ for id_, nom in fournisseurs}

    def charger_produits(self):
        self.cur.execute("SELECT id, nom, stock, prix_achat, IFNULL(unite,'pièce') FROM produits ORDER BY nom")
        self.produits_dict.clear()
        for id_, nom, stock, pa, unite in self.cur.fetchall():
            self.produits_dict[nom] = (id_, float(stock or 0), float(pa or 0), unite or "pièce")
        self.comboProduit["values"] = list(self.produits_dict.keys())

    def on_produit_select(self, event=None):
        nom = self.comboProduit.get()
        if nom in self.produits_dict:
            id_, stock, pa, unite = self.produits_dict[nom]
            self.lblStockActuel.config(text=f"{stock:g} {unite}")
            self.comboUnite.set(unite)
            if pa:
                self.txtPrix.delete(0, tk.END)
                self.txtPrix.insert(0, str(pa))
            self.calcul_total()

    def calcul_total(self, event=None):
        try:
            qte = float(self.txtQuantite.get().replace(" ", "") or 0)
            prix = float(self.txtPrix.get().replace(" ", "") or 0)
            tot = qte * prix
            self.lblTotalLigne.config(text=f"{fmt_num(tot)} FBu")
        except:
            self.lblTotalLigne.config(text="0 FBu")

    def calcul_global(self):
        total = sum(p["total"] for p in self.panier)
        self.kpi_total_bon.config(text=f"{fmt_num(total)} FBu")
        self.kpi_articles_panier.config(text=f"{len(self.panier)} ligne(s)")

    def ajouter_au_panier(self):
        if not self.comboProduit.get() or not self.txtQuantite.get() or not self.txtPrix.get():
            messagebox.showwarning("Champs requis", "Produit, Quantité et Prix sont obligatoires.")
            return
        try:
            qte = float(self.txtQuantite.get().replace(" ", ""))
            prix = float(self.txtPrix.get().replace(" ", ""))
            if qte <= 0 or prix <= 0: raise ValueError
        except:
            messagebox.showerror("Erreur", "La quantité et le prix doivent être supérieurs à 0.")
            return

        nom = self.comboProduit.get()
        id_, stock_actuel, ancien_prix, unite_prod = self.produits_dict[nom]
        unite = self.comboUnite.get() or unite_prod or "pièce"

        if unite != unite_prod:
            if not messagebox.askyesno("Unité différente", f"L'article est habituellement en {unite_prod} mais vous achetez en {unite}.\nContinuer ?"):
                return

        total = qte * prix
        nouveau_stock = stock_actuel + qte

        for item in self.panier:
            if item["id"] == id_ and item["unite"] == unite:
                messagebox.showwarning("Doublon", "Cet article est déjà présent dans le bon avec la même unité.")
                return

        self.panier.append({
            "id": id_, "nom": nom, "qte": qte, "unite": unite,
            "prix": prix, "total": total, "new_stock": nouveau_stock, "ancien_prix": ancien_prix
        })
        self.table.insert("", tk.END, values=(id_, nom, f"{qte:g}", unite, fmt_num(prix), fmt_num(total), f"{nouveau_stock:g} {unite}"))
        self.calcul_global()

        # Réinitialisation des sous-champs
        self.comboProduit.set("")
        self.txtQuantite.delete(0, tk.END); self.txtQuantite.insert(0, "1")
        self.txtPrix.delete(0, tk.END)
        self.lblStockActuel.config(text="0 pièce")
        self.lblTotalLigne.config(text="0 FBu")

    def retirer_panier(self):
        sel = self.table.selection()
        if not sel: return
        idx = self.table.index(sel[0])
        self.table.delete(sel[0])
        self.panier.pop(idx)
        self.calcul_global()

    def vider_panier(self):
        self.panier.clear()
        self.table.delete(*self.table.get_children())
        self.calcul_global()

    def valider_achat(self):
        if not self.panier:
            messagebox.showwarning("Panier vide", "Veuillez ajouter au moins un produit au bon d'achat.")
            return
        if not self.comboFournisseur.get():
            messagebox.showwarning("Fournisseur requis", "Veuillez sélectionner un fournisseur.")
            return

        try:
            fournisseur_id = self.fournisseurs_dict.get(self.comboFournisseur.get())
            date_achat = self.txtDate.get().strip()
            montant_global = sum(p["total"] for p in self.panier)
            unite_globale = self.panier[0]["unite"] if self.panier else "pièce"

            self.cur.execute("""
                INSERT INTO achats (date_achat, fournisseur, montant, unite)
                VALUES (?, ?, ?, ?)
            """, (date_achat, fournisseur_id, montant_global, unite_globale))
            achat_id = self.cur.lastrowid

            for p in self.panier:
                try:
                    self.cur.execute("""
                        INSERT INTO detail_achat (achat_id, produit_id, quantite, prix, total, unite)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (achat_id, p["id"], p["qte"], p["prix"], p["total"], p["unite"]))
                except:
                    self.cur.execute("""
                        INSERT INTO detail_achats (achat_id, produit_id, quantite, prix, total, unite)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (achat_id, p["id"], p["qte"], p["prix"], p["total"], p["unite"]))

                # Mise à jour du stock et du prix d'achat dans le catalogue
                self.cur.execute("""
                    UPDATE produits SET stock = stock + ?, prix_achat = ?, unite = ? WHERE id = ?
                """, (p["qte"], p["prix"], p["unite"], p["id"]))

            # Le total de l'achat est stocké dans le capital : c'est du stock : il AJOUTE au capital.
            # Même transaction que l'achat : si l'achat échoue, rien n'est enregistré dans le capital.
            # Date convertie en AAAA-MM-JJ pour rester triable comme les autres mouvements du capital.
            try:
                date_iso = datetime.strptime(date_achat, "%d-%m-%Y").strftime("%Y-%m-%d")
            except Exception:
                date_iso = datetime.now().strftime("%Y-%m-%d")
            self.cur.execute("""INSERT INTO capital(date_mouvement, type_mouvement, montant, libelle, utilisateur, observation, source)
                                VALUES(?, 'RETRAIT', ?, ?, 'Système (Achats)', ?, 'ACHAT')""",
                             (date_iso, montant_global, f"Achat #{achat_id} — {self.comboFournisseur.get()}",
                              f"Bon d'achat #{achat_id} ({len(self.panier)} ligne(s))"))

            self.conn.commit()
            messagebox.showinfo("Succès", f"Achat de {fmt_num(montant_global)} FBu validé ({len(self.panier)} lignes).\nLe stock a été actualisé et le montant a été ajouté au capital.")
            self.vider_panier()
            self.charger_produits()
            self.charger_historique()
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur", f"Erreur lors de la validation : {e}")

    def charger_historique(self):
        self.historique_complet.clear()
        try:
            self.cur.execute("""
                SELECT a.id, a.date_achat, f.nom, p.nom, da.quantite, da.unite, da.prix, da.total
                FROM achats a JOIN fournisseurs f ON a.fournisseur=f.id
                JOIN detail_achat da ON a.id=da.achat_id
                JOIN produits p ON da.produit_id=p.id ORDER BY a.id DESC LIMIT 200
            """)
        except:
            try:
                self.cur.execute("""
                    SELECT a.id, a.date_achat, f.nom, p.nom, da.quantite, da.unite, da.prix, da.total
                    FROM achats a JOIN fournisseurs f ON a.fournisseur=f.id
                    JOIN detail_achats da ON a.id=da.achat_id
                    JOIN produits p ON da.produit_id=p.id ORDER BY a.id DESC LIMIT 200
                """)
            except:
                return

        for ligne in self.cur.fetchall():
            try:
                q = float(ligne[4]); q_str = f"{q:g}"
                item = (ligne[0], ligne[1], ligne[2], ligne[3], q_str, ligne[5], fmt_num(ligne[6]), fmt_num(ligne[7]))
            except:
                item = ligne
            self.historique_complet.append(item)

        self.filtrer_historique()

    def filtrer_historique(self):
        self.table_hist.delete(*self.table_hist.get_children())
        query = self.txtRechercheHist.get().lower().strip()
        for item in self.historique_complet:
            if not query or any(query in str(val).lower() for val in item):
                self.table_hist.insert("", tk.END, values=item)

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Gestion des Achats - Design Couleurs & Bordures Arrondies")
    fenetre.geometry("1450x900")
    fenetre.configure(bg="#F8FAFC")
    fenetre.state('zoomed')
    app = PageAchats(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
