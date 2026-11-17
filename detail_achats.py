import tkinter as tk
from tkinter import ttk, messagebox
import sys, os, sqlite3, calendar
from datetime import datetime, timedelta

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

# PALETTE ADMINLTE COULEURS VIVES & ÉCLATANTES
VIVID = {
    "blue": "#2563EB",
    "blue_dark": "#1D4ED8",
    "emerald": "#059669",
    "emerald_dark": "#047857",
    "amber": "#D97706",
    "amber_dark": "#B45309",
    "rose": "#E11D48",
    "rose_dark": "#BE123C",
    "cyan": "#0891B2",
    "cyan_dark": "#0E7490",
    "violet": "#7C3AED",
    "violet_dark": "#6D28D9",
    "dark": "#0F172A",
    "card": "#FFFFFF",
    "border": "#E2E8F0",
    "bg_app": "#F1F5F9"
}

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

def fmt_full(n):
    try:
        v = float(n or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ")
    except:
        return "0"

def parse_date(s):
    if not s: return None
    s = str(s).strip()
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try: return datetime.strptime(s[:10], fmt)
        except: pass
    return None

# ==========================================
# COMPOSANT 1 : CARTE SMALL-BOX ADMINLTE
# ==========================================
class AdminLteSmallBox(tk.Canvas):
    def __init__(self, parent, title, value="0", subtitle="", icon="📦",
                 bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"], height=105, **kwargs):
        super().__init__(parent, height=height, bg=VIVID["bg_app"], highlightthickness=0, bd=0, **kwargs)
        self.title = title
        self.value = value
        self.subtitle = subtitle
        self.icon = icon
        self.bg_color = bg_color
        self.footer_color = footer_color
        self.bind("<Configure>", self._draw)

    def _draw(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1: return
        self.delete("all")

        # 1. Corps coloré vif arrondi
        draw_rounded_rect(self, 2, 2, w - 3, h - 3, radius=12, fill=self.bg_color, outline="")

        # 2. Bandeau inférieur AdminLTE sombre
        footer_h = 24
        draw_rounded_rect(self, 2, h - footer_h - 2, w - 3, h - 3, radius=12, fill=self.footer_color, outline="")
        self.create_rectangle(2, h - footer_h - 2, w - 3, h - footer_h + 8, fill=self.footer_color, outline="")

        # 3. Texte du bandeau inférieur
        self.create_text(w // 2, h - (footer_h // 2) - 2, text="Historique des approvisionnements  ›", fill="white", font=("Segoe UI", 7, "bold"))

        # 4. Grand Chiffre Blanc
        self.create_text(18, 26, text=str(self.value), fill="white", font=("Segoe UI", 18, "bold"), anchor="w")

        # 5. Titre en blanc
        self.create_text(18, 52, text=self.title.upper(), fill="#F8FAFC", font=("Segoe UI", 8, "bold"), anchor="w")

        # 6. Sous-titre
        self.create_text(18, 66, text=self.subtitle, fill="#E2E8F0", font=("Segoe UI", 7), anchor="w")

        # 7. Grande Icône à droite
        self.create_text(w - 28, 40, text=self.icon, fill="white", font=("Segoe UI Emoji", 24), anchor="center")

    def set_val(self, val):
        self.value = val
        self._draw()

    def set_sub(self, sub):
        self.subtitle = sub
        self._draw()

# ==========================================
# COMPOSANT 2 : CHAMP DE SAISIE ARRONDI
# ==========================================
class RoundedEntry(tk.Frame):
    def __init__(self, parent, bg_parent="white", entry_bg="#F8FAFC",
                 border_color="#CBD5E1", focus_color=VIVID["blue"], radius=10, height=34,
                 font=("Segoe UI", 10), **kwargs):
        super().__init__(parent, bg=bg_parent)
        self.border_color = border_color
        self.focus_color = focus_color
        self.entry_bg = entry_bg
        self.radius = radius
        self.h = height

        self.canvas = tk.Canvas(self, bg=bg_parent, height=self.h, highlightthickness=0, bd=0)
        self.canvas.pack(fill="x", expand=True)

        self.entry = tk.Entry(self.canvas, bg=entry_bg, fg=VIVID["dark"], relief="flat", bd=0,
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
    def focus(self): self.entry.focus()
    def bind(self, *args, **kwargs): self.entry.bind(*args, **kwargs)

# ==========================================
# COMPOSANT 3 : BOUTON SAAS ARRONDI
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"],
                 fg_color="white", radius=10, height=34, width=130, font=("Segoe UI", 9, "bold"),
                 icon="", bg_parent="#FFFFFF", **kwargs):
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
# CLASSE PRINCIPALE : PAGE DÉTAIL DES ACHATS
# ==========================================
class PageDetailAchats(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=VIVID["bg_app"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()

        self.all_rows = []

        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.charger_fournisseurs()
        self.charger_toutes_donnees()
        self.appliquer_filtres()

    def verifier_schema(self):
        for t in ["produits", "achats", "detail_achat", "detail_achats"]:
            try:
                self.cur.execute(f"SELECT unite FROM {t} LIMIT 1")
            except:
                try:
                    self.cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'")
                    self.conn.commit()
                except: pass

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except: pass

        style.configure(
            "AdminLTE.Treeview",
            background="#FFFFFF",
            foreground=VIVID["dark"],
            rowheight=34,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9),
            borderwidth=0
        )
        style.configure(
            "AdminLTE.Treeview.Heading",
            background=VIVID["dark"],
            foreground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(8, 10)
        )
        style.map(
            "AdminLTE.Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", VIVID["blue"])]
        )

    def detruire(self):
        try:
            self.conn.close()
        except: pass
        self.destroy()

    def action_retour(self):
        if self.on_retour:
            self.on_retour()

    def ouvrir_calendrier(self, entry_cible):
        top = tk.Toplevel(self)
        top.title("Sélection de la date")
        top.geometry("320x350")
        top.configure(bg="white")
        top.grab_set()
        top.transient(self.winfo_toplevel())

        now = datetime.now()
        annee, mois = now.year, now.month

        frame_ctrl = tk.Frame(top, bg="white")
        frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white")
        lbl_mois.pack(side="left")

        frame_cal = tk.Frame(top, bg="white")
        frame_cal.pack(padx=10, pady=10)

        def dessiner(y, m):
            for w in frame_cal.winfo_children(): w.destroy()
            lbl_mois.config(text=f"{calendar.month_name[m]} {y}")
            for i, j in enumerate(["Lu","Ma","Me","Je","Ve","Sa","Di"]):
                tk.Label(frame_cal, text=j, font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B", width=4).grid(row=0, column=i)
            for r, sem in enumerate(calendar.monthcalendar(y, m), 1):
                for c, jour in enumerate(sem):
                    if jour == 0:
                        tk.Label(frame_cal, text="", bg="white", width=4).grid(row=r, column=c)
                    else:
                        b = tk.Button(frame_cal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI", 9),
                                      command=lambda j=jour, yy=y, mm=m: choisir(yy, mm, j))
                        if y == now.year and m == now.month and jour == now.day:
                            b.config(bg=VIVID["dark"], fg="white")
                        b.grid(row=r, column=c, padx=1, pady=1)

        def choisir(y, m, d):
            entry_cible.delete(0, tk.END)
            entry_cible.insert(0, f"{d:02d}-{m:02d}-{y}")
            top.destroy()
            self.appliquer_filtres()

        def prec():
            nonlocal annee, mois; mois -= 1
            if mois < 1: mois = 12; annee -= 1
            dessiner(annee, mois)

        def suiv():
            nonlocal annee, mois; mois += 1
            if mois > 12: mois = 1; annee += 1
            dessiner(annee, mois)

        tk.Button(frame_ctrl, text="<", bd=0, bg="#EEF2F7", command=prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg="#EEF2F7", command=suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg=VIVID["emerald"], fg="white", bd=0, font=("Segoe UI", 8, "bold"),
                  command=lambda: choisir(now.year, now.month, now.day)).pack(side="right")

        dessiner(annee, mois)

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
                bg_color="#1E293B", hover_color=VIVID["blue"], fg_color="#F8FAFC",
                radius=14, height=36, width=160, bg_parent=VIVID["dark"]
            )
            btn_retour.pack(side="left", pady=14)
            tk.Frame(h_inner, bg="#334155", width=1, height=26).pack(side="left", padx=16, pady=18)

        t_box = tk.Frame(h_inner, bg=VIVID["dark"])
        t_box.pack(side="left", fill="y", pady=12)
        tk.Label(t_box, text="JOURNAL DÉTAILLÉ DES ACHATS & STOCKS", font=("Segoe UI", 11, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Historique des lignes d'approvisionnement • Coûts unitaires • Impact stocks", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        tk.Label(h_inner, text=f"📅 {datetime.now().strftime('%d/%m/%Y')}", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="#38BDF8").pack(side="right", padx=10)

        # CONTENEUR PRINCIPAL
        container = tk.Frame(self, bg=VIVID["bg_app"])
        container.pack(fill="both", expand=True, padx=20, pady=12)

        # 2. LES 4 SMALL-BOXES ADMINLTE
        kpi_row = tk.Frame(container, bg=VIVID["bg_app"])
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        self.box_invest = AdminLteSmallBox(
            kpi_row, title="Total Investi", value="0 FBu", subtitle="Dépenses d'achats filtrées",
            icon="💰", bg_color=VIVID["rose"], footer_color=VIVID["rose_dark"]
        )
        self.box_invest.grid(row=0, column=0, sticky="nsew", padx=4)

        self.box_lignes = AdminLteSmallBox(
            kpi_row, title="Lignes d'Achat", value="0", subtitle="Opérations enregistrées",
            icon="📋", bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"]
        )
        self.box_lignes.grid(row=0, column=1, sticky="nsew", padx=4)

        self.box_qte = AdminLteSmallBox(
            kpi_row, title="Qté Achetée", value="0", subtitle="Unités physiques reçues",
            icon="📦", bg_color=VIVID["emerald"], footer_color=VIVID["emerald_dark"]
        )
        self.box_qte.grid(row=0, column=2, sticky="nsew", padx=4)

        self.box_moyen = AdminLteSmallBox(
            kpi_row, title="Prix Moyen / Ligne", value="0 FBu", subtitle="Coût d'acquisition moyen",
            icon="📊", bg_color=VIVID["amber"], footer_color=VIVID["amber_dark"]
        )
        self.box_moyen.grid(row=0, column=3, sticky="nsew", padx=4)

        # 3. BARRE DE FILTRES AVANCÉE (SAAS CARD)
        filtre_card = tk.Frame(container, bg="white", highlightbackground=VIVID["border"], highlightthickness=1)
        filtre_card.pack(fill="x", pady=(0, 12))

        f_inner = tk.Frame(filtre_card, bg="white", padx=14, pady=10)
        f_inner.pack(fill="x")

        # Du (Date Début)
        tk.Label(f_inner, text="Du", bg="white", font=("Segoe UI", 9, "bold"), fg=VIVID["dark"]).pack(side="left", padx=(0, 4))
        self.txtDateDebut = tk.Entry(f_inner, width=11, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", justify="center", bd=1, relief="solid")
        self.txtDateDebut.pack(side="left", ipady=3)
        self.txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        
        btn_cal_debut = tk.Button(f_inner, text="📅", bg=VIVID["dark"], fg="white", bd=0, padx=6, pady=2, cursor="hand2",
                                  command=lambda: self.ouvrir_calendrier(self.txtDateDebut))
        btn_cal_debut.pack(side="left", padx=(4, 12))

        # Au (Date Fin)
        tk.Label(f_inner, text="Au", bg="white", font=("Segoe UI", 9, "bold"), fg=VIVID["dark"]).pack(side="left", padx=(0, 4))
        self.txtDateFin = tk.Entry(f_inner, width=11, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", justify="center", bd=1, relief="solid")
        self.txtDateFin.pack(side="left", ipady=3)
        self.txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))

        btn_cal_fin = tk.Button(f_inner, text="📅", bg=VIVID["dark"], fg="white", bd=0, padx=6, pady=2, cursor="hand2",
                                command=lambda: self.ouvrir_calendrier(self.txtDateFin))
        btn_cal_fin.pack(side="left", padx=(4, 16))

        # Produit
        tk.Label(f_inner, text="🔍 Produit", bg="white", font=("Segoe UI", 9, "bold"), fg=VIVID["dark"]).pack(side="left", padx=(0, 4))
        self.txtRechercheProduit = RoundedEntry(f_inner, bg_parent="white", entry_bg="#F8FAFC", border_color="#CBD5E1",
                                               focus_color=VIVID["blue"], radius=8, height=32, width=18)
        self.txtRechercheProduit.pack(side="left", padx=(0, 16))
        self.txtRechercheProduit.bind("<KeyRelease>", lambda e: self.appliquer_filtres())

        # Fournisseur
        tk.Label(f_inner, text="🏢 Fournisseur", bg="white", font=("Segoe UI", 9, "bold"), fg=VIVID["dark"]).pack(side="left", padx=(0, 4))
        self.comboFournisseur = ttk.Combobox(f_inner, width=18, state="readonly", font=("Segoe UI", 9))
        self.comboFournisseur.pack(side="left", padx=(0, 14), ipady=2)
        self.comboFournisseur.bind("<<ComboboxSelected>>", lambda e: self.appliquer_filtres())

        # Bouton Réinitialiser
        RoundedButton(f_inner, "Tout", icon="↺", command=self.reset_filtres,
                      bg_color="#E2E8F0", hover_color="#CBD5E1", fg_color="#334155",
                      radius=8, width=80, height=32, bg_parent="white").pack(side="left", padx=4)

        # Bouton Supprimer
        RoundedButton(f_inner, "Supprimer Ligne", icon="🗑", command=self.supprimer_ligne,
                      bg_color=VIVID["rose"], hover_color=VIVID["rose_dark"], fg_color="white",
                      radius=8, width=145, height=32, bg_parent="white").pack(side="right")

        # 4. TABLEAU DE DONNÉES
        table_card = tk.Frame(container, bg="white", highlightbackground=VIVID["border"], highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        tb = tk.Frame(table_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground=VIVID["border"], highlightthickness=1)
        tb.pack(fill="x")
        tk.Label(tb, text="📋 JOURNAL DES LIGNES D'ACHATS DÉTAILLÉES", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg=VIVID["dark"]).pack(side="left")
        self.lbl_lignes_count = tk.Label(tb, text="", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg=VIVID["blue"], padx=8, pady=2)
        self.lbl_lignes_count.pack(side="left", padx=10)

        # Grille
        t_frame = tk.Frame(table_card, bg="white")
        t_frame.pack(fill="both", expand=True, padx=12, pady=10)

        colonnes = ("ID", "Date Achat", "ID Achat", "Fournisseur", "Produit", "Qté", "Unité", "Prix Achat", "Total", "Stock Actuel")
        self.table = ttk.Treeview(t_frame, columns=colonnes, show="headings", style="AdminLTE.Treeview", height=14)

        for c in colonnes:
            self.table.heading(c, text=c, command=lambda col=c: self.trier_colonne(col, False))

        self.table.column("ID", width=50, anchor="center")
        self.table.column("Date Achat", width=110, anchor="center")
        self.table.column("ID Achat", width=75, anchor="center")
        self.table.column("Fournisseur", width=180, anchor="w")
        self.table.column("Produit", width=240, anchor="w")
        self.table.column("Qté", width=70, anchor="center")
        self.table.column("Unité", width=65, anchor="center")
        self.table.column("Prix Achat", width=110, anchor="e")
        self.table.column("Total", width=120, anchor="e")
        self.table.column("Stock Actuel", width=110, anchor="center")

        scroll_y = ttk.Scrollbar(t_frame, orient="vertical", command=self.table.yview)
        scroll_x = ttk.Scrollbar(t_frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.table.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        t_frame.grid_rowconfigure(0, weight=1)
        t_frame.grid_columnconfigure(0, weight=1)

    def charger_fournisseurs(self):
        try:
            self.cur.execute("SELECT nom FROM fournisseurs ORDER BY nom")
            self.comboFournisseur["values"] = [""] + [r[0] for r in self.cur.fetchall()]
        except: pass

    def charger_toutes_donnees(self):
        try:
            self.cur.execute("""
                SELECT da.id, a.date_achat, a.id, f.nom, p.nom, da.quantite, IFNULL(da.unite, p.unite, 'pièce'), da.prix, da.total, p.stock, p.unite
                FROM detail_achat da
                JOIN achats a ON da.achat_id = a.id
                JOIN produits p ON da.produit_id = p.id
                JOIN fournisseurs f ON a.fournisseur = f.id
                ORDER BY a.date_achat DESC
            """)
        except:
            try:
                self.cur.execute("""
                    SELECT da.id, a.date_achat, a.id, f.nom, p.nom, da.quantite, IFNULL(da.unite, 'pièce'), da.prix, da.total, p.stock, 'pièce'
                    FROM detail_achats da
                    JOIN achats a ON da.achat_id = a.id
                    JOIN produits p ON da.produit_id = p.id
                    JOIN fournisseurs f ON a.fournisseur = f.id
                    ORDER BY a.date_achat DESC
                """)
            except:
                self.cur.execute("""
                    SELECT da.id, a.date_achat, a.id, f.nom, p.nom, da.quantite, 'pièce', da.prix, da.total, p.stock, 'pièce'
                    FROM detail_achat da
                    JOIN achats a ON da.achat_id = a.id
                    JOIN produits p ON da.produit_id = p.id
                    JOIN fournisseurs f ON a.fournisseur = f.id
                    ORDER BY a.date_achat DESC
                """)
        self.all_rows = self.cur.fetchall()

    def appliquer_filtres(self):
        self.table.delete(*self.table.get_children())
        d_debut = parse_date(self.txtDateDebut.get().strip())
        d_fin = parse_date(self.txtDateFin.get().strip())
        prod_filtre = self.txtRechercheProduit.get().strip().lower()
        four_filtre = self.comboFournisseur.get().strip().lower()

        filtrées = []
        for r in self.all_rows:
            id_det, date_str, id_achat, four_nom, prod_nom, qte, unite, prix, total, stock, unite_prod = r
            if d_debut and d_fin:
                dt = parse_date(str(date_str))
                if dt:
                    if not (d_debut.replace(hour=0, minute=0, second=0) <= dt <= d_fin.replace(hour=23, minute=59, second=59)):
                        continue
            if prod_filtre and prod_filtre not in str(prod_nom).lower() and prod_filtre not in str(unite).lower():
                continue
            if four_filtre and four_filtre != str(four_nom).lower():
                continue
            filtrées.append(r)

        total_invest = 0
        total_qte = 0
        for r in filtrées:
            qte_float = float(r[5] or 0)
            qte_str = f"{qte_float:g}"
            stock_float = float(r[9] or 0)
            stock_str = f"{stock_float:g} {r[6]}"
            
            # Formatage propre de la date complète
            date_raw = str(r[1])[:10]
            dt_obj = parse_date(date_raw)
            date_affichee = dt_obj.strftime("%d/%m/%Y") if dt_obj else date_raw

            self.table.insert("", tk.END, values=(
                r[0], date_affichee, r[2], r[3], r[4],
                qte_str,
                r[6],
                f"{fmt_full(r[7])} FBu",
                f"{fmt_full(r[8])} FBu",
                stock_str
            ))
            total_invest += float(r[8] or 0)
            total_qte += qte_float

        # Mise à jour des Small-Boxes
        self.box_invest.set_val(f"{fmt_full(total_invest)} FBu")
        self.box_invest.set_sub(f"{len(filtrées)} opérations")

        self.box_lignes.set_val(len(filtrées))
        self.box_lignes.set_sub("Lignes filtrées")

        self.box_qte.set_val(f"{total_qte:g}")
        self.box_qte.set_sub("Unités physiques")

        moy = (total_invest / total_qte) if total_qte > 0 else 0
        self.box_moyen.set_val(f"{fmt_full(moy)} FBu")

        self.lbl_lignes_count.config(text=f"{len(filtrées)} ligne(s)")

    def reset_filtres(self):
        self.txtDateDebut.delete(0, tk.END)
        self.txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        self.txtDateFin.delete(0, tk.END)
        self.txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        self.txtRechercheProduit.delete(0, tk.END)
        self.comboFournisseur.set("")
        self.appliquer_filtres()

    def trier_colonne(self, col, reverse):
        data = [(self.table.set(k, col), k) for k in self.table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ', '').replace('FBu','').replace(',', '.') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)
        for idx, (val, k) in enumerate(data):
            self.table.move(k, '', idx)
        self.table.heading(col, command=lambda: self.trier_colonne(col, not reverse))

    def supprimer_ligne(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner une ligne à supprimer.")
            return

        vals = self.table.item(self.table.selection()[0])["values"]
        id_detail, produit_nom, qte = vals[0], vals[4], vals[5]

        if not messagebox.askyesno(
            "Confirmer la suppression",
            f"Supprimer la ligne d'achat pour '{produit_nom}' (Qté: {qte}) ?\n\n"
            f"Le stock du produit sera automatiquement diminué de {qte}."
        ):
            return

        try:
            self.cur.execute("SELECT produit_id, quantite FROM detail_achat WHERE id=?", (id_detail,))
            row = self.cur.fetchone()
            if not row:
                self.cur.execute("SELECT produit_id, quantite FROM detail_achats WHERE id=?", (id_detail,))
                row = self.cur.fetchone()
            if not row: return

            prod_id, qte_db = row
            # Diminution du stock
            self.cur.execute("UPDATE produits SET stock = stock - ? WHERE id = ?", (float(qte_db), prod_id))

            # Suppression de la ligne de détail
            try:
                self.cur.execute("DELETE FROM detail_achat WHERE id = ?", (id_detail,))
            except:
                self.cur.execute("DELETE FROM detail_achats WHERE id = ?", (id_detail,))

            achat_id = vals[2]
            # Recalcul du montant global de l'achat
            self.cur.execute("SELECT IFNULL(SUM(total), 0) FROM detail_achat WHERE achat_id = ?", (achat_id,))
            new_montant = self.cur.fetchone()[0]
            if new_montant == 0:
                self.cur.execute("SELECT IFNULL(SUM(total), 0) FROM detail_achats WHERE achat_id = ?", (achat_id,))
                new_montant = self.cur.fetchone()[0]

            self.cur.execute("UPDATE achats SET montant = ? WHERE id = ?", (new_montant, achat_id))
            self.conn.commit()

            self.charger_toutes_donnees()
            self.appliquer_filtres()
            messagebox.showinfo("Succès", "Ligne supprimée et stock actualisé avec succès.")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur", str(e))

# Alias multi-import
PageDetailAchat = PageDetailAchats

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Détail des Achats - Version AdminLTE Pro")
    fenetre.geometry("1480x880")
    fenetre.configure(bg=VIVID["bg_app"])
    fenetre.state('zoomed')

    app = PageDetailAchats(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()