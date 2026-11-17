"""dettes.py — Page Dettes + Restitutions (remboursements).
S'ouvre DANS main.py : PageDettes(parent, on_retour, db_path)
Tables : dettes(id, type_dette CLIENT/FOURNISSEUR, tiers, vente_id, achat_id, libelle,
               montant_initial, montant_restant, date_dette, date_echeance, statut, ...)
         restitutions_dettes(id, dette_id, date_paiement, montant, mode_paiement, ...)
Le trigger trg_restitution_maj_dette met à jour montant_restant + statut tout seul,
ET la vente liée (ventes.reste / ventes.montant_paye) pour que la vente ne reste
pas "à crédit" alors que sa dette est remboursée.
Vendeur autorisé : c'est lui qui encaisse les restitutions des clients.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3, os, sys
from datetime import datetime

try:
    import protection
    protection.proteger()
except Exception:
    pass

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(BASE_DIR, "session.txt")
BG = "#EEF2FF"; CARD = "#FFFFFF"; BORDER = "#CBD5E1"
VIVID = {"blue": "#2563EB", "blue_dark": "#1D4ED8", "emerald": "#10B981", "emerald_dark": "#059669",
         "amber": "#F59E0B", "amber_dark": "#D97706", "rose": "#F43F5E", "rose_dark": "#E11D48",
         "cyan": "#06B6D4", "cyan_dark": "#0891B2", "violet": "#8B5CF6", "violet_dark": "#7C3AED",
         "dark": "#1E1B4B", "card": "#FFFFFF", "border": "#CBD5E1", "bg_app": "#EEF2FF"}

def lire_session():
    try:
        with open(SESSION_PATH, encoding="utf-8") as f:
            l = [x.strip() for x in f.readlines()]
            return l[1] if len(l) > 1 else "", l[3] if len(l) > 3 else ""
    except Exception:
        return "", ""

def fmt(n):
    try:
        v = float(n or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ")
    except Exception:
        return "0"

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    r = max(2, min(radius, min(abs(x2 - x1) / 2, abs(y2 - y1) / 2)))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, **kwargs, smooth=True)

MODES = ["Espèces", "Mobile Money", "Banque", "Autre"]

class PageDettes(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=BG)
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH
        self.nom_user, self.role = lire_session()
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cur = self.conn.cursor()
        self.selected_id = None
        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.charger()

    def verifier_schema(self):
        self.cur.execute("""CREATE TABLE IF NOT EXISTS dettes(
            id INTEGER PRIMARY KEY AUTOINCREMENT, type_dette TEXT NOT NULL CHECK(type_dette IN ('CLIENT','FOURNISSEUR')),
            tiers TEXT NOT NULL, tiers_id INTEGER, vente_id INTEGER, achat_id INTEGER, libelle TEXT,
            montant_initial REAL NOT NULL DEFAULT 0, montant_restant REAL NOT NULL DEFAULT 0,
            date_dette TEXT NOT NULL DEFAULT (date('now','localtime')), date_echeance TEXT,
            statut TEXT NOT NULL DEFAULT 'EN_COURS' CHECK(statut IN ('EN_COURS','PARTIELLE','SOLDEE')),
            utilisateur TEXT, observation TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        self.cur.execute("""CREATE TABLE IF NOT EXISTS restitutions_dettes(
            id INTEGER PRIMARY KEY AUTOINCREMENT, dette_id INTEGER NOT NULL,
            date_paiement TEXT NOT NULL DEFAULT (date('now','localtime')), montant REAL NOT NULL DEFAULT 0,
            mode_paiement TEXT, utilisateur TEXT, observation TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(dette_id) REFERENCES dettes(id))""")
        self.cur.execute("CREATE INDEX IF NOT EXISTS idx_dettes_type ON dettes(type_dette)")
        self.cur.execute("CREATE INDEX IF NOT EXISTS idx_dettes_statut ON dettes(statut)")
        self.cur.execute("CREATE INDEX IF NOT EXISTS idx_restitutions_dette ON restitutions_dettes(dette_id)")
        # Trigger : restitution -> restant + statut automatiques + VENTE LIÉE.
        # Sans ça, la dette passait SOLDÉE mais la vente gardait son ancien reste :
        # le dashboard (créances) et le détail des ventes la montraient encore "à crédit".
        self.cur.execute("DROP TRIGGER IF EXISTS trg_restitution_maj_dette")
        self.cur.execute("""CREATE TRIGGER trg_restitution_maj_dette AFTER INSERT ON restitutions_dettes BEGIN
            UPDATE dettes SET montant_restant = MAX(0, montant_restant - NEW.montant),
                statut = CASE WHEN MAX(0, montant_restant - NEW.montant) <= 0 THEN 'SOLDEE'
                              WHEN MAX(0, montant_restant - NEW.montant) < montant_initial THEN 'PARTIELLE'
                              ELSE 'EN_COURS' END WHERE id = NEW.dette_id;
            UPDATE ventes SET reste = MAX(0, reste - NEW.montant),
                montant_paye = montant_paye + NEW.montant
                WHERE id = (SELECT vente_id FROM dettes
                            WHERE id = NEW.dette_id AND type_dette = 'CLIENT');
        END""")
        # Rattrapage des anciennes données : dettes déjà remboursées (partiellement ou
        # totalement) AVANT cette correction, dont la vente a gardé l'ancien reste.
        # On ne fait que DIMINUER le reste de la vente (jamais l'augmenter) pour ne pas
        # écraser un paiement enregistré directement sur la vente.
        self.cur.execute("""UPDATE ventes SET reste = (SELECT montant_restant FROM dettes
                              WHERE dettes.vente_id = ventes.id AND dettes.type_dette = 'CLIENT'),
                              montant_paye = montant - (SELECT montant_restant FROM dettes
                              WHERE dettes.vente_id = ventes.id AND dettes.type_dette = 'CLIENT')
                          WHERE EXISTS (SELECT 1 FROM dettes
                              WHERE dettes.vente_id = ventes.id AND dettes.type_dette = 'CLIENT'
                              AND dettes.montant_restant < ventes.reste)""")
        self.cur.execute("""CREATE VIEW IF NOT EXISTS vue_dettes_ouvertes AS SELECT d.*,
            IFNULL((SELECT SUM(montant) FROM restitutions_dettes r WHERE r.dette_id = d.id), 0) AS total_restitue
            FROM dettes d WHERE d.statut != 'SOLDEE'""")
        self.conn.commit()

    def configurer_styles(self):
        s = ttk.Style()
        try: s.theme_use("clam")
        except Exception: pass
        s.configure("Treeview", rowheight=34, font=("Segoe UI", 10))
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        s.configure("AdminLTE.Treeview", background="#FFFFFF", foreground=VIVID["dark"], rowheight=34, fieldbackground="#FFFFFF", font=("Segoe UI", 10), borderwidth=0)
        s.configure("AdminLTE.Treeview.Heading", background=VIVID["dark"], foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), relief="flat", borderwidth=0, padding=(6, 8))
        s.map("AdminLTE.Treeview", background=[("selected", "#EFF6FF")], foreground=[("selected", VIVID["blue"])])

    def _on_molette(self, event=None):
        # Molette sur toute la page -> fait défiler le contenu (formulaire + listes).
        # Garde-fou : si la page / le canvas n'existe plus, on détache le bind.
        try:
            if not self.winfo_exists():
                raise tk.TclError("page détruite")
            canvas = getattr(self, "_corps_canvas", None)
            if canvas is None or not canvas.winfo_exists():
                raise tk.TclError("canvas détruit")
            if getattr(event, "num", 0) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", 0) == 5:
                canvas.yview_scroll(1, "units")
            else:
                canvas.yview_scroll(int(-1 * (getattr(event, "delta", 0) / 120)), "units")
        except Exception:
            try:
                self.unbind_all("<MouseWheel>")
            except Exception:
                pass

    def detruire(self):
        try: self.unbind_all("<MouseWheel>")
        except Exception: pass
        try: self.unbind_all("<Button-4>")
        except Exception: pass
        try: self.unbind_all("<Button-5>")
        except Exception: pass
        try: self.conn.close()
        except Exception: pass
        self.destroy()

    def action_retour(self):
        if self.on_retour: self.on_retour()

    def creer_interface(self):
        header = tk.Frame(self, bg=VIVID["dark"], height=64); header.pack(fill="x"); header.pack_propagate(False)
        lz = tk.Frame(header, bg=VIVID["dark"]); lz.pack(side="left", fill="y", padx=16)
        if self.on_retour:
            b = tk.Canvas(lz, width=175, height=36, bg=VIVID["dark"], bd=0, highlightthickness=0, cursor="hand2")
            b.pack(side="left", pady=14)
            draw_rounded_rect(b, 1, 1, 174, 35, radius=10, fill="#312E81", outline="#334155")
            b.create_text(22, 18, text="←", fill="#60A5FA", font=("Segoe UI", 12, "bold"))
            b.create_text(85, 18, text="Tableau de bord", fill="#F8FAFC", font=("Segoe UI", 9, "bold"))
            b.bind("<Button-1>", lambda e: self.action_retour())
            tk.Frame(lz, bg="#334155", width=1, height=26).pack(side="left", padx=14, pady=19)
        tb = tk.Frame(lz, bg=VIVID["dark"]); tb.pack(side="left", fill="y", pady=11)
        tk.Label(tb, text="🤝 DETTES & RESTITUTIONS", font=("Segoe UI", 13, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(tb, text="Clients qui nous doivent / Nous devons aux fournisseurs + remboursements", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        kpi = tk.Frame(self, bg=BG); kpi.pack(fill="x", padx=20, pady=(12, 4))
        for i in range(4): kpi.columnconfigure(i, weight=1, minsize=110, uniform="kpi")
        self.lbl_kpi = []
        self._kpi_cards = []
        for i, (titre, coul) in enumerate([("Clients nous doivent", VIVID["emerald"]), ("Nous devons (fournisseurs)", VIVID["rose"]),
                                          ("Restitué ce mois", VIVID["blue"]), ("Dettes ouvertes", VIVID["amber"])]):
            f = tk.Frame(kpi, bg=coul); f.grid(row=0, column=i, padx=4, sticky="nsew")
            self._kpi_cards.append(f)
            tk.Label(f, text=titre.upper(), font=("Segoe UI", 8, "bold"), bg=coul, fg="#EEF2FF", wraplength=150, justify="left").pack(anchor="w", padx=12, pady=(8, 0))
            v = tk.Label(f, text="0 FBu", font=("Segoe UI", 16, "bold"), bg=coul, fg="white"); v.pack(anchor="w", padx=12, pady=(0, 8))
            self.lbl_kpi.append(v)
            # Chiffre adaptatif : la police rétrécit (16 -> 9) quand la carte est étroite,
            # au lieu de déborder / se faire couper sur un petit écran.
            def _adapter(e, lbl=v):
                lbl.config(font=("Segoe UI", max(9, min(16, e.width // 11)), "bold"))
            f.bind("<Configure>", _adapter)

        # Téléphone : 4 KPI de front = 4 cartes écrasées, chiffres coupés.
        # En dessous de 480 px de large, on passe en 2x2 : chaque KPI garde ~50% de la largeur.
        def _regriller_kpi(e=None, _kpi=kpi, _cards=self._kpi_cards):
            nb = 2 if _kpi.winfo_width() < 480 else 4
            for i in range(4):
                _kpi.grid_columnconfigure(i, weight=1 if i < nb else 0, minsize=0 if i >= nb else 110, uniform="kpi")
            for idx, card in enumerate(_cards):
                card.grid(row=idx // nb, column=idx % nb, sticky="nsew", padx=4, pady=3)
        kpi.bind("<Configure>", _regriller_kpi)

        # --- Contenu défilant : Canvas + Scrollbar verticale ---
        # Le header + les KPI restent fixes en haut, tout le reste défile.
        corps_wrap = tk.Frame(self, bg=BG); corps_wrap.pack(fill="both", expand=True, padx=20, pady=8)
        self._corps_canvas = tk.Canvas(corps_wrap, bg=BG, highlightthickness=0)
        corps_scroll = ttk.Scrollbar(corps_wrap, orient="vertical", command=self._corps_canvas.yview)
        self._corps_canvas.configure(yscrollcommand=corps_scroll.set)
        corps_scroll.pack(side="right", fill="y")
        self._corps_canvas.pack(side="left", fill="both", expand=True)
        corps = tk.Frame(self._corps_canvas, bg=BG)
        corps_win = self._corps_canvas.create_window((0, 0), window=corps, anchor="nw")
        corps.bind("<Configure>", lambda e: self._corps_canvas.configure(scrollregion=self._corps_canvas.bbox("all")))
        self._corps_canvas.bind("<Configure>", lambda e: self._corps_canvas.itemconfig(corps_win, width=e.width))
        self.bind_all("<MouseWheel>", self._on_molette)
        self.bind_all("<Button-4>", self._on_molette)  # Linux : molette haut
        self.bind_all("<Button-5>", self._on_molette)  # Linux : molette bas
        corps.columnconfigure(0, weight=0, minsize=350); corps.columnconfigure(1, weight=1)

        # --- Colonne gauche : nouvelle dette + restitution ---
        gauche = tk.Frame(corps, bg=BG); gauche.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        form = tk.Frame(gauche, bg=CARD, highlightbackground=BORDER, highlightthickness=1); form.pack(fill="x")
        tk.Label(form, text="＋ Nouvelle dette", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        def champ(parent, label, widget):
            tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14)
            widget.pack(fill="x", padx=14, pady=(0, 8)); return widget
        self.cb_type = champ(form, "Qui doit à qui ?", ttk.Combobox(form, values=["CLIENT — le client nous doit", "FOURNISSEUR — nous devons au fournisseur"], font=("Segoe UI", 10), state="readonly"))
        self.cb_type.set("CLIENT — le client nous doit")
        self.cb_tiers = champ(form, "Nom du client / fournisseur", ttk.Combobox(form, font=("Segoe UI", 10)))
        self._remplir_tiers()
        self.e_montant = champ(form, "Montant de la dette (FBu)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_date = champ(form, "Date de la dette (AAAA-MM-JJ)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.e_echeance = champ(form, "Échéance (optionnel)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_lib = champ(form, "Libellé (ex: Vente à crédit)", tk.Entry(form, font=("Segoe UI", 10)))
        btns = tk.Frame(form, bg=CARD); btns.pack(fill="x", padx=14, pady=(4, 6))
        tk.Button(btns, text="＋ Créer la dette", bg=VIVID["emerald"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.ajouter).pack(side="left", padx=2)
        tk.Button(btns, text="🗑 Supprimer", bg=VIVID["rose"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.supprimer).pack(side="left", padx=2)
        tk.Button(btns, text="Vider", bg="#64748B", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.vider).pack(side="left", padx=2)
        tk.Button(form, text="⬇ Importer les créances des ventes à crédit", bg=VIVID["cyan"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.importer_creances).pack(fill="x", padx=14, pady=(0, 12))

        # Restitution
        rest = tk.Frame(gauche, bg=CARD, highlightbackground=BORDER, highlightthickness=1); rest.pack(fill="x", pady=(10, 0))
        tk.Label(rest, text="💵 Enregistrer une restitution", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        self.lbl_dette_sel = tk.Label(rest, text="Sélectionne une dette dans la liste →", font=("Segoe UI", 9, "italic"), bg=CARD, fg="#64748B")
        self.lbl_dette_sel.pack(anchor="w", padx=14)
        self.e_rest_montant = champ(rest, "Montant remboursé (FBu)", tk.Entry(rest, font=("Segoe UI", 10)))
        self.e_rest_date = champ(rest, "Date du paiement", tk.Entry(rest, font=("Segoe UI", 10)))
        self.e_rest_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.cb_rest_mode = champ(rest, "Mode de paiement", ttk.Combobox(rest, values=MODES, font=("Segoe UI", 10), state="readonly"))
        self.cb_rest_mode.set("Espèces")
        tk.Button(rest, text="✅ Valider la restitution", bg=VIVID["blue"], fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=10, pady=8, cursor="hand2", command=self.restituer).pack(fill="x", padx=14, pady=(4, 14))

        # --- Colonne droite : liste + historique ---
        droite = tk.Frame(corps, bg=CARD, highlightbackground=BORDER, highlightthickness=1); droite.grid(row=0, column=1, sticky="nsew")
        tk.Label(droite, text="📋 Liste des dettes", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        filtres = tk.Frame(droite, bg=CARD); filtres.pack(fill="x", padx=14)
        tk.Label(filtres, text="Recherche :", font=("Segoe UI", 9), bg=CARD).pack(side="left")
        self.e_rech = tk.Entry(filtres, font=("Segoe UI", 10), width=20); self.e_rech.pack(side="left", padx=6)
        self.e_rech.bind("<KeyRelease>", lambda e: self.charger())
        self.cb_f_statut = ttk.Combobox(filtres, values=["Ouvertes", "Toutes", "Soldées"], font=("Segoe UI", 10), state="readonly", width=12)
        self.cb_f_statut.set("Ouvertes"); self.cb_f_statut.pack(side="left", padx=6)
        self.cb_f_statut.bind("<<ComboboxSelected>>", lambda e: self.charger())
        self.cb_f_type = ttk.Combobox(filtres, values=["Tous", "CLIENT", "FOURNISSEUR"], font=("Segoe UI", 10), state="readonly", width=12)
        self.cb_f_type.set("Tous"); self.cb_f_type.pack(side="left", padx=6)
        self.cb_f_type.bind("<<ComboboxSelected>>", lambda e: self.charger())
        cols = ("id", "type", "tiers", "initial", "restant", "statut", "echeance")
        table_wrap = tk.Frame(droite, bg=CARD); table_wrap.pack(fill="both", expand=True, padx=14, pady=10)
        self.table = ttk.Treeview(table_wrap, columns=cols, show="headings", style="AdminLTE.Treeview", height=10)
        for c, t, w in [("id", "#", 40), ("type", "Type", 110), ("tiers", "Tiers", 170), ("initial", "Initial", 110), ("restant", "Restant", 110), ("statut", "Statut", 100), ("echeance", "Échéance", 100)]:
            self.table.heading(c, text=t); self.table.column(c, width=w, anchor="w" if c not in ("initial", "restant") else "e")
        scroll_table_y = ttk.Scrollbar(table_wrap, orient="vertical", command=self.table.yview)
        scroll_table_x = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scroll_table_y.set, xscrollcommand=scroll_table_x.set)
        scroll_table_y.pack(side="right", fill="y")
        scroll_table_x.pack(side="bottom", fill="x")
        self.table.pack(side="left", fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        tk.Label(droite, text="🧾 Historique des restitutions de la dette sélectionnée", font=("Segoe UI", 10, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14)
        cols2 = ("date", "montant", "mode")
        rest_wrap = tk.Frame(droite, bg=CARD); rest_wrap.pack(fill="x", padx=14, pady=(4, 14))
        self.table_rest = ttk.Treeview(rest_wrap, columns=cols2, show="headings", style="AdminLTE.Treeview", height=5)
        for c, t, w in [("date", "Date", 140), ("montant", "Montant", 140), ("mode", "Mode", 140)]:
            self.table_rest.heading(c, text=t); self.table_rest.column(c, width=w, anchor="w" if c != "montant" else "e")
        scroll_rest_y = ttk.Scrollbar(rest_wrap, orient="vertical", command=self.table_rest.yview)
        self.table_rest.configure(yscrollcommand=scroll_rest_y.set)
        scroll_rest_y.pack(side="right", fill="y")
        self.table_rest.pack(side="left", fill="both", expand=True)

    def _remplir_tiers(self):
        noms = []
        for tbl, col in [("fournisseurs", "nom"), ("ventes", "client")]:
            try:
                self.cur.execute(f"SELECT DISTINCT {col} FROM {tbl} WHERE {col} IS NOT NULL AND {col} != '' ORDER BY {col}")
                noms += [r[0] for r in self.cur.fetchall()]
            except Exception: pass
        self.cb_tiers["values"] = sorted(set(noms))

    def charger(self):
        try:
            q, p = " WHERE 1=1", []
            if self.cb_f_statut.get() == "Ouvertes": q += " AND statut != 'SOLDEE'"
            elif self.cb_f_statut.get() == "Soldées": q += " AND statut = 'SOLDEE'"
            if self.cb_f_type.get() != "Tous": q += " AND type_dette=?"; p.append(self.cb_f_type.get())
            if self.e_rech.get().strip():
                q += " AND (tiers LIKE ? OR libelle LIKE ?)"; p += [f"%{self.e_rech.get().strip()}%", f"%{self.e_rech.get().strip()}%"]
            self.cur.execute(f"SELECT id, type_dette, tiers, montant_initial, montant_restant, statut, date_echeance FROM dettes {q} ORDER BY statut, id DESC", p)
            rows = self.cur.fetchall()
            for it in self.table.get_children(): self.table.delete(it)
            for r in rows:
                self.table.insert("", tk.END, values=(r[0], r[1], r[2], f"{fmt(r[3])} FBu", f"{fmt(r[4])} FBu", r[5], str(r[6] or "")[:10]))
            self.cur.execute("SELECT IFNULL(SUM(montant_restant),0) FROM dettes WHERE type_dette='CLIENT' AND statut != 'SOLDEE'"); a_recevoir = self.cur.fetchone()[0]
            self.cur.execute("SELECT IFNULL(SUM(montant_restant),0) FROM dettes WHERE type_dette='FOURNISSEUR' AND statut != 'SOLDEE'"); a_payer = self.cur.fetchone()[0]
            mois = datetime.now().strftime("%Y-%m")
            self.cur.execute("SELECT IFNULL(SUM(montant),0) FROM restitutions_dettes WHERE date_paiement LIKE ?", (f"{mois}%",)); rest_mois = self.cur.fetchone()[0]
            self.cur.execute("SELECT COUNT(*) FROM dettes WHERE statut != 'SOLDEE'"); nb = self.cur.fetchone()[0]
            for lbl, val in zip(self.lbl_kpi, [f"{fmt(a_recevoir)} FBu", f"{fmt(a_payer)} FBu", f"{fmt(rest_mois)} FBu", f"{int(nb)}"]):
                lbl.config(text=val)
            self._remplir_tiers()
        except Exception as e:
            print("charger dettes:", e)

    def charger_historique(self):
        for it in self.table_rest.get_children(): self.table_rest.delete(it)
        if self.selected_id is None: return
        self.cur.execute("SELECT date_paiement, montant, mode_paiement FROM restitutions_dettes WHERE dette_id=? ORDER BY date_paiement DESC, id DESC", (self.selected_id,))
        for r in self.cur.fetchall():
            self.table_rest.insert("", tk.END, values=(str(r[0])[:10], f"{fmt(r[1])} FBu", r[2] or ""))

    def selection(self, e=None):
        if not self.table.selection(): return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.selected_id = vals[0]
        self.cur.execute("SELECT type_dette, tiers, montant_initial, montant_restant, statut FROM dettes WHERE id=?", (self.selected_id,))
        r = self.cur.fetchone()
        if not r: return
        self.lbl_dette_sel.config(text=f"Dette #{self.selected_id} — {r[1]} : reste {fmt(r[3])} FBu ({r[4]})")
        self.e_rest_montant.delete(0, tk.END); self.e_rest_montant.insert(0, fmt(r[3]))
        self.charger_historique()

    def ajouter(self):
        if not self.cb_tiers.get().strip():
            messagebox.showwarning("Tiers", "Indique le nom du client ou du fournisseur"); return
        try: montant = float(str(self.e_montant.get()).replace(" ", "").replace(",", "."))
        except Exception: montant = 0
        if montant <= 0:
            messagebox.showwarning("Montant", "Montant invalide (doit être > 0)"); return
        typ = "CLIENT" if self.cb_type.get().startswith("CLIENT") else "FOURNISSEUR"
        self.cur.execute("""INSERT INTO dettes(type_dette, tiers, libelle, montant_initial, montant_restant,
            date_dette, date_echeance, utilisateur, observation) VALUES(?,?,?,?,?,?,?,?,?)""",
            (typ, self.cb_tiers.get().strip(), self.e_lib.get().strip(), montant, montant,
             self.e_date.get().strip() or datetime.now().strftime("%Y-%m-%d"),
             self.e_echeance.get().strip() or None, self.nom_user, ""))
        self.conn.commit(); self.charger(); self.vider()
        messagebox.showinfo("OK", "Dette créée ✓")

    def restituer(self):
        if self.selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne une dette dans la liste"); return
        self.cur.execute("SELECT tiers, montant_restant, statut FROM dettes WHERE id=?", (self.selected_id,))
        r = self.cur.fetchone()
        if not r: return
        if r[2] == "SOLDEE":
            messagebox.showinfo("Déjà soldée", "Cette dette est déjà soldée."); return
        try: montant = float(str(self.e_rest_montant.get()).replace(" ", "").replace(",", "."))
        except Exception: montant = 0
        if montant <= 0:
            messagebox.showwarning("Montant", "Montant invalide (doit être > 0)"); return
        if montant > float(r[1] or 0):
            messagebox.showwarning("Trop élevé", f"Le restant n'est que de {fmt(r[1])} FBu.\nTu ne peux pas rembourser plus que le restant."); return
        if montant == float(r[1] or 0):
            if not messagebox.askyesno("Solde total", f"{r[0]} va rembourser {fmt(montant)} FBu.\nLa dette sera SOLDÉE. Continuer ?"): return
        self.cur.execute("""INSERT INTO restitutions_dettes(dette_id, date_paiement, montant, mode_paiement, utilisateur)
                            VALUES(?,?,?,?,?)""",
                         (self.selected_id, self.e_rest_date.get().strip() or datetime.now().strftime("%Y-%m-%d"),
                          montant, self.cb_rest_mode.get(), self.nom_user))
        self.conn.commit()
        self.cur.execute("SELECT montant_restant, statut, vente_id FROM dettes WHERE id=?", (self.selected_id,))
        restant, statut, vente_id = self.cur.fetchone()
        self.charger(); self.charger_historique(); self.selection()
        # La vente liée a été mise à jour par le trigger : on l'affiche pour confirmation.
        msg_vente = ""
        if vente_id:
            self.cur.execute("SELECT reste FROM ventes WHERE id=?", (vente_id,))
            r_vente = self.cur.fetchone()
            if r_vente:
                msg_vente = f"\nVente #{vente_id} mise à jour : reste {fmt(r_vente[0])} FBu"
        messagebox.showinfo("OK", f"Restitution enregistrée ✓\nReste dette : {fmt(restant)} FBu — {statut}{msg_vente}")

    def importer_creances(self):
        """Crée une dette CLIENT pour chaque vente à crédit (reste > 0) pas encore importée."""
        try:
            self.cur.execute("SELECT COUNT(*) FROM ventes WHERE reste > 0")
            total = self.cur.fetchone()[0]
            self.cur.execute("""SELECT id, client, reste, date_vente FROM ventes WHERE reste > 0
                AND NOT EXISTS (SELECT 1 FROM dettes WHERE vente_id = ventes.id)""")
            rows = self.cur.fetchall()
            if not rows:
                messagebox.showinfo("Import", f"Aucune nouvelle créance.\n{total} vente(s) à crédit, déjà toutes importées."); return
            for vid, client, reste, date_v in rows:
                self.cur.execute("""INSERT INTO dettes(type_dette, tiers, libelle, montant_initial, montant_restant,
                    date_dette, vente_id, utilisateur) VALUES('CLIENT', ?, ?, ?, ?, ?, ?, ?)""",
                    (client or "Client", f"Vente à crédit #{vid}", float(reste or 0), float(reste or 0),
                     str(date_v or "")[:10] or datetime.now().strftime("%Y-%m-%d"), vid, self.nom_user))
            self.conn.commit(); self.charger()
            messagebox.showinfo("Import", f"{len(rows)} créance(s) importée(s) depuis les ventes à crédit ✓")
        except Exception as e:
            messagebox.showerror("Erreur import", str(e))

    def supprimer(self):
        if self.selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne une dette dans la liste"); return
        self.cur.execute("SELECT COUNT(*) FROM restitutions_dettes WHERE dette_id=?", (self.selected_id,))
        if self.cur.fetchone()[0] > 0:
            messagebox.showwarning("Bloqué", "Cette dette a déjà des restitutions.\nOn ne la supprime pas pour garder l'historique.\nSon restant est déjà à jour."); return
        if not messagebox.askyesno("Supprimer", "Supprimer cette dette (aucune restitution enregistrée) ?"): return
        self.cur.execute("DELETE FROM dettes WHERE id=?", (self.selected_id,)); self.conn.commit()
        self.charger(); self.vider()

    def vider(self):
        self.selected_id = None
        for e in (self.e_montant, self.e_lib, self.e_echeance, self.e_rest_montant):
            e.delete(0, tk.END)
        self.e_date.delete(0, tk.END); self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.e_rest_date.delete(0, tk.END); self.e_rest_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.lbl_dette_sel.config(text="Sélectionne une dette dans la liste →")

PageDette = PageDettes

if __name__ == "__main__":
    f = tk.Tk(); f.title("Dettes & Restitutions"); f.state('zoomed')
    app = PageDettes(f); app.pack(fill="both", expand=True)
    f.protocol("WM_DELETE_WINDOW", lambda: (app.detruire(), f.destroy()))
    f.mainloop()
