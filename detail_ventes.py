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

# ==========================================
# PALETTE OFFICIELLE ADMINLTE COULEURS VIVES
# ==========================================
ADMINLTE = {
    "blue": "#0284C7",        # AdminLTE Primary / Cyan vif
    "blue_dark": "#0369A1",
    "green": "#16A34A",       # AdminLTE Success / Émeraude
    "green_dark": "#15803D",
    "yellow": "#EA580C",      # AdminLTE Warning / Orange éclatant
    "yellow_dark": "#C2410C",
    "purple": "#7C3AED",      # AdminLTE Indigo / Violet
    "purple_dark": "#6D28D9",
    "red": "#DC2626",         # AdminLTE Danger / Rouge vif
    "red_dark": "#B91C1C",
    "navy": "#0F172A",        # AdminLTE Dark Navy Header
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "bg_app": "#F1F5F9",
    "text_dark": "#0F172A",
    "text_muted": "#64748B"
}

def darken_color(hex_color, factor=0.82):
    """Assombrit une couleur hexadécimale pour le footer de la carte AdminLTE."""
    try:
        hc = hex_color.lstrip('#')
        r, g, b = tuple(int(hc[i:i+2], 16) for i in (0, 2, 4))
        r = max(0, min(255, int(r * factor)))
        g = max(0, min(255, int(g * factor)))
        b = max(0, min(255, int(b * factor)))
        return f"#{r:02x}{g:02x}{b:02x}"
    except:
        return hex_color

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=10, **kwargs):
    """Dessine un polygone lissé aux coins arrondis par interpolation."""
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
    """Formate les montants monétaires sans exposant scientifique."""
    try:
        v = float(n or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ").replace(".", ",")
    except:
        return "0"

def fmt_nombre(n):
    """Affiche les quantités physiques sans exposant scientifique."""
    try:
        v = float(n or 0)
        if v == int(v):
            return str(int(v))
        return f"{v:.2f}".rstrip('0').rstrip('.')
    except:
        return str(n)

def parse_date(s):
    if not s: return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s.split(".")[0], fmt)
        except:
            pass
    return None

def formater_date_complete(d_raw):
    """Affiche la date complète (JJ/MM/AAAA) sans coupure."""
    dt = parse_date(d_raw)
    if dt:
        if dt.hour != 0 or dt.minute != 0:
            return dt.strftime("%d/%m/%Y %H:%M")
        return dt.strftime("%d/%m/%Y")
    return str(d_raw)[:19] if d_raw else ""

# ==========================================
# WIDGETS ADMINLTE OFFICIELS
# ==========================================
class AdminLTESmallBox(tk.Frame):
    """Véritable Small-Box AdminLTE à fond plein vif avec icône en filigrane et footer."""
    def __init__(self, parent, titre, valeur="0", sub="", icon="💰", bg_color=ADMINLTE["blue"], footer_text="Données filtrées"):
        super().__init__(parent, bg=bg_color, highlightbackground=ADMINLTE["border"], highlightthickness=0)
        self.bg_color = bg_color
        footer_bg = darken_color(bg_color, 0.80)

        # Corps de la carte
        body = tk.Frame(self, bg=bg_color)
        body.pack(fill="both", expand=True, padx=16, pady=(12, 8))

        # Ligne supérieure : Valeur + Icône géante
        top_row = tk.Frame(body, bg=bg_color)
        top_row.pack(fill="x")

        self.lbl_val = tk.Label(top_row, text=valeur, font=("Segoe UI", 18, "bold"), bg=bg_color, fg="#FFFFFF")
        self.lbl_val.pack(side="left", anchor="w")

        tk.Label(top_row, text=icon, font=("Segoe UI", 26), bg=bg_color, fg="#FFFFFF").pack(side="right", anchor="e")

        # Titre et sous-titre
        tk.Label(body, text=titre.upper(), font=("Segoe UI", 9, "bold"), bg=bg_color, fg="#F1F5F9").pack(anchor="w", pady=(3, 0))
        self.lbl_sub = tk.Label(body, text=sub, font=("Segoe UI", 8), bg=bg_color, fg="#E2E8F0")
        self.lbl_sub.pack(anchor="w")

        # Footer AdminLTE plus sombre
        footer = tk.Frame(self, bg=footer_bg, height=24)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self.lbl_footer = tk.Label(footer, text=footer_text + "  ›", font=("Segoe UI", 8, "bold"), bg=footer_bg, fg="#FFFFFF")
        self.lbl_footer.pack(expand=True)

    def set_data(self, val, sub=""):
        self.lbl_val.config(text=str(val))
        if sub:
            self.lbl_sub.config(text=str(sub))

