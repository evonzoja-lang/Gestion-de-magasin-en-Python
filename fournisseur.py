import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3, os, sys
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
        self.create_text(w // 2, h - (footer_h // 2) - 2, text="Répertoire des partenaires  ›", fill="white", font=("Segoe UI", 7, "bold"))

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
                 border_color="#CBD5E1", focus_color=VIVID["blue"], radius=10, height=36,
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
                 fg_color="white", radius=10, height=36, width=130, font=("Segoe UI", 9, "bold"),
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
# CLASSE PRINCIPALE : PAGE FOURNISSEURS
# ==========================================
class PageFournisseurs(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=VIVID["bg_app"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()

        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.vider()
        self.charger()

    def verifier_schema(self):
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS fournisseurs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL UNIQUE,
                telephone TEXT,
                email TEXT,
                adresse TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except: pass

        style.configure(
            "AdminLTE.Treeview",
            background="#FFFFFF",
            foreground=VIVID["dark"],
            rowheight=36,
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
        tk.Label(t_box, text="GESTION DES FOURNISSEURS & PARTENAIRES", font=("Segoe UI", 11, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Répertoire des grossistes • Coordonnées de contact • Suivi d'approvisionnement", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        tk.Label(h_inner, text=f"📅 {datetime.now().strftime('%d/%m/%Y')}", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="#38BDF8").pack(side="right", padx=10)

        # CONTENEUR PRINCIPAL
        container = tk.Frame(self, bg=VIVID["bg_app"])
        container.pack(fill="both", expand=True, padx=20, pady=12)

        # 2. LES 4 SMALL-BOXES ADMINLTE VIVES
        kpi_row = tk.Frame(container, bg=VIVID["bg_app"])
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        self.box_total = AdminLteSmallBox(
            kpi_row, title="Total Fournisseurs", value="0", subtitle="Partenaires enregistrés",
            icon="🏢", bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"]
        )
        self.box_total.grid(row=0, column=0, sticky="nsew", padx=4)

        self.box_actifs = AdminLteSmallBox(
            kpi_row, title="Fournisseurs Actifs", value="0", subtitle="Avec commandes / achats",
            icon="✓", bg_color=VIVID["emerald"], footer_color=VIVID["emerald_dark"]
        )
        self.box_actifs.grid(row=0, column=1, sticky="nsew", padx=4)

        self.box_contacts = AdminLteSmallBox(
            kpi_row, title="Avec Coordonnées", value="0", subtitle="Téléphone ou email",
            icon="📞", bg_color=VIVID["cyan"], footer_color=VIVID["cyan_dark"]
        )
        self.box_contacts.grid(row=0, column=2, sticky="nsew", padx=4)

        self.box_achats = AdminLteSmallBox(
            kpi_row, title="Volume Achats", value="0 FBu", subtitle="Total des dépenses",
            icon="🛒", bg_color=VIVID["amber"], footer_color=VIVID["amber_dark"]
        )
        self.box_achats.grid(row=0, column=3, sticky="nsew", padx=4)

        # 3. FICHE FOURNISSEUR (FORMULAIRE ARRONDI ÉPURÉ)
        form_card = tk.Frame(container, bg="white", highlightbackground=VIVID["border"], highlightthickness=1)
        form_card.pack(fill="x", pady=(0, 12))

        f_header = tk.Frame(form_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground=VIVID["border"], highlightthickness=1)
        f_header.pack(fill="x")
        tk.Label(f_header, text="📝 FICHE DU FOURNISSEUR", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg=VIVID["dark"]).pack(side="left")
        self.lbl_mode = tk.Label(f_header, text="● Nouveau Fournisseur", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg=VIVID["blue"], padx=8, pady=2)
        self.lbl_mode.pack(side="left", padx=10)

        # Grille des 4 champs arrondis
        f_inputs = tk.Frame(form_card, bg="white", padx=16, pady=12)
        f_inputs.pack(fill="x")
        for i in range(4): f_inputs.grid_columnconfigure(i, weight=1)

        # 1. Nom
        c1 = tk.Frame(f_inputs, bg="white"); c1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(c1, text="Nom du Fournisseur *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["rose"]).pack(anchor="w")
        self.txtNom = RoundedEntry(c1, bg_parent="white", radius=8, height=36)
        self.txtNom.pack(fill="x", pady=(3, 0))

        # 2. Téléphone
        c2 = tk.Frame(f_inputs, bg="white"); c2.grid(row=0, column=1, sticky="nsew", padx=6)
        tk.Label(c2, text="Numéro de Téléphone", font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B").pack(anchor="w")
        self.txtTelephone = RoundedEntry(c2, bg_parent="white", radius=8, height=36)
        self.txtTelephone.pack(fill="x", pady=(3, 0))

        # 3. Email
        c3 = tk.Frame(f_inputs, bg="white"); c3.grid(row=0, column=2, sticky="nsew", padx=6)
        tk.Label(c3, text="Adresse Email", font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B").pack(anchor="w")
        self.txtEmail = RoundedEntry(c3, bg_parent="white", radius=8, height=36)
        self.txtEmail.pack(fill="x", pady=(3, 0))

        # 4. Adresse
        c4 = tk.Frame(f_inputs, bg="white"); c4.grid(row=0, column=3, sticky="nsew", padx=(6, 0))
        tk.Label(c4, text="Adresse Physique / Ville", font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B").pack(anchor="w")
        self.txtAdresse = RoundedEntry(c4, bg_parent="white", radius=8, height=36)
        self.txtAdresse.pack(fill="x", pady=(3, 0))

        # Barre des boutons d'actions arrondis
        btn_bar = tk.Frame(form_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground=VIVID["border"], highlightthickness=1)
        btn_bar.pack(fill="x")

        RoundedButton(btn_bar, "Ajouter Fournisseur", icon="＋", command=self.ajouter,
                      bg_color=VIVID["emerald"], hover_color=VIVID["emerald_dark"], radius=8, width=170, height=34, bg_parent="#F8FAFC").pack(side="left", padx=3)

        RoundedButton(btn_bar, "Modifier Sélection", icon="✎", command=self.modifier,
                      bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"], radius=8, width=160, height=34, bg_parent="#F8FAFC").pack(side="left", padx=3)

        RoundedButton(btn_bar, "Supprimer", icon="🗑", command=self.supprimer,
                      bg_color=VIVID["rose"], hover_color=VIVID["rose_dark"], radius=8, width=120, height=34, bg_parent="#F8FAFC").pack(side="left", padx=3)

        RoundedButton(btn_bar, "Vider Formulaire", icon="↺", command=self.vider,
                      bg_color="#E2E8F0", hover_color="#CBD5E1", fg_color="#334155", radius=8, width=140, height=34, bg_parent="#F8FAFC").pack(side="right", padx=3)

        # 4. TABLEAU DE DONNÉES AVEC RECHERCHE EN DIRECT
        table_card = tk.Frame(container, bg="white", highlightbackground=VIVID["border"], highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        tb = tk.Frame(table_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground=VIVID["border"], highlightthickness=1)
        tb.pack(fill="x")
        tk.Label(tb, text="📋 RÉPERTOIRE OFFICIEL DES FOURNISSEURS", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg=VIVID["dark"]).pack(side="left")

        self.lbl_count = tk.Label(tb, text="", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg=VIVID["blue"], padx=8, pady=2)
        self.lbl_count.pack(side="left", padx=10)

        # Recherche arrondie
        sbox = tk.Frame(tb, bg="#F8FAFC")
        sbox.pack(side="right")
        tk.Label(sbox, text="🔍", bg="#F8FAFC", fg=VIVID["blue"], font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
        self.txtRecherche = RoundedEntry(sbox, bg_parent="#F8FAFC", entry_bg="white", border_color="#BFDBFE",
                                         focus_color=VIVID["blue"], radius=8, height=30, width=28)
        self.txtRecherche.pack(side="left")
        self.txtRecherche.bind("<KeyRelease>", lambda e: self.charger())

        # Grille
        t_frame = tk.Frame(table_card, bg="white")
        t_frame.pack(fill="both", expand=True, padx=12, pady=10)

        colonnes = ("ID", "Nom", "Téléphone", "Email", "Adresse", "Achats", "Statut")
        self.table = ttk.Treeview(t_frame, columns=colonnes, show="headings", style="AdminLTE.Treeview", height=12)

        self.table.heading("ID", text="#")
        self.table.heading("Nom", text="NOM DU FOURNISSEUR")
        self.table.heading("Téléphone", text="TÉLÉPHONE")
        self.table.heading("Email", text="EMAIL")
        self.table.heading("Adresse", text="ADRESSE / VILLE")
        self.table.heading("Achats", text="TOTAL ACHATS")
        self.table.heading("Statut", text="ÉTAT")

        self.table.column("ID", width=50, anchor="center")
        self.table.column("Nom", width=220, anchor="w")
        self.table.column("Téléphone", width=140, anchor="center")
        self.table.column("Email", width=200, anchor="w")
        self.table.column("Adresse", width=220, anchor="w")
        self.table.column("Achats", width=140, anchor="e")
        self.table.column("Statut", width=120, anchor="center")

        self.table.tag_configure("actif", background="#FFFFFF", foreground=VIVID["dark"])
        self.table.tag_configure("nouveau", background="#FFFBEB", foreground=VIVID["amber"])

        scroll = ttk.Scrollbar(t_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.table.bind("<<TreeviewSelect>>", self.selection)
        self.table.bind("<Double-1>", lambda e: self.txtNom.focus())

    def charger(self):
        self.table.delete(*self.table.get_children())
        mot = f"%{self.txtRecherche.get().strip()}%"

        # Récupère tous les fournisseurs avec leur total d'achats s'il existe
        try:
            self.cur.execute("""
                SELECT f.id, f.nom, f.telephone, f.email, f.adresse,
                       (SELECT IFNULL(SUM(a.montant), 0) FROM achats a WHERE a.fournisseur = f.id OR a.fournisseur_id = f.id) as tot_achats
                FROM fournisseurs f
                WHERE f.nom LIKE ? OR f.telephone LIKE ? OR f.email LIKE ? OR f.adresse LIKE ?
                ORDER BY f.nom ASC
            """, (mot, mot, mot, mot))
        except:
            self.cur.execute("""
                SELECT f.id, f.nom, f.telephone, f.email, f.adresse,
                       (SELECT IFNULL(SUM(a.montant), 0) FROM achats a WHERE a.fournisseur = f.id) as tot_achats
                FROM fournisseurs f
                WHERE f.nom LIKE ? OR f.telephone LIKE ? OR f.email LIKE ? OR f.adresse LIKE ?
                ORDER BY f.nom ASC
            """, (mot, mot, mot, mot))

        rows = self.cur.fetchall()
        total_fournisseurs = len(rows)
        actifs = 0
        avec_contact = 0
        total_depense = 0

        for id_, nom, tel, email, adr, tot in rows:
            montant_achats = float(tot or 0)
            total_depense += montant_achats

            if (tel and tel.strip()) or (email and email.strip()):
                avec_contact += 1

            if montant_achats > 0:
                actifs += 1
                statut = "● Actif"
                tag = "actif"
            else:
                statut = "○ Nouveau"
                tag = "nouveau"

            achats_str = f"{fmt_full(montant_achats)} FBu" if montant_achats > 0 else "0 FBu"

            self.table.insert("", tk.END, values=(
                id_, nom, tel or "—", email or "—", adr or "—", achats_str, statut
            ), tags=(tag,))

        # Mise à jour des Small-Boxes AdminLTE
        self.box_total.set_val(total_fournisseurs)
        self.box_actifs.set_val(actifs)
        self.box_contacts.set_val(avec_contact)
        self.box_achats.set_val(f"{fmt_full(total_depense)} FBu")

        self.lbl_count.config(text=f"{total_fournisseurs} partenaire(s)")

    def vider(self):
        self.lbl_mode.config(text="● Nouveau Fournisseur", bg="#EFF6FF", fg=VIVID["blue"])
        self.txtNom.delete(0, tk.END)
        self.txtTelephone.delete(0, tk.END)
        self.txtEmail.delete(0, tk.END)
        self.txtAdresse.delete(0, tk.END)
        if self.table.selection():
            self.table.selection_remove(self.table.selection())
        self.txtNom.focus()

    def selection(self, event):
        if not self.table.selection(): return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.lbl_mode.config(text=f"✎ Édition : #{vals[0]} - {vals[1][:22]}", bg="#FFFBEB", fg=VIVID["amber"])
        self.txtNom.delete(0, tk.END); self.txtNom.insert(0, vals[1] or "")
        self.txtTelephone.delete(0, tk.END); self.txtTelephone.insert(0, "" if vals[2] == "—" else (vals[2] or ""))
        self.txtEmail.delete(0, tk.END); self.txtEmail.insert(0, "" if vals[3] == "—" else (vals[3] or ""))
        self.txtAdresse.delete(0, tk.END); self.txtAdresse.insert(0, "" if vals[4] == "—" else (vals[4] or ""))

    def ajouter(self):
        nom = self.txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Champs requis", "Le nom du fournisseur est obligatoire.")
            self.txtNom.focus()
            return
        if len(nom) < 2:
            messagebox.showwarning("Nom trop court", "Le nom doit comporter au moins 2 caractères.")
            return

        tel = self.txtTelephone.get().strip()
        email = self.txtEmail.get().strip()
        adr = self.txtAdresse.get().strip()

        try:
            self.cur.execute("""
                INSERT INTO fournisseurs (nom, telephone, email, adresse)
                VALUES (?, ?, ?, ?)
            """, (nom, tel, email, adr))
            self.conn.commit()
            self.vider()
            self.charger()
            messagebox.showinfo("Succès", f"Le fournisseur '{nom}' a été enregistré avec succès !")
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", f"Un fournisseur portant le nom '{nom}' existe déjà.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def modifier(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner un fournisseur dans la liste.")
            return

        id_sel = self.table.item(self.table.selection()[0])["values"][0]
        nom = self.txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Champs requis", "Le nom du fournisseur est obligatoire.")
            self.txtNom.focus()
            return

        tel = self.txtTelephone.get().strip()
        email = self.txtEmail.get().strip()
        adr = self.txtAdresse.get().strip()

        try:
            self.cur.execute("""
                UPDATE fournisseurs
                SET nom = ?, telephone = ?, email = ?, adresse = ?
                WHERE id = ?
            """, (nom, tel, email, adr, id_sel))
            self.conn.commit()
            self.charger()
            messagebox.showinfo("Succès", "Fiche fournisseur mise à jour avec succès.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Un autre fournisseur porte déjà ce nom.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def supprimer(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection requise", "Veuillez sélectionner un fournisseur à supprimer.")
            return

        vals = self.table.item(self.table.selection()[0])["values"]
        id_sel = vals[0]
        nom = vals[1]

        # Contrôle de sécurité : vérification des achats associés
        nb_achats = 0
        try:
            self.cur.execute("SELECT COUNT(*) FROM achats WHERE fournisseur = ? OR fournisseur_id = ?", (id_sel, id_sel))
            nb_achats = self.cur.fetchone()[0] or 0
        except:
            try:
                self.cur.execute("SELECT COUNT(*) FROM achats WHERE fournisseur = ?", (id_sel,))
                nb_achats = self.cur.fetchone()[0] or 0
            except:
                try:
                    self.cur.execute("SELECT COUNT(*) FROM achats WHERE fournisseur_id = ?", (id_sel,))
                    nb_achats = self.cur.fetchone()[0] or 0
                except: pass

        if nb_achats > 0:
            messagebox.showerror(
                "Action bloquée",
                f"Impossible de supprimer le fournisseur '{nom}' :\n"
                f"Ce partenaire est lié à {nb_achats} opération(s) d'achat enregistrée(s).\n\n"
                f"La suppression briserait l'historique comptable de vos approvisionnements."
            )
            return

        if not messagebox.askyesno("Confirmation", f"Êtes-vous sûr de vouloir supprimer définitivement le fournisseur '{nom}' ?\nCette action est irréversible."):
            return

        try:
            self.cur.execute("DELETE FROM fournisseurs WHERE id = ?", (id_sel,))
            self.conn.commit()
            self.charger()
            self.vider()
            messagebox.showinfo("Supprimé", f"Le fournisseur '{nom}' a été supprimé avec succès.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

# Alias pour compatibilité multi-import
PageFournisseur = PageFournisseurs

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Gestion des Fournisseurs - AdminLTE Pro")
    fenetre.geometry("1200x750")
    fenetre.configure(bg=VIVID["bg_app"])
    fenetre.state('zoomed')

    app = PageFournisseurs(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()