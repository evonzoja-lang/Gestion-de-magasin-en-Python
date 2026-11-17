"""capital.py — Page Capital (Admin uniquement, comme Bénéfices).
S'ouvre DANS main.py : PageCapital(parent, on_retour, db_path)
Table : capital(id, date_mouvement, type_mouvement APPORT/RETRAIT, montant, libelle, utilisateur, observation, source MANUEL/ACHAT)
Capital actuel = Total apports + Total achats - Retenus -> calculé par vue_capital, jamais stocké.
Total apports = l'argent que tu ajoutes (mouvements APPORT manuels).
Un achat = du stock : il est stocké ici comme un RETRAIT avec source='ACHAT'
(voir achats.py + synchroniser_achats_vers_capital), mais il AJOUTE au capital.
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


def assurer_colonne_source(cur):
    """Migration : les bases déjà créées n'ont pas la colonne source (MANUEL / ACHAT)."""
    try:
        cols = [r[1] for r in cur.execute("PRAGMA table_info(capital)")]
        if "source" not in cols:
            cur.execute("ALTER TABLE capital ADD COLUMN source TEXT DEFAULT 'MANUEL'")
    except Exception as e:
        print("migration source capital:", e)

def synchroniser_achats_vers_capital(cur, conn=None):
    """Enregistre dans le capital les achats déjà validés avant cette fonctionnalité.
    Un achat = une sortie d'argent (RETRAIT, source='ACHAT').
    Idempotent : un achat déjà enregistré (repéré par son observation) n'est jamais doublé."""
    try:
        assurer_colonne_source(cur)
        cur.execute("SELECT id, date_achat, montant FROM achats")
        for achat_id, date_achat, montant in cur.fetchall():
            marque = f"Bon d'achat #{achat_id} "
            cur.execute("SELECT COUNT(*) FROM capital WHERE source='ACHAT' AND observation LIKE ?", (marque + "%",))
            if cur.fetchone()[0]:
                continue
            cur.execute("SELECT f.nom FROM achats a LEFT JOIN fournisseurs f ON a.fournisseur=f.id WHERE a.id=?", (achat_id,))
            r = cur.fetchone()
            nom_fourn = r[0] if r and r[0] else "Fournisseur"
            try:
                date_iso = datetime.strptime(str(date_achat), "%d-%m-%Y").strftime("%Y-%m-%d")
            except Exception:
                date_iso = datetime.now().strftime("%Y-%m-%d")
            cur.execute("""INSERT INTO capital(date_mouvement, type_mouvement, montant, libelle, utilisateur, observation, source)
                           VALUES(?, 'RETRAIT', ?, ?, 'Système (Achats)', ?, 'ACHAT')""",
                        (date_iso, float(montant or 0), f"Achat #{achat_id} — {nom_fourn}", marque + "(achat antérieur)"))

        # L'ancien apport de correction ne doit plus exister : avec la nouvelle règle
        # (capital = apports + achats - retenus), les anciens achats ajoutent déjà
        # au capital, et la correction fausserait le total apports.
        cur.execute("DELETE FROM capital WHERE observation LIKE '%Correction stock initial%'")
        if conn is not None:
            conn.commit()
    except Exception as e:
        print("synchro achats -> capital:", e)

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    r = max(2, min(radius, min(abs(x2 - x1) / 2, abs(y2 - y1) / 2)))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, **kwargs, smooth=True)

