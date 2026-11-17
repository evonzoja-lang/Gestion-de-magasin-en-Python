import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sys, os, sqlite3, calendar
from datetime import datetime, timedelta
from collections import defaultdict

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
RAPPORTS_DIR = os.path.join(BASE_DIR, "rapports")

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    EXCEL_OK = True
except:
    EXCEL_OK = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.enums import TA_CENTER
    PDF_OK = True
except:
    PDF_OK = False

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

TEXT_MAIN = "#0F172A"
TEXT_SOFT = "#64748B"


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
    for f in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try: return datetime.strptime(s[:10], f)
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
        self.create_text(w // 2, h - (footer_h // 2) - 2, text="Centre de rapports  ›", fill="white", font=("Segoe UI", 7, "bold"))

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
# COMPOSANT 2 : BOUTON SAAS ARRONDI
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
# CLASSE PRINCIPALE : PAGE RAPPORTS
# ==========================================
class PageRapports(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=VIVID["bg_app"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH
        self.rapports_dir = os.path.join(os.path.dirname(self.db_path), "rapports")
        os.makedirs(self.rapports_dir, exist_ok=True)

        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cur = self.conn.cursor()

        self.rapport_data = []
        self.capital_data = {"achat": 0, "vente": 0, "benef": 0}
        self.clock_id = None

        self.configurer_styles()
        self.creer_interface()
        self.set_dates()
        self.generer_rapport()
        self.update_clock()

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except: pass

        style.configure(
            "Rapports.Treeview",
            background="#FFFFFF",
            foreground=VIVID["dark"],
            rowheight=34,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9),
            borderwidth=0
        )
        style.configure(
            "Rapports.Treeview.Heading",
            background=VIVID["dark"],
            foreground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(8, 10)
        )
        style.map(
            "Rapports.Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", VIVID["blue"])]
        )

    def detruire(self):
        if self.clock_id:
            try:
                self.after_cancel(self.clock_id)
            except: pass
            self.clock_id = None
        try:
            self.conn.close()
        except: pass
        self.destroy()

    def action_retour(self):
        if self.on_retour:
            self.on_retour()

    def tooltip(self, widget, text):
        tip = None
        def show(e):
            nonlocal tip
            if tip: return
            x = e.x_root + 15; y = e.y_root + 10
            tip = tk.Toplevel(self)
            tip.wm_overrideredirect(True)
            tip.wm_geometry(f"+{x}+{y}")
            tk.Label(tip, text=text, bg="#0F172A", fg="white", font=("Segoe UI", 9), padx=12, pady=8, justify="left").pack()
        def hide(e):
            nonlocal tip
            if tip:
                tip.destroy()
                tip = None
        widget.bind("<Enter>", show)
        widget.bind("<Leave>", hide)

    def update_clock(self):
        try:
            if not self.winfo_exists(): return
            self.lbl_clock.config(text=datetime.now().strftime("%d-%m-%Y  %H:%M:%S"))
            self.clock_id = self.after(1000, self.update_clock)
        except: pass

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
            for i, j in enumerate(["Lu", "Ma", "Me", "Je", "Ve", "Sa", "Di"]):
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
            self.generer_rapport()

        def prec():
            nonlocal annee, mois
            mois -= 1
            if mois < 1: mois = 12; annee -= 1
            dessiner(annee, mois)

        def suiv():
            nonlocal annee, mois
            mois += 1
            if mois > 12: mois = 1; annee += 1
            dessiner(annee, mois)

        tk.Button(frame_ctrl, text="<", bd=0, bg="#EEF2F7", command=prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg="#EEF2F7", command=suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg=VIVID["emerald"], fg="white", bd=0, font=("Segoe UI", 8, "bold"),
                  command=lambda: choisir(now.year, now.month, now.day)).pack(side="right")

        dessiner(annee, mois)

    def creer_interface(self):
        # ==========================================
        # 1. EN-TÊTE SUPÉRIEUR SLATE AVEC BOUTON RETOUR
        # ==========================================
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
        tk.Label(t_box, text="📊  CENTRE DE RAPPORTS", font=("Segoe UI", 11, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Analyse financière • Évolution par période • Export Excel & PDF", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        right_head = tk.Frame(h_inner, bg=VIVID["dark"])
        right_head.pack(side="right", padx=10)
        self.lbl_clock = tk.Label(right_head, text="", font=("Consolas", 10), bg=VIVID["dark"], fg="#38BDF8")
        self.lbl_clock.pack(anchor="e")
        tk.Label(right_head, text=f"📁 {self.rapports_dir}", font=("Consolas", 7), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="e")

        # CONTENEUR PRINCIPAL SCROLLABLE
        container = tk.Frame(self, bg=VIVID["bg_app"])
        container.pack(fill="both", expand=True)

        # ==========================================
        # 2. BARRE DE FILTRES
        # ==========================================
        filtre_card = tk.Frame(container, bg="white", highlightbackground=VIVID["border"], highlightthickness=1)
        filtre_card.pack(fill="x", padx=20, pady=(12, 8))

        f_inner = tk.Frame(filtre_card, bg="white", padx=14, pady=10)
        f_inner.pack(fill="x")

        # Vue
        tk.Label(f_inner, text="VUE", font=("Segoe UI", 9, "bold"), bg="white", fg=TEXT_SOFT).pack(side="left", padx=(0, 4))
        self.comboVue = ttk.Combobox(f_inner, values=["Journalier", "Hebdomadaire", "Mensuel", "Annuel"], width=13, state="readonly")
        self.comboVue.pack(side="left", padx=4)
        self.comboVue.set("Journalier")
        self.comboVue.bind("<<ComboboxSelected>>", lambda e: self.generer_rapport())

        # Période
        tk.Label(f_inner, text="PÉRIODE", font=("Segoe UI", 9, "bold"), bg="white", fg=TEXT_SOFT).pack(side="left", padx=(15, 4))
        self.comboPeriode = ttk.Combobox(f_inner, values=["Aujourd'hui", "Hier", "Cette semaine", "Ce mois", "Ce trimestre", "Cette année", "Personnalisé"], width=15, state="readonly")
        self.comboPeriode.pack(side="left", padx=4)
        self.comboPeriode.set("Ce mois")
        self.comboPeriode.bind("<<ComboboxSelected>>", lambda e: self.set_dates())

        # Du
        tk.Label(f_inner, text="DU", font=("Segoe UI", 9, "bold"), bg="white", fg=TEXT_SOFT).pack(side="left", padx=(15, 2))
        self.txtDebut = tk.Entry(f_inner, width=11, font=("Segoe UI", 10, "bold"), bg="#F8FAFC", justify="center", bd=1, relief="solid")
        self.txtDebut.pack(side="left", padx=2, ipady=3)
        tk.Button(f_inner, text="📅", bg=VIVID["dark"], fg="white", bd=0, cursor="hand2",
                  command=lambda: self.ouvrir_calendrier(self.txtDebut)).pack(side="left", padx=2)

        # Au
        tk.Label(f_inner, text="AU", font=("Segoe UI", 9, "bold"), bg="white", fg=TEXT_SOFT).pack(side="left", padx=(8, 2))
        self.txtFin = tk.Entry(f_inner, width=11, font=("Segoe UI", 10, "bold"), bg="#F8FAFC", justify="center", bd=1, relief="solid")
        self.txtFin.pack(side="left", padx=2, ipady=3)
        tk.Button(f_inner, text="📅", bg=VIVID["dark"], fg="white", bd=0, cursor="hand2",
                  command=lambda: self.ouvrir_calendrier(self.txtFin)).pack(side="left", padx=2)

        # Boutons d'action dans la barre de filtre
        RoundedButton(f_inner, "Générer", icon="↻", command=self.generer_rapport,
                      bg_color=VIVID["dark"], hover_color="#1E293B", fg_color="white",
                      radius=8, width=110, height=32, bg_parent="white").pack(side="left", padx=(16, 4))

        RoundedButton(f_inner, "📁 Dossier", command=self.ouvrir_dossier_rapports,
                      bg_color="#E2E8F0", hover_color="#CBD5E1", fg_color="#334155",
                      radius=8, width=100, height=32, bg_parent="white").pack(side="right", padx=4)

        RoundedButton(f_inner, "PDF", icon="📄", command=self.export_pdf_pro,
                      bg_color=VIVID["rose"], hover_color=VIVID["rose_dark"], fg_color="white",
                      radius=8, width=90, height=32, bg_parent="white").pack(side="right", padx=4)

        RoundedButton(f_inner, "Excel", icon="📊", command=self.export_excel_pro,
                      bg_color=VIVID["emerald"], hover_color=VIVID["emerald_dark"], fg_color="white",
                      radius=8, width=90, height=32, bg_parent="white").pack(side="right", padx=4)

        # ==========================================
        # 3. LES 4 SMALL-BOXES KPI ADMINLTE
        # ==========================================
        kpi_row = tk.Frame(container, bg=VIVID["bg_app"])
        kpi_row.pack(fill="x", padx=20, pady=(0, 8))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        self.box_ventes = AdminLteSmallBox(
            kpi_row, title="Chiffre d'Affaires", value="0 FBu", subtitle="Total des ventes TTC",
            icon="💰", bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"]
        )
        self.box_ventes.grid(row=0, column=0, sticky="nsew", padx=4)
        self.tooltip(self.box_ventes, "Total des ventes TTC sur la période")

        self.box_achats = AdminLteSmallBox(
            kpi_row, title="Achats Fournisseurs", value="0 FBu", subtitle="Total dépensé",
            icon="📦", bg_color=VIVID["amber"], footer_color=VIVID["amber_dark"]
        )
        self.box_achats.grid(row=0, column=1, sticky="nsew", padx=4)
        self.tooltip(self.box_achats, "Total dépensé chez fournisseurs")

        self.box_benef = AdminLteSmallBox(
            kpi_row, title="Bénéfice Net", value="0 FBu", subtitle="Net gagné",
            icon="📈", bg_color=VIVID["emerald"], footer_color=VIVID["emerald_dark"]
        )
        self.box_benef.grid(row=0, column=2, sticky="nsew", padx=4)
        self.tooltip(self.box_benef, "Bénéfice réel = Ventes - Achats")

        self.box_stock = AdminLteSmallBox(
            kpi_row, title="Capital en Stock", value="0 FBu", subtitle="Argent immobilisé",
            icon="🏬", bg_color=VIVID["cyan"], footer_color=VIVID["cyan_dark"]
        )
        self.box_stock.grid(row=0, column=3, sticky="nsew", padx=4)
        self.tooltip(self.box_stock, "ARGENT IMMOBILISÉ EN RAYON\n• Investi: ce que tu as payé\n• Revente: ce que tu vas encaisser\n• Bénéf futur: marge si tout vendu")

        # ==========================================
        # 4. ZONE CENTRALE : TABLEAU + PANNEAUX DROITE
        # ==========================================
        center = tk.Frame(container, bg=VIVID["bg_app"])
        center.pack(fill="both", expand=True, padx=20, pady=(0, 12))
        center.grid_columnconfigure(0, weight=3)
        center.grid_columnconfigure(1, weight=2)
        center.grid_rowconfigure(0, weight=1)

        # --- TABLEAU ÉVOLUTION PAR PÉRIODE ---
        frame_left = tk.Frame(center, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        frame_left.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=5)
        frame_left.grid_rowconfigure(1, weight=1)
        frame_left.grid_columnconfigure(0, weight=1)

        tb_head = tk.Frame(frame_left, bg="#F8FAFC", padx=12, pady=8, highlightbackground=VIVID["border"], highlightthickness=1)
        tb_head.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(tb_head, text="📈  Évolution par période  •  Clique sur colonne pour trier", font=("Segoe UI", 10, "bold"), bg="#F8FAFC", fg=VIVID["dark"]).pack(side="left")
        self.lbl_count = tk.Label(tb_head, text="", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg=VIVID["blue"], padx=8, pady=2)
        self.lbl_count.pack(side="left", padx=10)

        cols = ("Periode", "Ventes", "Achats", "Bénéfice", "Factures")
        self.table = ttk.Treeview(frame_left, columns=cols, show="headings", style="Rapports.Treeview", height=15)
        for c in cols:
            self.table.heading(c, text=c, command=lambda col=c: self.trier_colonne(col, False))
        self.table.column("Periode", width=150, anchor="w")
        for c in cols[1:]:
            self.table.column(c, width=130, anchor="center")
        self.table.tag_configure("pair", background="#F8FAFC")
        self.table.tag_configure("impair", background="white")

        scroll_y = ttk.Scrollbar(frame_left, orient="vertical", command=self.table.yview)
        scroll_x = ttk.Scrollbar(frame_left, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.table.grid(row=1, column=0, sticky="nsew", padx=(10, 0), pady=(0, 5))
        scroll_y.grid(row=1, column=1, sticky="ns", pady=(0, 5))
        scroll_x.grid(row=2, column=0, sticky="ew", padx=(10, 0))

        # --- PANNEAUX DROITE ---
        frame_right = tk.Frame(center, bg=VIVID["bg_app"])
        frame_right.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=5)
        frame_right.grid_rowconfigure(0, weight=1)
        frame_right.grid_rowconfigure(1, weight=1)
        frame_right.grid_columnconfigure(0, weight=1)

        # Top 10 Produits Rentables
        ft = tk.Frame(frame_right, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        ft.grid(row=0, column=0, sticky="nsew", pady=(0, 5))
        ft.grid_rowconfigure(1, weight=1)
        ft.grid_columnconfigure(0, weight=1)
        tk.Label(ft, text="🏆  Top 10 Produits les plus rentables", font=("Segoe UI", 10, "bold"), bg=VIVID["card"], fg=VIVID["violet"]).grid(row=0, column=0, sticky="w", padx=10, pady=6)
        self.list_top_prod = tk.Listbox(ft, font=("Consolas", 9), bd=0, highlightthickness=0, height=12)
        self.list_top_prod.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

        # Alertes Stock Faible
        fb = tk.Frame(frame_right, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        fb.grid(row=1, column=0, sticky="nsew", pady=(5, 0))
        fb.grid_rowconfigure(1, weight=1)
        fb.grid_columnconfigure(0, weight=1)
        tk.Label(fb, text="⚠️  Alertes Stock Faible / Ruptures", font=("Segoe UI", 10, "bold"), bg=VIVID["card"], fg=VIVID["rose"]).grid(row=0, column=0, sticky="w", padx=10, pady=6)
        self.list_alertes = tk.Listbox(fb, font=("Consolas", 9), bd=0, highlightthickness=0, height=12)
        self.list_alertes.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

    def set_dates(self, event=None):
        today = datetime.now()
        p = str(self.comboPeriode.get())
        if p == "Aujourd'hui":
            d = f = today
        elif p == "Hier":
            d = f = today - timedelta(days=1)
        elif p == "Cette semaine":
            d = today - timedelta(days=today.weekday()); f = today
        elif p == "Ce mois":
            d = today.replace(day=1); f = today
        elif p == "Ce trimestre":
            q = (today.month - 1) // 3
            d = today.replace(month=q * 3 + 1, day=1); f = today
        elif p == "Cette année":
            d = today.replace(month=1, day=1); f = today
        else:
            return
        self.txtDebut.delete(0, tk.END)
        self.txtDebut.insert(0, d.strftime("%d-%m-%Y"))
        self.txtFin.delete(0, tk.END)
        self.txtFin.insert(0, f.strftime("%d-%m-%Y"))
        self.generer_rapport()

    def fmt(self, n):
        try:
            return f"{float(n or 0):,.0f}".replace(",", " ")
        except:
            return "0"

    def generer_rapport(self):
        d_str = self.txtDebut.get().strip()
        f_str = self.txtFin.get().strip()
        dd = parse_date(d_str)
        ff = parse_date(f_str)
        if not dd or not ff: return

        dd_s = dd.replace(hour=0, minute=0, second=0)
        ff_e = ff.replace(hour=23, minute=59, second=59)
        vue = self.comboVue.get()

        try:
            self.table.delete(*self.table.get_children())
            self.rapport_data.clear()
            self.list_top_prod.delete(0, tk.END)
            self.list_alertes.delete(0, tk.END)

            self.cur.execute("SELECT date_vente, montant FROM ventes")
            ventes_all = self.cur.fetchall()
            self.cur.execute("SELECT date_achat, montant FROM achats")
            achats_all = self.cur.fetchall()
            self.cur.execute("SELECT date_calcul, benefice FROM benefices")
            benef_all = self.cur.fetchall()

            grouped = defaultdict(lambda: {"v": 0, "a": 0, "b": 0, "nb": 0})
            total_v = total_a = total_b = 0
            nb_fact = 0

            for ds, m in ventes_all:
                dt = parse_date(str(ds))
                if dt and dd_s <= dt <= ff_e:
                    total_v += float(m or 0)
                    nb_fact += 1
                    key = dt.strftime("%d-%m-%Y")
                    if vue == "Hebdomadaire": key = f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                    if vue == "Mensuel": key = dt.strftime("%m/%Y")
                    if vue == "Annuel": key = dt.strftime("%Y")
                    grouped[key]["v"] += float(m or 0)
                    grouped[key]["nb"] += 1

            for ds, m in achats_all:
                dt = parse_date(str(ds))
                if dt and dd_s <= dt <= ff_e:
                    total_a += float(m or 0)
                    key = dt.strftime("%d-%m-%Y")
                    if vue == "Hebdomadaire": key = f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                    if vue == "Mensuel": key = dt.strftime("%m/%Y")
                    if vue == "Annuel": key = dt.strftime("%Y")
                    grouped[key]["a"] += float(m or 0)

            for ds, b in benef_all:
                dt = parse_date(str(ds))
                if dt and dd_s <= dt <= ff_e:
                    total_b += float(b or 0)
                    key = dt.strftime("%d-%m-%Y")
                    if vue == "Hebdomadaire": key = f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                    if vue == "Mensuel": key = dt.strftime("%m/%Y")
                    if vue == "Annuel": key = dt.strftime("%Y")
                    grouped[key]["b"] += float(b or 0)

            # Fallback bénéfice via detail_vente
            if total_b == 0:
                try:
                    self.cur.execute("SELECT v.date_vente, dv.benefice_total FROM detail_vente dv JOIN ventes v ON v.id=dv.vente_id")
                    for ds, b in self.cur.fetchall():
                        dt = parse_date(str(ds))
                        if dt and dd_s <= dt <= ff_e:
                            total_b += float(b or 0)
                            key = dt.strftime("%d-%m-%Y")
                            if vue == "Hebdomadaire": key = f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                            if vue == "Mensuel": key = dt.strftime("%m/%Y")
                            if vue == "Annuel": key = dt.strftime("%Y")
                            grouped[key]["b"] += float(b or 0)
                except: pass

            # Mise à jour des Small-Boxes KPI
            self.box_ventes.set_val(f"{self.fmt(total_v)} FBu")
            self.box_ventes.set_sub(f"{nb_fact} factures • {self.comboVue.get()}")

            self.box_achats.set_val(f"{self.fmt(total_a)} FBu")
            self.box_achats.set_sub(f"Approvisionnement {self.comboPeriode.get()}")

            self.box_benef.set_val(f"{self.fmt(total_b)} FBu")
            self.box_benef.set_sub("Net gagné")

            # Capital en stock
            self.cur.execute("SELECT IFNULL(SUM(stock*prix_achat),0), IFNULL(SUM(stock*prix_vente),0) FROM produits")
            achat_stock, vente_stock = self.cur.fetchone()
            benef_futur = vente_stock - achat_stock
            self.capital_data = {"achat": achat_stock, "vente": vente_stock, "benef": benef_futur}

            pct = f"{(benef_futur / achat_stock * 100):.0f}%" if achat_stock else "0%"
            self.box_stock.set_val(f"{self.fmt(achat_stock)} FBu")
            self.box_stock.set_sub(f"Revente: {self.fmt(vente_stock)} • Bénéf: {self.fmt(benef_futur)} ({pct})")

            # Remplir le tableau
            def sort_key(k):
                try:
                    if k.startswith("S"): return datetime.strptime(k.split("-")[-1].strip(), "%Y")
                    if "/" in k and len(k) == 7: return datetime.strptime(k, "%m/%Y")
                    if len(k) == 4: return datetime.strptime(k, "%Y")
                    return datetime.strptime(k, "%d-%m-%Y")
                except:
                    return datetime.min

            for idx, key in enumerate(sorted(grouped.keys(), key=sort_key)):
                g = grouped[key]
                tag = "pair" if idx % 2 == 0 else "impair"
                self.table.insert("", tk.END, values=(key, self.fmt(g['v']), self.fmt(g['a']), self.fmt(g['b']), g['nb']), tags=(tag,))
                self.rapport_data.append([key, g['v'], g['a'], g['b'], g['nb']])

            self.lbl_count.config(text=f"{len(self.rapport_data)} période(s)")

            # Top 10 produits rentables
            self.cur.execute("SELECT p.nom, SUM(b.benefice) as ben FROM benefices b JOIN produits p ON p.id=b.produit_id GROUP BY p.nom ORDER BY ben DESC LIMIT 10")
            for nom, ben in self.cur.fetchall():
                self.list_top_prod.insert(tk.END, f"{nom[:24]:24} │ {self.fmt(ben):>10} FBu")

            # Alertes stock faible
            self.cur.execute("SELECT nom, stock, stock_min FROM produits WHERE stock <= stock_min ORDER BY stock LIMIT 10")
            rows = self.cur.fetchall()
            if not rows:
                self.list_alertes.insert(tk.END, "✅ Aucune rupture - Stock OK")
            else:
                for nom, stock, mini in rows:
                    self.list_alertes.insert(tk.END, f"⚠️  {nom[:20]:20} │ {stock:>3}/{mini:<3} RUPTURE")

        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def trier_colonne(self, col, reverse):
        data = [(self.table.set(k, col), k) for k in self.table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ', '').replace('%', '') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)
        for idx, (v, k) in enumerate(data):
            self.table.move(k, '', idx)
        self.table.heading(col, command=lambda: self.trier_colonne(col, not reverse))

    def ouvrir_dossier_rapports(self):
        if os.path.exists(self.rapports_dir):
            try:
                os.startfile(self.rapports_dir)
            except:
                messagebox.showinfo("Dossier", self.rapports_dir)
        else:
            messagebox.showinfo("Dossier", self.rapports_dir)

    def export_excel_pro(self):
        if not EXCEL_OK:
            messagebox.showerror("Bibliothèque manquante", "pip install openpyxl")
            return
        if not self.rapport_data:
            messagebox.showwarning("Vide", "Générez d'abord un rapport.")
            return
        os.makedirs(self.rapports_dir, exist_ok=True)
        nom = f"Rapport_{self.comboVue.get()}_{self.txtDebut.get().replace('-', '')}_{self.txtFin.get().replace('-', '')}.xlsx"
        path = filedialog.asksaveasfilename(initialdir=self.rapports_dir, initialfile=nom, defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")])
        if not path: return

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Résumé"
        header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        blue_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
        thin = Side(style="thin", color="E2E8F0")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        ws.merge_cells('A1:E1')
        ws['A1'] = f"GESTION PRO ULTRA - {self.comboVue.get().upper()} DU {self.txtDebut.get()} AU {self.txtFin.get()}"
        ws['A1'].font = Font(bold=True, size=14)
        ws['A1'].alignment = Alignment(horizontal="center")

        ws.append([])
        ws.append(["Chiffre Affaires", "Achats", "Bénéfice Net", "Capital Investi", "Revente + Benef futur"])
        for col_idx in range(1, 6):
            c = ws.cell(row=3, column=col_idx)
            c.fill = header_fill; c.font = header_font; c.border = border; c.alignment = Alignment(horizontal="center")

        ws.append([
            f"{self.fmt(sum(r[1] for r in self.rapport_data))} FBu",
            f"{self.fmt(sum(r[2] for r in self.rapport_data))} FBu",
            f"{self.fmt(sum(r[3] for r in self.rapport_data))} FBu",
            f"{self.fmt(self.capital_data['achat'])} FBu",
            f"{self.fmt(self.capital_data['vente'])} / {self.fmt(self.capital_data['benef'])}"
        ])

        ws.append([])
        ws.append(["Période", "Ventes", "Achats", "Bénéfice", "Factures"])
        for col_idx in range(1, 6):
            c = ws.cell(row=7, column=col_idx)
            c.fill = blue_fill; c.font = header_font; c.border = border; c.alignment = Alignment(horizontal="center")

        for row in self.rapport_data:
            ws.append([row[0], row[1], row[2], row[3], row[4]])

        wb.save(path)
        messagebox.showinfo("OK", f"Excel PRO enregistré:\n{path}")

    def export_pdf_pro(self):
        if not PDF_OK:
            messagebox.showerror("Bibliothèque manquante", "pip install reportlab")
            return
        if not self.rapport_data:
            messagebox.showwarning("Vide", "Générez d'abord un rapport.")
            return
        os.makedirs(self.rapports_dir, exist_ok=True)
        nom = f"Rapport_{self.comboVue.get()}_{self.txtDebut.get().replace('-', '')}_{self.txtFin.get().replace('-', '')}.pdf"
        path = filedialog.asksaveasfilename(initialdir=self.rapports_dir, initialfile=nom, defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not path: return

        doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
        from reportlab.lib.styles import getSampleStyleSheet
        styles = getSampleStyleSheet()
        style_title = ParagraphStyle('title', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor("#0F172A"), alignment=TA_CENTER, spaceAfter=6)
        style_sub = ParagraphStyle('sub', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor("#64748B"), alignment=TA_CENTER, spaceAfter=12)

        story = []
        story.append(Paragraph("GESTION MAGASIN - RAPPORT PRO ULTRA", style_title))
        story.append(Paragraph(f"{self.comboVue.get()} | {self.txtDebut.get()} au {self.txtFin.get()} | {datetime.now().strftime('%d-%m-%Y %H:%M')}", style_sub))
        story.append(Spacer(1, 0.5 * cm))

        resume_data = [
            ["CA Ventes", "Achats", "Bénéf Net", "Capital Investi", "Revente / Benef futur"],
            [
                f"{self.fmt(sum(r[1] for r in self.rapport_data))} FBu",
                f"{self.fmt(sum(r[2] for r in self.rapport_data))} FBu",
                f"{self.fmt(sum(r[3] for r in self.rapport_data))} FBu",
                f"{self.fmt(self.capital_data['achat'])} FBu",
                f"{self.fmt(self.capital_data['vente'])} / {self.fmt(self.capital_data['benef'])}"
            ]
        ]
        t = Table(resume_data, colWidths=[3.2 * cm] * 5)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F172A")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.8 * cm))

        detail = [["Période", "Ventes", "Achats", "Bénéfice", "Fact"]]
        for r in self.rapport_data:
            detail.append([r[0], self.fmt(r[1]), self.fmt(r[2]), self.fmt(r[3]), str(r[4])])
        t2 = Table(detail, colWidths=[3.2 * cm, 3 * cm, 3 * cm, 3 * cm, 2 * cm])
        t2.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2563EB")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ]))
        story.append(t2)

        doc.build(story)
        messagebox.showinfo("OK", f"PDF PRO enregistré:\n{path}")


# Alias multi-import
PageRapport = PageRapports

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Rapports - Version AdminLTE Pro")
    fenetre.geometry("1600x950")
    fenetre.configure(bg=VIVID["bg_app"])
    fenetre.state('zoomed')

    app = PageRapports(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
