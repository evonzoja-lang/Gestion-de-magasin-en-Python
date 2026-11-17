"""depenses.py — Page Dépenses (Admin uniquement, comme Bénéfices).
S'ouvre DANS main.py : PageDepenses(parent, on_retour, db_path)
Table : depenses(id, date_depense, categorie, libelle, montant, mode_paiement, utilisateur, observation, created_at)
Crée la table toute seule si elle n'existe pas (migration auto, ne touche à rien d'autre).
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

CATEGORIES = ["Loyer", "Salaire", "Transport", "Électricité", "Eau", "Emballage",
              "Réparation", "Impôts / Taxes", "Publicité", "Communication", "Autre"]
MODES = ["Espèces", "Mobile Money", "Banque", "Autre"]

class PageDepenses(tk.Frame):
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

    # ---------- schéma (additif uniquement) ----------
    def verifier_schema(self):
        self.cur.execute("""CREATE TABLE IF NOT EXISTS depenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT, date_depense TEXT NOT NULL DEFAULT (date('now','localtime')),
            categorie TEXT NOT NULL, libelle TEXT, montant REAL NOT NULL DEFAULT 0,
            mode_paiement TEXT, utilisateur TEXT, observation TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        self.cur.execute("CREATE INDEX IF NOT EXISTS idx_depenses_date ON depenses(date_depense)")
        self.cur.execute("CREATE INDEX IF NOT EXISTS idx_depenses_categorie ON depenses(categorie)")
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

    # ---------- interface ----------
    def creer_interface(self):
        header = tk.Frame(self, bg=VIVID["dark"], height=64); header.pack(fill="x"); header.pack_propagate(False)
        lz = tk.Frame(header, bg=VIVID["dark"]); lz.pack(side="left", fill="y", padx=16)
        if self.on_retour:
            b = tk.Canvas(lz, width=175, height=36, bg=VIVID["dark"], bd=0, highlightthickness=0, cursor="hand2")
            b.pack(side="left", pady=14)
            poly = draw_rounded_rect(b, 1, 1, 174, 35, radius=10, fill="#312E81", outline="#334155")
            b.create_text(22, 18, text="←", fill="#60A5FA", font=("Segoe UI", 12, "bold"))
            b.create_text(85, 18, text="Tableau de bord", fill="#F8FAFC", font=("Segoe UI", 9, "bold"))
            b.bind("<Button-1>", lambda e: self.action_retour())
            tk.Frame(lz, bg="#334155", width=1, height=26).pack(side="left", padx=14, pady=19)
        tb = tk.Frame(lz, bg=VIVID["dark"]); tb.pack(side="left", fill="y", pady=11)
        tk.Label(tb, text="💸 GESTION DES DÉPENSES", font=("Segoe UI", 13, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(tb, text="Loyer, salaire, transport, électricité… — Admin uniquement", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")
        tk.Label(header, text="Admin uniquement", font=("Segoe UI", 9, "bold"), bg="#312E81", fg="#60A5FA", padx=10, pady=4).pack(side="right", padx=16)

        # KPI
        kpi = tk.Frame(self, bg=BG); kpi.pack(fill="x", padx=20, pady=(12, 4))
        for i in range(4): kpi.columnconfigure(i, weight=1, uniform="kpi")
        self.lbl_kpi = []
        for i, (titre, coul) in enumerate([("Dépenses du mois", VIVID["rose"]), ("Dépenses aujourd'hui", VIVID["amber"]),
                                           ("Total général", VIVID["blue"]), ("Nombre de dépenses", VIVID["violet"])]):
            f = tk.Frame(kpi, bg=coul); f.grid(row=0, column=i, padx=4, sticky="nsew")
            tk.Label(f, text=titre.upper(), font=("Segoe UI", 8, "bold"), bg=coul, fg="#EEF2FF").pack(anchor="w", padx=12, pady=(8, 0))
            v = tk.Label(f, text="0 FBu", font=("Segoe UI", 16, "bold"), bg=coul, fg="white"); v.pack(anchor="w", padx=12, pady=(0, 8))
            self.lbl_kpi.append(v)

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
        corps.columnconfigure(0, weight=0, minsize=340); corps.columnconfigure(1, weight=1)

        # Formulaire
        form = tk.Frame(corps, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(form, text="＋ Nouvelle dépense", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        def champ(label, widget):
            tk.Label(form, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14)
            widget.pack(fill="x", padx=14, pady=(0, 8))
            return widget
        self.e_date = champ("Date (AAAA-MM-JJ)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.cb_cat = champ("Catégorie", ttk.Combobox(form, values=CATEGORIES, font=("Segoe UI", 10), state="readonly"))
        self.cb_cat.set("Loyer")
        self.e_lib = champ("Libellé (détail)", tk.Entry(form, font=("Segoe UI", 10)))
        self.e_montant = champ("Montant (FBu)", tk.Entry(form, font=("Segoe UI", 10)))
        self.cb_mode = champ("Mode de paiement", ttk.Combobox(form, values=MODES, font=("Segoe UI", 10), state="readonly"))
        self.cb_mode.set("Espèces")
        self.e_obs = champ("Observation (optionnel)", tk.Entry(form, font=("Segoe UI", 10)))
        btns = tk.Frame(form, bg=CARD); btns.pack(fill="x", padx=14, pady=(4, 14))
        tk.Button(btns, text="＋ Ajouter", bg=VIVID["emerald"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.ajouter).pack(side="left", padx=2)
        tk.Button(btns, text="✏ Modifier", bg=VIVID["blue"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.modifier).pack(side="left", padx=2)
        tk.Button(btns, text="🗑 Supprimer", bg=VIVID["rose"], fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.supprimer).pack(side="left", padx=2)
        tk.Button(btns, text="Vider", bg="#64748B", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=6, cursor="hand2", command=self.vider).pack(side="left", padx=2)

        # Liste
        droite = tk.Frame(corps, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        droite.grid(row=0, column=1, sticky="nsew")
        tk.Label(droite, text="📋 Historique des dépenses", font=("Segoe UI", 11, "bold"), bg=CARD, fg=VIVID["dark"]).pack(anchor="w", padx=14, pady=12)
        filtres = tk.Frame(droite, bg=CARD); filtres.pack(fill="x", padx=14)
        tk.Label(filtres, text="Recherche :", font=("Segoe UI", 9), bg=CARD).pack(side="left")
        self.e_rech = tk.Entry(filtres, font=("Segoe UI", 10), width=22); self.e_rech.pack(side="left", padx=6)
        self.e_rech.bind("<KeyRelease>", lambda e: self.charger())
        tk.Label(filtres, text="Catégorie :", font=("Segoe UI", 9), bg=CARD).pack(side="left", padx=(10, 0))
        self.cb_filtre = ttk.Combobox(filtres, values=["Toutes"] + CATEGORIES, font=("Segoe UI", 10), state="readonly", width=16)
        self.cb_filtre.set("Toutes"); self.cb_filtre.pack(side="left", padx=6)
        self.cb_filtre.bind("<<ComboboxSelected>>", lambda e: self.charger())
        tk.Label(filtres, text="Mois :", font=("Segoe UI", 9), bg=CARD).pack(side="left", padx=(10, 0))
        self.e_mois = tk.Entry(filtres, font=("Segoe UI", 10), width=9); self.e_mois.pack(side="left", padx=6)
        self.e_mois.insert(0, datetime.now().strftime("%Y-%m"))
        self.e_mois.bind("<KeyRelease>", lambda e: self.charger())
        cols = ("id", "date", "cat", "lib", "montant", "mode")
        table_wrap = tk.Frame(droite, bg=CARD); table_wrap.pack(fill="both", expand=True, padx=14, pady=10)
        self.table = ttk.Treeview(table_wrap, columns=cols, show="headings", style="AdminLTE.Treeview", height=14)
        for c, t, w in [("id", "#", 40), ("date", "Date", 100), ("cat", "Catégorie", 130), ("lib", "Libellé", 220), ("montant", "Montant", 120), ("mode", "Mode", 110)]:
            self.table.heading(c, text=t); self.table.column(c, width=w, anchor="w" if c != "montant" else "e")
        scroll_table_y = ttk.Scrollbar(table_wrap, orient="vertical", command=self.table.yview)
        scroll_table_x = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scroll_table_y.set, xscrollcommand=scroll_table_x.set)
        scroll_table_y.pack(side="right", fill="y")
        scroll_table_x.pack(side="bottom", fill="x")
        self.table.pack(side="left", fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        self.lbl_total = tk.Label(droite, text="Total affiché : 0 FBu", font=("Segoe UI", 10, "bold"), bg=CARD, fg=VIVID["dark"])
        self.lbl_total.pack(anchor="e", padx=14, pady=(0, 12))

    # ---------- logique ----------
    def _filtre_sql(self):
        q, p = " WHERE 1=1", []
        if self.e_rech.get().strip():
            q += " AND (libelle LIKE ? OR categorie LIKE ?)"; p += [f"%{self.e_rech.get().strip()}%", f"%{self.e_rech.get().strip()}%"]
        if self.cb_filtre.get() != "Toutes":
            q += " AND categorie=?"; p.append(self.cb_filtre.get())
        if self.e_mois.get().strip():
            q += " AND date_depense LIKE ?"; p.append(f"{self.e_mois.get().strip()}%")
        return q, p

    def charger(self):
        try:
            q, p = self._filtre_sql()
            self.cur.execute(f"SELECT id, date_depense, categorie, libelle, montant, mode_paiement FROM depenses {q} ORDER BY date_depense DESC, id DESC", p)
            rows = self.cur.fetchall()
            for it in self.table.get_children(): self.table.delete(it)
            total = 0
            for r in rows:
                self.table.insert("", tk.END, values=(r[0], str(r[1])[:10], r[2], r[3] or "", f"{fmt(r[4])} FBu", r[5] or ""))
                total += float(r[4] or 0)
            self.lbl_total.config(text=f"Total affiché : {fmt(total)} FBu")
            auj = datetime.now().strftime("%Y-%m-%d"); mois = datetime.now().strftime("%Y-%m")
            self.cur.execute("SELECT IFNULL(SUM(montant),0) FROM depenses WHERE date_depense LIKE ?", (f"{mois}%",)); m = self.cur.fetchone()[0]
            self.cur.execute("SELECT IFNULL(SUM(montant),0) FROM depenses WHERE date_depense LIKE ?", (f"{auj}%",)); j = self.cur.fetchone()[0]
            self.cur.execute("SELECT IFNULL(SUM(montant),0), COUNT(*) FROM depenses"); t, n = self.cur.fetchone()
            for lbl, val in zip(self.lbl_kpi, [f"{fmt(m)} FBu", f"{fmt(j)} FBu", f"{fmt(t)} FBu", f"{int(n)}"]):
                lbl.config(text=val)
        except Exception as e:
            print("charger depenses:", e)

    def selection(self, e=None):
        if not self.table.selection(): return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.selected_id = vals[0]
        self.cur.execute("SELECT date_depense, categorie, libelle, montant, mode_paiement, observation FROM depenses WHERE id=?", (self.selected_id,))
        r = self.cur.fetchone()
        if not r: return
        self.vider(clear_selection=False); self.selected_id = vals[0]
        self.e_date.delete(0, tk.END); self.e_date.insert(0, str(r[0])[:10])
        self.cb_cat.set(r[1]); self.e_lib.insert(0, r[2] or "")
        self.e_montant.delete(0, tk.END); self.e_montant.insert(0, fmt(r[3]))
        self.cb_mode.set(r[4] or "Espèces"); self.e_obs.insert(0, r[5] or "")

    def _donnees(self):
        try: montant = float(str(self.e_montant.get()).replace(" ", "").replace(",", "."))
        except Exception: montant = None
        if montant is None or montant <= 0:
            messagebox.showwarning("Montant", "Montant invalide (doit être > 0)"); return None
        if not self.cb_cat.get():
            messagebox.showwarning("Catégorie", "Choisis une catégorie"); return None
        return (self.e_date.get().strip() or datetime.now().strftime("%Y-%m-%d"), self.cb_cat.get(),
                self.e_lib.get().strip(), montant, self.cb_mode.get(), self.nom_user, self.e_obs.get().strip())

    def ajouter(self):
        d = self._donnees()
        if not d: return
        self.cur.execute("INSERT INTO depenses(date_depense,categorie,libelle,montant,mode_paiement,utilisateur,observation) VALUES(?,?,?,?,?,?,?)", d)
        self.conn.commit(); self.charger(); self.vider(); messagebox.showinfo("OK", "Dépense enregistrée ✓")

    def modifier(self):
        if self.selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne une dépense dans la liste"); return
        d = self._donnees()
        if not d: return
        self.cur.execute("UPDATE depenses SET date_depense=?, categorie=?, libelle=?, montant=?, mode_paiement=?, utilisateur=?, observation=? WHERE id=?", (*d, self.selected_id))
        self.conn.commit(); self.charger(); self.vider(); messagebox.showinfo("OK", "Dépense modifiée ✓")

    def supprimer(self):
        if self.selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne une dépense dans la liste"); return
        if not messagebox.askyesno("Supprimer", "Supprimer cette dépense ?"): return
        self.cur.execute("DELETE FROM depenses WHERE id=?", (self.selected_id,)); self.conn.commit()
        self.charger(); self.vider()

    def vider(self, clear_selection=True):
        if clear_selection: self.selected_id = None
        for e in (self.e_lib, self.e_montant, self.e_obs):
            e.delete(0, tk.END)
        self.e_date.delete(0, tk.END); self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.cb_cat.set("Loyer"); self.cb_mode.set("Espèces")

PageDepense = PageDepenses

if __name__ == "__main__":
    f = tk.Tk(); f.title("Dépenses"); f.state('zoomed')
    app = PageDepenses(f); app.pack(fill="both", expand=True)
    f.protocol("WM_DELETE_WINDOW", lambda: (app.detruire(), f.destroy()))
    f.mainloop()