class RoundedButton(tk.Canvas):
    """Bouton arrondi moderne avec effet de survol dynamique."""
    def __init__(self, parent, text, command=None, icon="", bg_color=ADMINLTE["blue"], hover_color=ADMINLTE["blue_dark"],
                 text_color="#FFFFFF", width=125, height=34, radius=8, font=("Segoe UI", 9, "bold"), bg_parent=ADMINLTE["card"]):
        super().__init__(parent, width=width, height=height, bg=bg_parent, bd=0, highlightthickness=0, cursor="hand2")
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.radius = radius
        self.font = font
        self.full_text = f"{icon} {text}".strip() if icon else text

        self.poly = draw_rounded_rect(self, 1, 1, width - 1, height - 1, radius=self.radius, fill=self.bg_color, outline="")
        self.lbl = self.create_text(width / 2, height / 2, text=self.full_text, fill=self.text_color, font=self.font)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", lambda e: self.command() if self.command else None)

    def _on_enter(self, e):
        self.itemconfig(self.poly, fill=self.hover_color)

    def _on_leave(self, e):
        self.itemconfig(self.poly, fill=self.bg_color)

# ==========================================
# PAGE COMPOSANT : JOURNAL DÉTAILLÉ DES VENTES
# ==========================================
class PageDetailVentes(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=ADMINLTE["bg_app"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()

        self.all_rows = []
        self.trier_ordre = {}

        self.assurer_colonnes()
        self.creer_header()
        self.creer_small_boxes()
        self.creer_filtres()
        self.creer_table()

        self.bind_events()
        self.reset_filtres(apply=False)
        self.charger_toutes_donnees()
        self.appliquer_filtres()

    def assurer_colonnes(self):
        for t in ["produits", "detail_vente", "ventes", "benefices"]:
            try:
                self.cur.execute(f"SELECT unite FROM {t} LIMIT 1")
            except:
                try:
                    self.cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'")
                    self.conn.commit()
                except:
                    pass
        # Colonnes "payé" : ventes.py écrit "paye", le trigger Dettes met à jour
        # "montant_paye". Le détail lit les deux (montant_paye en priorité).
        for col in ["paye", "montant_paye", "reste"]:
            try:
                self.cur.execute(f"SELECT {col} FROM ventes LIMIT 1")
            except:
                try:
                    self.cur.execute(f"ALTER TABLE ventes ADD COLUMN {col} REAL DEFAULT 0")
                    self.conn.commit()
                except:
                    pass

    def detruire(self):
        try:
            self.conn.close()
        except:
            pass
        self.destroy()

    def bind_events(self):
        top_window = self.winfo_toplevel()
        top_window.bind("<Escape>", self.on_key_escape)

    def on_key_escape(self, event=None):
        widget = self.focus_get()
        if isinstance(widget, (tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        if self.on_retour:
            self.on_retour()

    def creer_header(self):
        header = tk.Frame(self, bg=ADMINLTE["navy"], height=62)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        left_zone = tk.Frame(header, bg=ADMINLTE["navy"])
        left_zone.pack(side="left", fill="y", padx=16)

        # Bouton Retour au format Pilule
        if self.on_retour:
            btn_box = tk.Canvas(left_zone, width=175, height=36, bg=ADMINLTE["navy"], bd=0, highlightthickness=0, cursor="hand2")
            btn_box.pack(side="left", pady=13)
            poly = draw_rounded_rect(btn_box, 1, 1, 174, 35, radius=10, fill="#1E293B", outline="#334155")
            text_icon = btn_box.create_text(22, 18, text="←", fill="#38BDF8", font=("Segoe UI", 12, "bold"))
            text_lbl = btn_box.create_text(85, 18, text="Tableau de bord", fill="#F8FAFC", font=("Segoe UI", 9, "bold"))
            badge_rect = draw_rounded_rect(btn_box, 136, 6, 166, 30, radius=5, fill="#0F172A", outline="#475569")
            text_badge = btn_box.create_text(151, 18, text="Échap", fill="#94A3B8", font=("Segoe UI", 7, "bold"))

            def _on_enter(e):
                btn_box.itemconfig(poly, fill=ADMINLTE["blue"], outline="#38BDF8")
                btn_box.itemconfig(text_icon, fill="#FFFFFF")
                btn_box.itemconfig(text_lbl, fill="#FFFFFF")

            def _on_leave(e):
                btn_box.itemconfig(poly, fill="#1E293B", outline="#334155")
                btn_box.itemconfig(text_icon, fill="#38BDF8")
                btn_box.itemconfig(text_lbl, fill="#F8FAFC")

            btn_box.bind("<Enter>", _on_enter)
            btn_box.bind("<Leave>", _on_leave)
            btn_box.bind("<Button-1>", lambda e: self.on_retour())

            sep = tk.Frame(left_zone, bg="#334155", width=1, height=26)
            sep.pack(side="left", padx=14, pady=18)

        title_box = tk.Frame(left_zone, bg=ADMINLTE["navy"])
        title_box.pack(side="left", fill="y", pady=11)
        tk.Label(title_box, text="JOURNAL DÉTAILLÉ DES VENTES", font=("Segoe UI", 13, "bold"), bg=ADMINLTE["navy"], fg="#FFFFFF").pack(anchor="w")
        tk.Label(title_box, text="Audit ligne par ligne, rentabilité unitaire et marges réelles", font=("Segoe UI", 8), bg=ADMINLTE["navy"], fg="#94A3B8").pack(anchor="w")

        right_box = tk.Frame(header, bg=ADMINLTE["navy"])
        right_box.pack(side="right", padx=20)
        tk.Label(right_box, text="● Données Synchronisées", font=("Segoe UI", 9, "bold"), bg="#1E293B", fg="#34D399", padx=12, pady=5).pack(side="right")

    def creer_small_boxes(self):
        kpi_bar = tk.Frame(self, bg=ADMINLTE["bg_app"])
        kpi_bar.pack(fill="x", padx=16, pady=(12, 6))

        for i in range(4):
            kpi_bar.columnconfigure(i, weight=1, uniform="box")

        # 1. Total Vendu (Cyan vif)
        self.box_ca = AdminLTESmallBox(kpi_bar, "Chiffre d'Affaires", "0 FBu", "0 lignes de vente", icon="💰",
                                       bg_color=ADMINLTE["blue"], footer_text="Total Ventes Enregistrées")
        self.box_ca.grid(row=0, column=0, padx=5, sticky="nsew")

        # 2. Bénéfice Net (Vert Émeraude)
        self.box_ben = AdminLTESmallBox(kpi_bar, "Bénéfice Net Total", "0 FBu", "Rentabilité nette", icon="📈",
                                        bg_color=ADMINLTE["green"], footer_text="Gain Réel Dégagé")
        self.box_ben.grid(row=0, column=1, padx=5, sticky="nsew")

        # 3. Quantité Vendue (Orange vif)
        self.box_qte = AdminLTESmallBox(kpi_bar, "Quantité Vendue", "0", "Articles sortis de stock", icon="📦",
                                        bg_color=ADMINLTE["yellow"], footer_text="Volume Physique Vendu")
        self.box_qte.grid(row=0, column=2, padx=5, sticky="nsew")

        # 4. Marge Moyenne (Violet Impérial)
        self.box_marge = AdminLTESmallBox(kpi_bar, "Taux de Marge Moy.", "0.0 %", "Marge globale", icon="🎯",
                                          bg_color=ADMINLTE["purple"], footer_text="Performance Commerciale")
        self.box_marge.grid(row=0, column=3, padx=5, sticky="nsew")

    def creer_filtres(self):
        card_filtre = tk.Frame(self, bg=ADMINLTE["card"], highlightbackground=ADMINLTE["border"], highlightthickness=1)
        card_filtre.pack(fill="x", padx=16, pady=6)

        inner = tk.Frame(card_filtre, bg=ADMINLTE["card"])
        inner.pack(fill="x", padx=12, pady=10)

        # Dates Du / Au
        tk.Label(inner, text="Du :", font=("Segoe UI", 9, "bold"), bg=ADMINLTE["card"], fg="#334155").pack(side="left", padx=(0, 4))
        self.txtDebut = tk.Entry(inner, width=11, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", bd=0, highlightbackground=ADMINLTE["border"], highlightthickness=1)
        self.txtDebut.pack(side="left", ipady=4, padx=(0, 2))
        tk.Button(inner, text="📅", font=("Segoe UI", 8), bg="#F1F5F9", relief="flat", bd=0, cursor="hand2",
                  command=lambda: self.ouvrir_calendrier(self.txtDebut)).pack(side="left", padx=(0, 10))

        tk.Label(inner, text="Au :", font=("Segoe UI", 9, "bold"), bg=ADMINLTE["card"], fg="#334155").pack(side="left", padx=(0, 4))
        self.txtFin = tk.Entry(inner, width=11, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", bd=0, highlightbackground=ADMINLTE["border"], highlightthickness=1)
        self.txtFin.pack(side="left", ipady=4, padx=(0, 2))
        tk.Button(inner, text="📅", font=("Segoe UI", 8), bg="#F1F5F9", relief="flat", bd=0, cursor="hand2",
                  command=lambda: self.ouvrir_calendrier(self.txtFin)).pack(side="left", padx=(0, 14))

        # Raccourcis de période rapides
        def set_periode(jours=None, ce_mois=False):
            self.txtFin.delete(0, tk.END)
            self.txtFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
            self.txtDebut.delete(0, tk.END)
            if ce_mois:
                debut_mois = datetime.now().replace(day=1)
                self.txtDebut.insert(0, debut_mois.strftime("%d-%m-%Y"))
            elif jours is not None:
                d = datetime.now() - timedelta(days=jours)
                self.txtDebut.insert(0, d.strftime("%d-%m-%Y"))
            else:
                self.txtDebut.insert(0, "01-01-2020")
            self.appliquer_filtres()

        tk.Button(inner, text="Aujourd'hui", font=("Segoe UI", 8, "bold"), bg="#E0F2FE", fg="#0369A1", bd=0, padx=8, pady=3, cursor="hand2",
                  command=lambda: set_periode(0)).pack(side="left", padx=2)
        tk.Button(inner, text="7 Jours", font=("Segoe UI", 8, "bold"), bg="#DCFCE7", fg="#15803D", bd=0, padx=8, pady=3, cursor="hand2",
                  command=lambda: set_periode(7)).pack(side="left", padx=2)
        tk.Button(inner, text="Ce Mois", font=("Segoe UI", 8, "bold"), bg="#F3E8FF", fg="#6D28D9", bd=0, padx=8, pady=3, cursor="hand2",
                  command=lambda: set_periode(ce_mois=True)).pack(side="left", padx=2)
        tk.Button(inner, text="Tout", font=("Segoe UI", 8, "bold"), bg="#F1F5F9", fg="#475569", bd=0, padx=8, pady=3, cursor="hand2",
                  command=lambda: set_periode(None)).pack(side="left", padx=2)

        # Recherche Produit
        tk.Label(inner, text="🔍 Produit :", font=("Segoe UI", 9, "bold"), bg=ADMINLTE["card"], fg="#334155").pack(side="left", padx=(14, 4))
        self.txtProd = tk.Entry(inner, width=14, font=("Segoe UI", 9), bg="#F8FAFC", bd=0, highlightbackground=ADMINLTE["border"], highlightthickness=1)
        self.txtProd.pack(side="left", ipady=4, padx=(0, 10))

        # Recherche Facture
        tk.Label(inner, text="🧾 Facture :", font=("Segoe UI", 9, "bold"), bg=ADMINLTE["card"], fg="#334155").pack(side="left", padx=(6, 4))
        self.txtFact = tk.Entry(inner, width=12, font=("Segoe UI", 9), bg="#F8FAFC", bd=0, highlightbackground=ADMINLTE["border"], highlightthickness=1)
        self.txtFact.pack(side="left", ipady=4, padx=(0, 14))

        # Boutons d'action
        RoundedButton(inner, "Réinitialiser", command=self.reset_filtres, icon="↺", bg_color="#64748B", hover_color="#475569", width=115, height=32, radius=8).pack(side="left", padx=4)
        RoundedButton(inner, "Supprimer Ligne", command=self.supprimer_ligne, icon="🗑", bg_color=ADMINLTE["red"], hover_color=ADMINLTE["red_dark"], width=135, height=32, radius=8).pack(side="right", padx=4)

        self.txtProd.bind("<KeyRelease>", lambda e: self.appliquer_filtres())
        self.txtFact.bind("<KeyRelease>", lambda e: self.appliquer_filtres())
        self.txtDebut.bind("<KeyRelease>", lambda e: self.appliquer_filtres())
        self.txtFin.bind("<KeyRelease>", lambda e: self.appliquer_filtres())

    def ouvrir_calendrier(self, entry_cible):
        top_cal = tk.Toplevel(self.winfo_toplevel())
        top_cal.title("Calendrier")
        top_cal.geometry("320x350")
        top_cal.configure(bg="white")
        top_cal.grab_set()
        top_cal.transient(self.winfo_toplevel())

        now = datetime.now()
        annee, mois = now.year, now.month

        frame_ctrl = tk.Frame(top_cal, bg="white")
        frame_ctrl.pack(fill="x", padx=10, pady=10)

        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white", fg=ADMINLTE["navy"])
        lbl_mois.pack(side="left")

        btn_box = tk.Frame(frame_ctrl, bg="white")
        btn_box.pack(side="right")

        frame_cal = tk.Frame(top_cal, bg="white")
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
                                      cursor="hand2", command=lambda j=jour, yy=y, mm=m: choisir(yy, mm, j))
                        if y == now.year and m == now.month and jour == now.day:
                            b.config(bg=ADMINLTE["blue"], fg="white", font=("Segoe UI", 9, "bold"))
                        b.grid(row=r, column=c, padx=1, pady=1)

        def choisir(y, m, d):
            entry_cible.delete(0, tk.END)
            entry_cible.insert(0, f"{d:02d}-{m:02d}-{y}")
            top_cal.destroy()
            self.appliquer_filtres()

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

        tk.Button(btn_box, text="◀", command=prec, bd=0, bg="#F1F5F9", font=("Segoe UI", 8), cursor="hand2").pack(side="left", padx=2)
        tk.Button(btn_box, text="▶", command=suiv, bd=0, bg="#F1F5F9", font=("Segoe UI", 8), cursor="hand2").pack(side="left", padx=2)

        dessiner(annee, mois)

    def creer_table(self):
        container = tk.Frame(self, bg=ADMINLTE["card"], highlightbackground=ADMINLTE["border"], highlightthickness=1)
        container.pack(fill="both", expand=True, padx=16, pady=(6, 14))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("DetailVente.Treeview", background=ADMINLTE["card"], foreground="#0F172A",
                        rowheight=32, fieldbackground=ADMINLTE["card"], font=("Segoe UI", 9), borderwidth=0)
        style.configure("DetailVente.Treeview.Heading", background=ADMINLTE["navy"], foreground="#FFFFFF",
                        font=("Segoe UI", 9, "bold"), relief="flat", padding=(6, 8))
        style.map("DetailVente.Treeview.Heading", background=[('active', '#1E293B')])
        style.map("DetailVente.Treeview", background=[('selected', '#DBEAFE')], foreground=[('selected', '#1E3A8A')])

        # Payé / Reste sont ceux de la FACTURE (ils sont les mêmes sur toutes
        # les lignes d'une même facture) : c'est le montant donné par le client
        # et la dette restante de cette vente.
        cols = ("id", "date", "facture", "produit", "qte", "unite", "pa", "pv", "total", "paye", "reste", "ben_u", "ben_t", "marge")
        self.table = ttk.Treeview(container, columns=cols, show="headings", style="DetailVente.Treeview")

        headers = [
            ("id", "ID", 50, "center"),
            ("date", "Date Vente", 130, "center"),
            ("facture", "N° Facture", 110, "center"),
            ("produit", "Désignation Produit", 220, "w"),
            ("qte", "Qté", 75, "center"),
            ("unite", "Unité", 75, "center"),
            ("pa", "P. Achat", 100, "e"),
            ("pv", "P. Vente", 105, "e"),
            ("total", "Total Vendu", 115, "e"),
            ("paye", "Payé (facture)", 100, "e"),
            ("reste", "Reste (facture)", 100, "e"),
            ("ben_u", "Bénéfice/U", 100, "e"),
            ("ben_t", "Bénéfice Total", 115, "e"),
            ("marge", "Marge %", 80, "center")
        ]

        for cid, text, w, align in headers:
            self.table.heading(cid, text=text, command=lambda c=cid: self.trier_colonne(c))
            self.table.column(cid, width=w, anchor=align)

        v_scroll = ttk.Scrollbar(container, orient="vertical", command=self.table.yview)
        h_scroll = ttk.Scrollbar(container, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.table.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.table.tag_configure("pair", background="#FFFFFF")
        self.table.tag_configure("impair", background="#F8FAFC")

    def charger_toutes_donnees(self):
        try:
            self.cur.execute("""
                SELECT dv.id, v.date_vente, v.numero_facture, p.nom, dv.quantite,
                       COALESCE(dv.unite, p.unite, 'pièce') as unite,
                       dv.prix_achat, dv.prix_vente, dv.total,
                       COALESCE(v.montant_paye, v.paye, 0) AS paye_facture,
                       COALESCE(v.reste, 0) AS reste_facture,
                       dv.benefice_unitaire, dv.benefice_total
                FROM detail_vente dv
                JOIN ventes v ON dv.vente_id = v.id
                JOIN produits p ON dv.produit_id = p.id
                ORDER BY v.date_vente DESC
            """)
            self.all_rows = self.cur.fetchall()
        except Exception as e:
            self.all_rows = []
            messagebox.showerror("Erreur Chargement", str(e))

    def appliquer_filtres(self):
        self.table.delete(*self.table.get_children())
        d_debut = parse_date(self.txtDebut.get().strip())
        d_fin = parse_date(self.txtFin.get().strip())
        prod_f = self.txtProd.get().strip().lower()
        fact_f = self.txtFact.get().strip().lower()

        filtrees = []
        for r in self.all_rows:
            dt = parse_date(str(r[1]))
            if d_debut and d_fin and dt:
                debut_j = d_debut.replace(hour=0, minute=0, second=0)
                fin_j = d_fin.replace(hour=23, minute=59, second=59)
                if not (debut_j <= dt <= fin_j):
                    continue
            if prod_f and (prod_f not in str(r[3]).lower() and prod_f not in str(r[5]).lower()):
                continue
            if fact_f and (fact_f not in str(r[2]).lower()):
                continue
            filtrees.append(r)

        tot_vendu = 0.0
        tot_ben = 0.0
        tot_qte = 0.0

        for idx, r in enumerate(filtrees):
            id_, date_raw, fact_, nom, qte, unite, pa, pv, tot, paye_f, reste_f, ben_u, ben_t = r
            qte_f = float(qte or 0)
            pa_f = float(pa or 0)
            pv_f = float(pv or 0)
            tot_f = float(tot or 0)
            ben_u_f = float(ben_u or 0)
            ben_t_f = float(ben_t or 0)

            date_affichee = formater_date_complete(date_raw)
            marge = ((pv_f - pa_f) / pa_f * 100) if pa_f != 0 else 0

            tag = "pair" if idx % 2 == 0 else "impair"
            self.table.insert("", tk.END, values=(
                str(id_),
                date_affichee,
                str(fact_),
                str(nom),
                fmt_nombre(qte_f),
                str(unite),
                fmt_full(pa_f),
                fmt_full(pv_f),
                fmt_full(tot_f),
                fmt_full(float(paye_f or 0)),
                fmt_full(float(reste_f or 0)),
                fmt_full(ben_u_f),
                fmt_full(ben_t_f),
                f"{marge:.1f} %"
            ), tags=(tag,))

            tot_vendu += tot_f
            tot_ben += ben_t_f
            tot_qte += qte_f

        # Actualisation des Small-Boxes AdminLTE
        self.box_ca.set_data(f"{fmt_full(tot_vendu)} FBu", f"{len(filtrees)} lignes de vente filtrées")
        self.box_ben.set_data(f"{fmt_full(tot_ben)} FBu", "Marge bénéficiaire nette")
        self.box_qte.set_data(f"{fmt_nombre(tot_qte)}", "Quantités physiques vendues")
        taux_marge = (tot_ben / tot_vendu * 100) if tot_vendu != 0 else 0
        self.box_marge.set_data(f"{taux_marge:.1f} %", "Taux de rentabilité global")

    def reset_filtres(self, apply=True):
        self.txtDebut.delete(0, tk.END)
        self.txtDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        self.txtFin.delete(0, tk.END)
        self.txtFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        self.txtProd.delete(0, tk.END)
        self.txtFact.delete(0, tk.END)
        if apply:
            self.appliquer_filtres()

    def trier_colonne(self, col):
        reverse = self.trier_ordre.get(col, False)
        data = [(self.table.set(k, col), k) for k in self.table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ', '').replace('%', '').replace('FBu', '') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)

        for idx, (val, k) in enumerate(data):
            self.table.move(k, '', idx)

        self.trier_ordre[col] = not reverse

    def supprimer_ligne(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner une ligne dans le tableau.")
            return

        vals = self.table.item(self.table.selection()[0])["values"]
        id_detail = int(vals[0])
        prod_nom = vals[3]
        qte_txt = vals[4]
        unite_txt = vals[5]

        if not messagebox.askyesno("Confirmation AdminLTE", f"Voulez-vous vraiment supprimer cette ligne de vente ?\n\nArticle : {prod_nom}\nQuantité : {qte_txt} {unite_txt}\n\nLe stock sera automatiquement réintégré au catalogue."):
            return

        try:
            self.cur.execute("SELECT produit_id, quantite, vente_id FROM detail_vente WHERE id=?", (id_detail,))
            row = self.cur.fetchone()
            if not row:
                messagebox.showerror("Erreur", "Ligne introuvable.")
                return

            prod_id, qte, vente_id = row

            # 1. Remise en stock
            self.cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (float(qte), int(prod_id)))

            # 2. Suppression de la ligne
            self.cur.execute("DELETE FROM detail_vente WHERE id=?", (id_detail,))

            # 3. Recalcul facture vente : montant, payé, reste.
            # Le payé ne peut pas dépasser le nouveau montant (si le client avait
            # déjà payé plus que ce qui reste après suppression de la ligne, l'excédent
            # devient un trop-perçu : reste = 0). Les deux colonnes "payé" sont
            # mises à jour ensemble pour rester cohérentes avec le trigger Dettes.
            self.cur.execute("SELECT IFNULL(SUM(total), 0) FROM detail_vente WHERE vente_id=?", (int(vente_id),))
            new_mont = self.cur.fetchone()[0] or 0.0
            self.cur.execute("SELECT COALESCE(montant_paye, paye, 0) FROM ventes WHERE id=?", (int(vente_id),))
            paye_actuel = self.cur.fetchone()[0] or 0.0
            paye_new = min(float(paye_actuel), float(new_mont))
            reste_new = max(0.0, float(new_mont) - paye_new)
            self.cur.execute("UPDATE ventes SET montant = ?, paye = ?, montant_paye = ?, reste = ? WHERE id = ?",
                             (float(new_mont), paye_new, paye_new, reste_new, int(vente_id)))
            # 3bis. Dette liée : elle suit le nouveau reste de la facture.
            # (Si la facture est entièrement couverte, la dette passe SOLDÉE.)
            self.cur.execute("""UPDATE dettes SET montant_restant = ?,
                statut = CASE WHEN ? <= 0 THEN 'SOLDEE'
                              WHEN ? < montant_initial THEN 'PARTIELLE'
                              ELSE 'EN_COURS' END
                WHERE vente_id = ? AND type_dette = 'CLIENT'""",
                (reste_new, reste_new, reste_new, int(vente_id)))

            # 4. Recalcul des bénéfices
            self.cur.execute("DELETE FROM benefices WHERE vente_id=?", (int(vente_id),))
            if float(new_mont) > 0:
                self.cur.execute("""
                    INSERT INTO benefices (vente_id, produit_id, prix_achat, prix_vente, quantite, benefice, date_calcul, unite)
                    SELECT vente_id, produit_id, prix_achat, prix_vente, quantite, benefice_total, ?, unite
                    FROM detail_vente WHERE vente_id=?
                """, (str(vals[1]), int(vente_id)))

            self.conn.commit()
            self.charger_toutes_donnees()
            self.appliquer_filtres()
            messagebox.showinfo("Succès", "Ligne supprimée avec succès. Le stock a été restitué.")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur", f"Échec lors de la suppression : {e}")

# Alias pour multi-importation
PageDetailVente = PageDetailVentes

# ==========================================
# EXÉCUTION INDÉPENDANTE (TEST THONNY)
# ==========================================
if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Journal Détail des Ventes - Version AdminLTE Pro")
    fenetre.geometry("1480x880")
    fenetre.configure(bg=ADMINLTE["bg_app"])
    fenetre.state('zoomed')

    app = PageDetailVentes(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