class PageCapital(tk.Frame):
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
        self.cur.execute("""CREATE TABLE IF NOT EXISTS capital(
            id INTEGER PRIMARY KEY AUTOINCREMENT, date_mouvement TEXT NOT NULL DEFAULT (date('now','localtime')),
            type_mouvement TEXT NOT NULL CHECK(type_mouvement IN ('APPORT','RETRAIT')),
            montant REAL NOT NULL DEFAULT 0, libelle TEXT, utilisateur TEXT, observation TEXT,
            source TEXT DEFAULT 'MANUEL',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        assurer_colonne_source(self.cur)
        self.cur.execute("CREATE INDEX IF NOT EXISTS idx_capital_date ON capital(date_mouvement)")
        self.cur.execute("DROP VIEW IF EXISTS vue_capital")
        self.cur.execute("""CREATE VIEW vue_capital AS SELECT total_apports, total_retraits, total_achats, total_retraits_manuels,
            (total_apports + total_achats - total_retraits_manuels) AS capital_actuel
            FROM (SELECT
            IFNULL(SUM(CASE WHEN type_mouvement='APPORT' AND IFNULL(observation,'') NOT LIKE '%Correction stock initial%' THEN montant ELSE 0 END), 0) AS total_apports,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' THEN montant ELSE 0 END), 0) AS total_retraits,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' AND IFNULL(source,'MANUEL')='ACHAT' THEN montant ELSE 0 END), 0) AS total_achats,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' AND IFNULL(source,'MANUEL')<>'ACHAT' THEN montant ELSE 0 END), 0) AS total_retraits_manuels
            FROM capital)""")
        self.conn.commit()
        # Achats validés avant cette fonctionnalité : les enregistrer dans le capital
        synchroniser_achats_vers_capital(self.cur, self.conn)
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
        # Molette sur toute la page -> fait défiler le contenu (formulaire + liste).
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
        tk.Label(tb, text="🏦 CAPITAL DU MAGASIN", font=("Segoe UI", 13, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(tb, text="Apports (tu mets) / Retraits (tu retires) — Admin uniquement", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")
        tk.Label(header, text="Admin uniquement", font=("Segoe UI", 9, "bold"), bg="#312E81", fg="#60A5FA", padx=10, pady=4).pack(side="right", padx=16)

        kpi = tk.Frame(self, bg=BG); kpi.pack(fill="x", padx=20, pady=(12, 4))
        for i in range(4): kpi.columnconfigure(i, weight=1, minsize=110, uniform="kpi")
        self.lbl_kpi = []
        self._kpi_cards = []
        for i, (titre, coul) in enumerate([("Total apports", VIVID["emerald"]), ("Total achats", VIVID["amber"]), ("Retenus", VIVID["rose"]), ("Capital actuel", VIVID["dark"])]):
            f = tk.Frame(kpi, bg=coul); f.grid(row=0, column=i, padx=4, sticky="nsew")
            self._kpi_cards.append(f)
            tk.Label(f, text=titre.upper(), font=("Segoe UI", 8, "bold"), bg=coul, fg="#EEF2FF", wraplength=150, justify="left").pack(anchor="w", padx=12, pady=(8, 0))
            v = tk.Label(f, text="0 FBu", font=("Segoe UI", 18, "bold"), bg=coul, fg="white"); v.pack(anchor="w", padx=12, pady=(0, 8))
            self.lbl_kpi.append(v)
            # Chiffre adaptatif : la police rétrécit (18 -> 9) quand la carte est étroite,
            # au lieu de déborder / se faire couper sur un petit écran.
            def _adapter(e, lbl=v):
                lbl.config(font=("Segoe UI", max(9, min(18, e.width // 11)), "bold"))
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

        tk.Label(self, text="Capital actuel = Apports − Retraits (calculé automatiquement, jamais saisi à la main)", font=("Segoe UI", 9, "italic"), bg=BG, fg="#64748B").pack(anchor="w", padx=20)

        # --- Contenu défilant : Canvas + Scrollbar verticale ---
        # Le header + les KPI + la note restent fixes en haut, tout le reste défile.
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
        corps.columnconfigure(0, weight=0, minsize=340); corps.columnconfigure(1, weight=1)

        form = tk.Frame(corps, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(form, text="＋ Nouveau mouvement", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        def champ(label, widget):
            tk.Label(form, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14)
            widget.pack(fill="x", padx=14, pady=(0, 8)); return widget
        self.cb_type = champ("Type de mouvement", ttk.Combobox(form, values=["APPORT — je mets de l'argent dans le magasin", "RETRAIT — je retire de l'argent du magasin"], font=("Segoe UI", 10), state="readonly"))
        self.cb_type.set("APPORT — je mets de l'argent dans le magasin")
        self.e_date = champ("Date (AAAA-MM-JJ)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.e_montant = champ("Montant (FBu)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_lib = champ("Libellé (ex: Apport initial)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_obs = champ("Observation (optionnel)", tk.Entry(form, font=("Segoe UI", 10)))
        btns = tk.Frame(form, bg=CARD); btns.pack(fill="x", padx=14, pady=(4, 14))
        tk.Button(btns, text="＋ Enregistrer", bg=VIVID["emerald"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.ajouter).pack(side="left", padx=2)
        tk.Button(btns, text="🗑 Supprimer", bg=VIVID["rose"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.supprimer).pack(side="left", padx=2)
        tk.Button(btns, text="Vider", bg="#64748B", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.vider).pack(side="left", padx=2)

        droite = tk.Frame(corps, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        droite.grid(row=0, column=1, sticky="nsew")
        tk.Label(droite, text="📋 Historique des mouvements", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        filtres = tk.Frame(droite, bg=CARD); filtres.pack(fill="x", padx=14)
        tk.Label(filtres, text="Type :", font=("Segoe UI", 9), bg=CARD).pack(side="left")
        self.cb_filtre = ttk.Combobox(filtres, values=["Tous", "APPORT", "RETRAIT"], font=("Segoe UI", 10), state="readonly", width=12)
        self.cb_filtre.set("Tous"); self.cb_filtre.pack(side="left", padx=6)
        self.cb_filtre.bind("<<ComboboxSelected>>", lambda e: self.charger())
        cols = ("id", "date", "type", "lib", "montant")
        table_wrap = tk.Frame(droite, bg=CARD); table_wrap.pack(fill="both", expand=True, padx=14, pady=10)
        self.table = ttk.Treeview(table_wrap, columns=cols, show="headings", style="AdminLTE.Treeview", height=14)
        for c, t, w in [("id", "#", 40), ("date", "Date", 110), ("type", "Type", 110), ("lib", "Libellé", 260), ("montant", "Montant", 130)]:
            self.table.heading(c, text=t); self.table.column(c, width=w, anchor="w" if c != "montant" else "e")
        scroll_table_y = ttk.Scrollbar(table_wrap, orient="vertical", command=self.table.yview)
        scroll_table_x = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scroll_table_y.set, xscrollcommand=scroll_table_x.set)
        scroll_table_y.pack(side="right", fill="y")
        scroll_table_x.pack(side="bottom", fill="x")
        self.table.pack(side="left", fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        self.lbl_total = tk.Label(droite, text="", font=("Segoe UI", 10, "bold"), bg=CARD, fg=VIVID["dark"])
        self.lbl_total.pack(anchor="e", padx=14, pady=(0, 12))

    def charger(self):
        try:
            q, p = "", []
            filtre = self.cb_filtre.get()
            if filtre == "Achats":
                q = " WHERE source='ACHAT'"
            elif filtre != "Tous":
                q = " WHERE type_mouvement=?"; p.append(filtre)
            self.cur.execute(f"SELECT id, date_mouvement, type_mouvement, libelle, montant, IFNULL(source,'MANUEL') FROM capital {q} ORDER BY date_mouvement DESC, id DESC", p)
            rows = self.cur.fetchall()
            for it in self.table.get_children(): self.table.delete(it)
            for r in rows:
                type_affiche = "ACHAT" if r[5] == "ACHAT" else r[2]
                signe = "+" if r[2] == "APPORT" or r[5] == "ACHAT" else "−"
                self.table.insert("", tk.END, values=(r[0], str(r[1])[:10], type_affiche, r[3] or "", f"{signe} {fmt(r[4])} FBu"))
            self.cur.execute("SELECT total_apports, total_achats, total_retraits_manuels, capital_actuel FROM vue_capital")
            ap, ach, ret_man, cap = self.cur.fetchone()
            for lbl, val in zip(self.lbl_kpi, [f"{fmt(ap)} FBu", f"{fmt(ach)} FBu", f"{fmt(ret_man)} FBu", f"{fmt(cap)} FBu"]):
                lbl.config(text=val)
            self.lbl_total.config(text=f"Capital actuel : {fmt(cap)} FBu  (Apports {fmt(ap)} + Achats {fmt(ach)} − Retenus {fmt(ret_man)})")
        except Exception as e:
            print("charger capital:", e)

    def selection(self, e=None):
        if not self.table.selection(): return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.selected_id = vals[0]
        self.cur.execute("SELECT date_mouvement, type_mouvement, montant, libelle, observation FROM capital WHERE id=?", (self.selected_id,))
        r = self.cur.fetchone()
        if not r: return
        self.vider(clear_selection=False); self.selected_id = vals[0]
        self.e_date.delete(0, tk.END); self.e_date.insert(0, str(r[0])[:10])
        self.cb_type.set("APPORT — je mets de l'argent dans le magasin" if r[1] == "APPORT" else "RETRAIT — je retire de l'argent du magasin")
        self.e_montant.delete(0, tk.END); self.e_montant.insert(0, fmt(r[2]))
        self.e_lib.insert(0, r[3] or ""); self.e_obs.insert(0, r[4] or "")

    def ajouter(self):
        try: montant = float(str(self.e_montant.get()).replace(" ", "").replace(",", "."))
        except Exception: montant = 0
        if montant <= 0:
            messagebox.showwarning("Montant", "Montant invalide (doit être > 0)"); return
        typ = "APPORT" if self.cb_type.get().startswith("APPORT") else "RETRAIT"
        if typ == "RETRAIT":
            self.cur.execute("SELECT capital_actuel FROM vue_capital"); cap = self.cur.fetchone()[0] or 0
            if montant > cap:
                if not messagebox.askyesno("Retrait > capital", f"Capital actuel : {fmt(cap)} FBu.\nTu veux retirer {fmt(montant)} FBu, le capital deviendra négatif.\nContinuer quand même ?"): return
        self.cur.execute("""INSERT INTO capital(date_mouvement, type_mouvement, montant, libelle, utilisateur, observation, source)
                            VALUES(?,?,?,?,?,?,?)""",
                         (self.e_date.get().strip() or datetime.now().strftime("%Y-%m-%d"), typ, montant,
                          self.e_lib.get().strip(), self.nom_user, self.e_obs.get().strip(), "MANUEL"))
        self.conn.commit(); self.charger(); self.vider()
        messagebox.showinfo("OK", "Mouvement enregistré ✓ — le capital s'est recalculé tout seul")

    def supprimer(self):
        if self.selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne un mouvement dans la liste"); return
        # Un mouvement d'achat vient de la page Achats : on ne le supprime pas ici,
        # sinon la synchro le recréerait au prochain affichage (il existerait toujours côté Achats).
        self.cur.execute("SELECT IFNULL(source,'MANUEL') FROM capital WHERE id=?", (self.selected_id,))
        r = self.cur.fetchone()
        if r and r[0] == "ACHAT":
            messagebox.showwarning("Achat", "Ce mouvement vient d'un achat validé dans la page Achats.\nIl ne peut pas être supprimé ici : le total des achats doit rester fidèle aux achats réels.")
            return
        if not messagebox.askyesno("Supprimer", "Supprimer ce mouvement ?\nLe capital sera recalculé automatiquement."): return
        self.cur.execute("DELETE FROM capital WHERE id=?", (self.selected_id,)); self.conn.commit()
        self.charger(); self.vider()

    def vider(self, clear_selection=True):
        if clear_selection: self.selected_id = None
        for e in (self.e_montant, self.e_lib, self.e_obs):
            e.delete(0, tk.END)
        self.e_date.delete(0, tk.END); self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.cb_type.set("APPORT — je mets de l'argent dans le magasin")

PageCapitale = PageCapital

if __name__ == "__main__":
    f = tk.Tk(); f.title("Capital"); f.state('zoomed')
    app = PageCapital(f); app.pack(fill="both", expand=True)
    f.protocol("WM_DELETE_WINDOW", lambda: (app.detruire(), f.destroy()))
    f.mainloop()
