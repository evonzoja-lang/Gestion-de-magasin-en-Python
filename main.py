import tkinter as tk
import subprocess, sys, os, sqlite3, json
from datetime import datetime, timedelta

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(BASE_DIR, "session.txt")

def retour_login_et_quitte():
    try:
        login_exe = os.path.join(BASE_DIR, "login.exe")
        if os.path.exists(login_exe):
            if os.name == 'nt':
                subprocess.Popen([login_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
            else:
                subprocess.Popen([login_exe], cwd=BASE_DIR)
        else:
            subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
    except: pass
    os._exit(0)

try:
    import licence
    valide, msg_lic, jours, mid = licence.verifier_licence()
    if not valide: retour_login_et_quitte()
except ImportError: pass
if not os.path.exists(SESSION_PATH): retour_login_et_quitte()
try:
    with open(SESSION_PATH, "r", encoding="utf-8") as f:
        lines = [l.strip() for l in f.readlines()]
        user_id, nom_complet, username, role = lines[0], lines[1], lines[2], lines[3]
except:
    try: os.remove(SESSION_PATH)
    except: pass
    retour_login_et_quitte()

def get_file_path(fn):
    p1 = os.path.join(BASE_DIR, fn)
    if os.path.exists(p1): return p1
    p2 = os.path.join(BASE_DIR, "_internal", fn)
    if os.path.exists(p2): return p2
    if getattr(sys, 'frozen', False):
        meipass = getattr(sys, '_MEIPASS', BASE_DIR)
        p3 = os.path.join(meipass, fn)
        if os.path.exists(p3): return p3
    return p1

permissions = {}
try:
    conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
    cur.execute("SELECT permissions FROM utilisateurs WHERE id=?", (user_id,))
    row = cur.fetchone()
    if row and row[0]:
        if row[0]=="all": permissions = {m:True for m in ["produits","categories","fournisseurs","achats","detail_achats","ventes","detail_ventes","benefices","rapports","utilisateurs"]}
        else: permissions=json.loads(row[0])
    conn.close()
except: permissions = {}

def has_perm(mod):
    if role=="Admin": return True
    if not permissions: return True
    return permissions.get(mod, False)

BG="#F8FAFC"; SIDEBAR_BG="#0F172A"; CARD="#FFFFFF"; BORDER="#E2E8F0"; TEXT_MAIN="#0F172A"; TEXT_SOFT="#64748B"
VIVID={"blue":"#2563EB","emerald":"#059669","amber":"#D97706","violet":"#7C3AED","rose":"#E11D48","cyan":"#0891B2"}
PASTEL={"blue":("#EFF6FF","#BFDBFE","#2563EB"),"emerald":("#ECFDF5","#A7F3D0","#059669"),"amber":("#FFFBEB","#FDE68A","#D97706"),"violet":("#F5F3FF","#DDD6FE","#7C3AED"),"rose":("#FFF1F2","#FECDD3","#E11D48"),"cyan":("#ECFEFF","#A5F3FC","#0891B2")}

def ouvrir(fichier):
    mod = fichier.replace(".py","")
    if not has_perm(mod):
        from tkinter import messagebox
        messagebox.showwarning("Accès refusé", f"{role} n'a pas accès à {mod}"); return
    try:
        if getattr(sys, 'frozen', False):
            exe_name = fichier.replace(".py", ".exe")
            exe_path = os.path.join(BASE_DIR, exe_name)
            if os.path.exists(exe_path):
                if os.name == 'nt': subprocess.Popen([exe_path], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
                else: subprocess.Popen([exe_path], cwd=BASE_DIR)
            else:
                py_path = get_file_path(fichier)
                if os.path.exists(py_path): subprocess.Popen([sys.executable, py_path], cwd=BASE_DIR)
        else:
            py_path = os.path.join(BASE_DIR, fichier)
            if os.path.exists(py_path): subprocess.Popen([sys.executable, py_path], cwd=BASE_DIR)
    except Exception as e:
        from tkinter import messagebox; messagebox.showerror("Erreur", f"{e}")

def fmt_full(n):
    try:
        v=float(n or 0); return f"{int(v):,}".replace(",", " ") if v==int(v) else f"{v:,.2f}".replace(",", " ")
    except: return "0"

def fmt_qte(q, unite="pièce"):
    try: return f"{float(q or 0):g} {unite}"
    except: return f"{q} {unite}"

def deconnexion():
    from tkinter import messagebox
    if messagebox.askyesno("Déconnexion", f"Se déconnecter de {nom_complet}?"):
        try:
            if os.path.exists(SESSION_PATH): os.remove(SESSION_PATH)
        except: pass
        root.destroy()
        try:
            login_exe = os.path.join(BASE_DIR, "login.exe")
            if os.path.exists(login_exe):
                if os.name == 'nt': subprocess.Popen([login_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
                else: subprocess.Popen([login_exe], cwd=BASE_DIR)
            else: subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
        except: pass
        os._exit(0)

try:
    cx=sqlite3.connect(DB_PATH); cx.execute("PRAGMA journal_mode=WAL;"); cx.execute("PRAGMA synchronous=NORMAL;")
    for t in ["produits","achats","detail_achat","detail_achats","ventes","detail_vente","benefices"]:
        try: cx.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'")
        except: pass
    cx.commit(); cx.close()
except: pass

root=tk.Tk(); root.title(f"GESTION PRO - {nom_complet} ({role})"); root.configure(bg=BG); root.state('zoomed')

# SIDEBAR
sidebar_container = tk.Frame(root, bg=SIDEBAR_BG, width=270); sidebar_container.pack(side="left", fill="y"); sidebar_container.pack_propagate(False)
sidebar_canvas = tk.Canvas(sidebar_container, bg=SIDEBAR_BG, highlightthickness=0)
sidebar_scrollbar = tk.Scrollbar(sidebar_container, orient="vertical", command=sidebar_canvas.yview)
sidebar_canvas.configure(yscrollcommand=sidebar_scrollbar.set); sidebar_scrollbar.pack(side="right", fill="y"); sidebar_canvas.pack(side="left", fill="both", expand=True)
sidebar = tk.Frame(sidebar_canvas, bg=SIDEBAR_BG); sidebar_win = sidebar_canvas.create_window((0,0), window=sidebar, anchor="nw")
def on_sidebar_conf(e): sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all")); sidebar_canvas.itemconfig(sidebar_win, width=e.width)
sidebar.bind("<Configure>", lambda e: sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all"))); sidebar_canvas.bind("<Configure>", on_sidebar_conf)
tk.Label(sidebar, text="GESTION", font=("Segoe UI Black", 18), bg=SIDEBAR_BG, fg="white").pack(anchor="w", padx=24, pady=(24,0))
tk.Label(sidebar, text="DE MAGASIN", font=("Segoe UI", 9, "bold"), bg=SIDEBAR_BG, fg="#38BDF8").pack(anchor="w", padx=24, pady=(0,18))
def menu_item(icon, title, file, color, active=False):
    mod=file.replace(".py",""); disabled=not has_perm(mod) and not active
    bg="#1E293B" if active else SIDEBAR_BG; fg="#475569" if disabled else ("white" if active else "#CBD5E1")
    btn=tk.Frame(sidebar, bg=bg, cursor="hand2" if not disabled else ""); btn.pack(fill="x", padx=12, pady=2)
    tk.Frame(btn, bg="#475569" if disabled else color, width=4, height=32).pack(side="left")
    tk.Label(btn, text=icon, font=("Segoe UI",11), bg=bg, fg=fg, width=3).pack(side="left")
    tk.Label(btn, text=title+(" 🔒" if disabled else ""), font=("Segoe UI",10,"bold" if active else ""), bg=bg, fg=fg, anchor="w").pack(side="left", fill="x", pady=8)
    if not disabled:
        def go(e=None):
            if not active: ouvrir(file)
        btn.bind("<Button-1>", go)
        for w in btn.winfo_children(): w.bind("<Button-1>", go)
menu_item("◉", "Tableau de bord", "main.py", VIVID["blue"], active=True)
menu_item("📂", "Catégories", "categories.py", VIVID["violet"]); menu_item("🏢", "Fournisseurs", "fournisseur.py", VIVID["cyan"])
menu_item("📦", "Produits", "produits.py", VIVID["blue"]); menu_item("🛒", "Achats", "achats.py", VIVID["amber"])
menu_item("📋", "Détail Achats", "detail_achats.py", VIVID["amber"]); menu_item("💰", "Ventes", "ventes.py", VIVID["emerald"])
menu_item("📊", "Détail Ventes", "detail_ventes.py", VIVID["emerald"]); menu_item("📈", "Bénéfices", "benefices.py", VIVID["rose"])
menu_item("📑", "Rapports", "rapports.py", VIVID["cyan"])
if role=="Admin":
    tk.Frame(sidebar, bg="#1E293B", height=1).pack(fill="x", padx=20, pady=8); menu_item("👥", "Utilisateurs", "utilisateurs.py", "#38BDF8")
tk.Frame(sidebar, bg="#1E293B", height=1).pack(fill="x", padx=20, pady=12)
tk.Label(sidebar, text="ACTIONS RAPIDES", font=("Segoe UI",8,"bold"), bg=SIDEBAR_BG, fg="#64748B").pack(anchor="w", padx=24, pady=(4,6))
def quick_sidebar(text, file, bg):
    if not has_perm(file.replace(".py","")): return
    b=tk.Button(sidebar, text=text, font=("Segoe UI",9,"bold"), bg=bg, fg="white", bd=0, anchor="w", padx=14, pady=8, cursor="hand2", command=lambda: ouvrir(file)); b.pack(fill="x", padx=12, pady=3)
quick_sidebar("＋ Nouvelle Vente", "ventes.py", VIVID["emerald"]); quick_sidebar("＋ Nouvel Achat", "achats.py", VIVID["blue"])
bottom_side=tk.Frame(sidebar, bg=SIDEBAR_BG); bottom_side.pack(side="bottom", fill="x", pady=10)
tk.Label(bottom_side, text=f"👤 {nom_complet}", font=("Segoe UI",9,"bold"), bg=SIDEBAR_BG, fg="white").pack(anchor="w", padx=20)
tk.Label(bottom_side, text=f"{role}", font=("Segoe UI",8), bg=SIDEBAR_BG, fg="#94A3B8").pack(anchor="w", padx=20)
tk.Frame(bottom_side, bg="#1E293B", height=1).pack(fill="x", padx=20, pady=8)
tk.Button(bottom_side, text="⏻ Déconnexion", font=("Segoe UI",9,"bold"), bg="#E11D48", fg="white", bd=0, padx=10, pady=5, cursor="hand2", command=deconnexion).pack(anchor="w", padx=20, pady=6)

# MAIN
main_container = tk.Frame(root, bg=BG); main_container.pack(side="left", fill="both", expand=True)
main_canvas = tk.Canvas(main_container, bg=BG, highlightthickness=0)
main_v_scroll = tk.Scrollbar(main_container, orient="vertical", command=main_canvas.yview)
main_canvas.configure(yscrollcommand=main_v_scroll.set); main_v_scroll.pack(side="right", fill="y"); main_canvas.pack(side="left", fill="both", expand=True)
main = tk.Frame(main_canvas, bg=BG); main_win = main_canvas.create_window((0,0), window=main, anchor="nw")
def on_main_canvas_conf(e): main_canvas.itemconfig(main_win, width=e.width)
def on_main_frame_conf(e): main_canvas.configure(scrollregion=main_canvas.bbox("all"))
main.bind("<Configure>", on_main_frame_conf); main_canvas.bind("<Configure>", on_main_canvas_conf)
def _on_wheel(event):
    x, y = event.x_root, event.y_root
    if sidebar_canvas.winfo_containing(x,y): sidebar_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    else: main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
root.bind("<MouseWheel>", _on_wheel)

header=tk.Frame(main, bg=CARD, height=60, highlightbackground=BORDER, highlightthickness=1); header.pack(fill="x")
tk.Label(header, text="Tableau de bord", font=("Segoe UI",16,"bold"), bg=CARD, fg=TEXT_MAIN).pack(side="left", padx=20, pady=14)
tk.Label(header, text=f"{nom_complet} ({role}) • {datetime.now().strftime('%d/%m/%Y')}", font=("Segoe UI",9,"bold"), bg=CARD, fg="#38BDF8").pack(side="right", padx=10)
tk.Button(header, text="↻ Actualiser", bg=TEXT_MAIN, fg="white", font=("Segoe UI",9,"bold"), bd=0, padx=14, pady=6, cursor="hand2", command=lambda: root.after(10, load)).pack(side="right", padx=10)

stats=tk.Frame(main, bg=BG); stats.pack(fill="x", padx=16, pady=12)
for i in range(5): stats.grid_columnconfigure(i, weight=1, uniform="stat")
cards=[]; items=[("📦","Produits","blue"),("📊","Stock total","emerald"),("🛒","Total Achats","amber"),("💰","Total Ventes","violet"),("📈","Bénéfice total","rose"),]
for idx,(icon,title,key) in enumerate(items):
    bg_light,bd_light,col=PASTEL[key]; wrap=tk.Frame(stats, bg=bg_light, highlightbackground=bd_light, highlightthickness=1); wrap.grid(row=0, column=idx, sticky="nsew", padx=5, pady=3)
    inner=tk.Frame(wrap, bg=bg_light); inner.pack(fill="both", padx=14, pady=10)
    icon_box=tk.Frame(inner, bg=col, width=32, height=32); icon_box.pack(anchor="w"); icon_box.pack_propagate(False)
    tk.Label(icon_box, text=icon, font=("Segoe UI Emoji",12), bg=col, fg="white").pack(expand=True)
    tk.Label(inner, text=title.upper(), font=("Segoe UI",7,"bold"), bg=bg_light, fg=TEXT_SOFT).pack(anchor="w", pady=(5,0))
    big=tk.Label(inner, text="0", font=("Segoe UI",15,"bold"), bg=bg_light, fg=TEXT_MAIN, anchor="w"); big.pack(fill="x")
    small=tk.Label(inner, text="—", font=("Segoe UI",7), bg=bg_light, fg=TEXT_SOFT, anchor="w"); small.pack(fill="x"); cards.append((big, small))

# STATS JOUR - SANS MARGE MOYEN (3 cartes seulement)
stats_jour=tk.Frame(main, bg=BG); stats_jour.pack(fill="x", padx=16, pady=(0,12))
for i in range(3): stats_jour.grid_columnconfigure(i, weight=1, uniform="jour")
cards_jour=[]; items_jour=[("💵","CA Aujourd'hui","cyan"),("💹","Bénéfice Jour","emerald"),("📦","Valeur Stock","blue"),]
for idx,(icon,title,key) in enumerate(items_jour):
    bg_light,bd_light,col=PASTEL[key]; wrap=tk.Frame(stats_jour, bg=bg_light, highlightbackground=bd_light, highlightthickness=1); wrap.grid(row=0, column=idx, sticky="nsew", padx=5)
    inner=tk.Frame(wrap, bg=bg_light); inner.pack(fill="both", padx=12, pady=8)
    tk.Label(inner, text=f"{icon} {title}", font=("Segoe UI",8,"bold"), bg=bg_light, fg=TEXT_SOFT, anchor="w").pack(fill="x")
    big=tk.Label(inner, text="0", font=("Segoe UI",13,"bold"), bg=bg_light, fg=TEXT_MAIN, anchor="w"); big.pack(fill="x", pady=(2,0)); cards_jour.append(big)

bottom=tk.Frame(main, bg=BG); bottom.pack(fill="both", expand=True, padx=16, pady=(0,12))
bottom.grid_columnconfigure(0, weight=3); bottom.grid_columnconfigure(1, weight=2)
bottom.grid_rowconfigure(0, weight=1); bottom.grid_rowconfigure(1, weight=1); bottom.grid_rowconfigure(2, weight=1)

left_top=tk.Frame(bottom, bg=CARD, highlightbackground=BORDER, highlightthickness=1); left_top.grid(row=0, column=0, sticky="nsew", padx=(0,6), pady=6)
tk.Label(left_top, text="🏆 Top Produits Rentables", font=("Segoe UI",11,"bold"), bg=CARD, fg="#5B21B6").pack(anchor="w", padx=14, pady=10)
frame_top=tk.Frame(left_top, bg=CARD); frame_top.pack(fill="both", expand=True, padx=10, pady=5)

right_top=tk.Frame(bottom, bg=CARD, highlightbackground=BORDER, highlightthickness=1); right_top.grid(row=0, column=1, sticky="nsew", padx=(6,0), pady=6)
tk.Label(right_top, text="💳 Dernières Ventes", font=("Segoe UI",11,"bold"), bg=CARD, fg="#1E40AF").pack(anchor="w", padx=14, pady=8)
frame_last=tk.Frame(right_top, bg=CARD); frame_last.pack(fill="x", padx=10, pady=2)
tk.Frame(right_top, bg=BORDER, height=1).pack(fill="x", padx=12, pady=6)
tk.Label(right_top, text="⚠ Stock Faible", font=("Segoe UI",10,"bold"), bg=CARD, fg=VIVID["rose"]).pack(anchor="w", padx=12, pady=2)
frame_alert=tk.Frame(right_top, bg=CARD); frame_alert.pack(fill="x", padx=10, pady=6)

left_bottom=tk.Frame(bottom, bg=CARD, highlightbackground=BORDER, highlightthickness=1); left_bottom.grid(row=1, column=0, sticky="nsew", padx=(0,6), pady=6)
# TITRE MODIFIE: Date / Ventes / Prix
header_7j = tk.Frame(left_bottom, bg=CARD); header_7j.pack(fill="x", padx=14, pady=10)
tk.Label(header_7j, text="📊 Ventes 7 derniers jours", font=("Segoe UI",11,"bold"), bg=CARD, fg=TEXT_MAIN).pack(side="left")
tk.Label(header_7j, text="Date | Produits vendus | Prix Total", font=("Segoe UI",8,"bold"), bg=CARD, fg=TEXT_SOFT).pack(side="right")
frame_7jours=tk.Frame(left_bottom, bg=CARD); frame_7jours.pack(fill="both", expand=True, padx=14, pady=8)

right_bottom=tk.Frame(bottom, bg=CARD, highlightbackground=BORDER, highlightthickness=1); right_bottom.grid(row=1, column=1, sticky="nsew", padx=(6,0), pady=6)
tk.Label(right_bottom, text="🛒 Derniers Achats + Produits", font=("Segoe UI",11,"bold"), bg=CARD, fg=VIVID["amber"]).pack(anchor="w", padx=14, pady=8)
frame_achats=tk.Frame(right_bottom, bg=CARD); frame_achats.pack(fill="x", padx=10, pady=2)
tk.Frame(right_bottom, bg=BORDER, height=1).pack(fill="x", padx=12, pady=6)
tk.Label(right_bottom, text="📂 Top Catégories", font=("Segoe UI",10,"bold"), bg=CARD, fg=VIVID["violet"]).pack(anchor="w", padx=12, pady=2)
frame_cats=tk.Frame(right_bottom, bg=CARD); frame_cats.pack(fill="x", padx=10, pady=6)

frame_tendance_wrap = tk.Frame(bottom, bg=CARD, highlightbackground=BORDER, highlightthickness=1); frame_tendance_wrap.grid(row=2, column=0, sticky="nsew", padx=(0,6), pady=6)
header_tend = tk.Frame(frame_tendance_wrap, bg=CARD); header_tend.pack(fill="x", padx=14, pady=10)
tk.Label(header_tend, text="📈 Tendances Journalier / Hebdo", font=("Segoe UI",11,"bold"), bg=CARD, fg=VIVID["blue"]).pack(side="left")
frame_tendance = tk.Frame(frame_tendance_wrap, bg=CARD); frame_tendance.pack(fill="both", expand=True, padx=14, pady=8)

frame_faillite_wrap = tk.Frame(bottom, bg="#FFF1F2", highlightbackground="#FECDD3", highlightthickness=1); frame_faillite_wrap.grid(row=2, column=1, sticky="nsew", padx=(6,0), pady=6)
tk.Label(frame_faillite_wrap, text="🚨 Alertes Risque Faillite", font=("Segoe UI",11,"bold"), bg="#FFF1F2", fg=VIVID["rose"]).pack(anchor="w", padx=14, pady=10)
frame_faillite = tk.Frame(frame_faillite_wrap, bg="#FFF1F2"); frame_faillite.pack(fill="both", expand=True, padx=14, pady=8)

def load():
    try:
        conn=sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row; cur=conn.cursor()
        today_ymd = datetime.now().strftime("%Y-%m-%d"); today_dmy = datetime.now().strftime("%d-%m-%Y"); today_dmy2 = datetime.now().strftime("%d/%m/%Y")
        def get_cols(table):
            try: cur.execute(f"PRAGMA table_info({table})"); return [c[1] for c in cur.fetchall()]
            except: return []
        cols_ben = get_cols("benefices"); cols_ventes = get_cols("ventes")
        col_date_vente = next((c for c in ["date_vente","date","created_at"] if c in cols_ventes), "id")
        col_num_vente = next((c for c in ["numero_facture","numero","reference"] if c in cols_ventes), "id")
        cur.execute(f"""SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} LIKE? OR {col_date_vente} LIKE? OR {col_date_vente} LIKE? OR {col_date_vente} >=?""", (f"%{today_dmy}%", f"%{today_dmy2}%", f"%{today_ymd}%", today_ymd))
        ca_jour = cur.fetchone()[0] or 0
        cur.execute("""SELECT (SELECT COUNT(*) FROM produits), (SELECT IFNULL(SUM(stock),0) FROM produits), (SELECT IFNULL(SUM(montant),0) FROM achats), (SELECT IFNULL(SUM(montant),0) FROM ventes), (SELECT IFNULL(SUM(benefice),0) FROM benefices), (SELECT IFNULL(SUM(stock*prix_vente),0) FROM produits)""")
        r=cur.fetchone(); ben_jour = 0
        for col in ["date_vente","date_calcul","date","created_at"]:
            if col in cols_ben:
                try:
                    cur.execute(f"SELECT IFNULL(SUM(benefice),0) FROM benefices WHERE {col} LIKE? OR {col} LIKE? OR {col} LIKE? OR {col} >=?", (f"%{today_dmy}%", f"%{today_dmy2}%", f"%{today_ymd}%", today_ymd))
                    ben_jour = cur.fetchone()[0] or 0
                    if ben_jour!=0: break
                except: pass
        vals = [(r[0], f"{int(r[0] or 0)} refs"), (r[1], f"{int(r[1] or 0)} u"), (r[2], f"{fmt_full(r[2])} FBu"), (r[3], f"{fmt_full(r[3])} FBu"), (r[4], f"{fmt_full(r[4])} net")]
        for (big,small),(v,s) in zip(cards, vals): big.config(text=fmt_full(v)); small.config(text=s)
        cards_jour[0].config(text=f"{fmt_full(ca_jour)} FBu"); cards_jour[1].config(text=f"{fmt_full(ben_jour)} FBu"); cards_jour[2].config(text=f"{fmt_full(r[5])} FBu")

        for f in [frame_top, frame_last, frame_alert, frame_7jours, frame_achats, frame_cats, frame_tendance, frame_faillite]:
            for w in f.winfo_children(): w.destroy()

        cur.execute("SELECT p.nom, IFNULL(p.unite,'pièce') as unite, SUM(b.benefice) as ben, SUM(b.quantite) as qte FROM benefices b JOIN produits p ON p.id=b.produit_id GROUP BY p.nom, p.unite ORDER BY ben DESC LIMIT 5")
        rows=cur.fetchall(); max_ben = max([float(x["ben"] or 0) for x in rows], default=1) or 1
        for i,row in enumerate(rows,1):
            fr=tk.Frame(frame_top, bg=CARD); fr.pack(fill="x", pady=4)
            tk.Label(fr, text=f"{i}", font=("Segoe UI",8,"bold"), bg="#FEF3C7", width=3).pack(side="left", padx=(0,8))
            center=tk.Frame(fr, bg=CARD); center.pack(side="left", fill="x", expand=True)
            tk.Label(center, text=f"{str(row['nom'])[:22]} ({fmt_qte(row['qte'], row['unite'])})", font=("Segoe UI",9,"bold"), bg=CARD, anchor="w").pack(fill="x")
            bar_bg=tk.Frame(center, bg="#E2E8F0", height=5); bar_bg.pack(fill="x", pady=2)
            tk.Frame(bar_bg, bg="#7C3AED", width=int(160*(float(row["ben"] or 0)/max_ben)), height=5).pack(side="left")
            tk.Label(fr, text=fmt_full(row["ben"]), font=("Segoe UI",8,"bold"), bg=CARD, fg="#5B21B6").pack(side="right")

        cur.execute(f"SELECT id, {col_num_vente} as num, client, montant FROM ventes ORDER BY id DESC LIMIT 5")
        for row in cur.fetchall():
            fr=tk.Frame(frame_last, bg=CARD); fr.pack(fill="x", pady=3)
            tk.Frame(fr, bg=VIVID["blue"], width=6, height=6).pack(side="left", padx=(0,8))
            tk.Label(fr, text=f"{str(row['num'])[-10:]} • {str(row['client'])[:12]}", font=("Segoe UI",8), bg=CARD, anchor="w").pack(side="left", fill="x", expand=True)
            tk.Label(fr, text=fmt_full(row["montant"]), font=("Segoe UI",8,"bold"), bg="#DBEAFE", fg="#1E40AF", padx=6, pady=2).pack(side="right")

        cur.execute("SELECT nom, stock, stock_min, IFNULL(unite,'pièce') as unite FROM produits WHERE stock <= stock_min ORDER BY stock ASC LIMIT 5")
        rows=cur.fetchall()
        if not rows: tk.Label(frame_alert, text="✅ Tout est OK", font=("Segoe UI",9,"bold"), bg=CARD, fg=VIVID["emerald"]).pack(anchor="w")
        else:
            for row in rows:
                fr=tk.Frame(frame_alert, bg="#FFF1F2"); fr.pack(fill="x", pady=2)
                tk.Label(fr, text=f"⚠ {str(row['nom'])[:16]} {fmt_qte(row['stock'], row['unite'])}/{fmt_qte(row['stock_min'], row['unite'])}", font=("Segoe UI",8), bg="#FFF1F2", fg="#E11D48").pack(anchor="w", padx=6, pady=3)

        # ===== VENTES 7 DERNIERS JOURS: DATE | VENTES | PRIX =====
        cur.execute(f"SELECT {col_date_vente} as d, id, montant, client FROM ventes ORDER BY id DESC LIMIT 150")
        ventes_raw = cur.fetchall()
        dates_dict = {}
        for v in ventes_raw:
            d = str(v["d"])[:10]
            if d not in dates_dict: dates_dict[d]=[]
            dates_dict[d].append(v)
        sorted_dates = list(dates_dict.keys())[:7]
        max_total = max([sum([float(x["montant"] or 0) for x in dates_dict[d]]) for d in sorted_dates], default=1) or 1

        for date_str in sorted_dates:
            v_list = dates_dict[date_str]
            total_jour = sum([float(x["montant"] or 0) for x in v_list])
            nb_ventes = len(v_list)
            v_ids = [x["id"] for x in v_list[:20]]
            placeholders = ",".join(["?"]*len(v_ids)) if v_ids else "0"
            try:
                cur.execute(f"SELECT p.nom, SUM(dv.quantite) as qte, IFNULL(dv.unite, p.unite, 'pièce') as unite, SUM(dv.total) as tot FROM detail_vente dv JOIN produits p ON p.id=dv.produit_id WHERE dv.vente_id IN ({placeholders}) GROUP BY p.nom, unite ORDER BY tot DESC LIMIT 4", v_ids)
                prods = cur.fetchall()
            except: prods=[]

            # Carte par jour
            fr=tk.Frame(frame_7jours, bg="white", highlightbackground=BORDER, highlightthickness=1); fr.pack(fill="x", pady=5)
            # Ligne 1: Date | Nb ventes | Prix total
            top_fr=tk.Frame(fr, bg="white"); top_fr.pack(fill="x", padx=10, pady=(8,4))
            # Date
            date_lbl = tk.Frame(top_fr, bg="#0F172A", padx=8, pady=4); date_lbl.pack(side="left")
            tk.Label(date_lbl, text=str(date_str), font=("Segoe UI",9,"bold"), bg="#0F172A", fg="white").pack()
            # Ventes
            tk.Label(top_fr, text=f"{nb_ventes} vente(s)", font=("Segoe UI",9,"bold"), bg="white", fg=VIVID["blue"]).pack(side="left", padx=15)
            # Barre + prix
            bar_bg=tk.Frame(top_fr, bg="#E2E8F0", height=14, width=140); bar_bg.pack(side="left", padx=10); bar_bg.pack_propagate(False)
            tk.Frame(bar_bg, bg=VIVID["emerald"], width=int(140 * (total_jour / max_total)), height=14).pack(side="left")
            tk.Label(top_fr, text=f"{fmt_full(total_jour)} FBu", font=("Segoe UI",10,"bold"), bg="white", fg=TEXT_MAIN).pack(side="left", padx=10)

            # Ligne 2: Liste produits vendus avec prix
            if prods:
                prod_frame=tk.Frame(fr, bg="#F8FAFC"); prod_frame.pack(fill="x", padx=10, pady=(2,8))
                for p in prods:
                    # Date | Produit | Qte | Prix
                    tk.Label(prod_frame, text=f"• {p['nom'][:18]} : {fmt_qte(p['qte'], p['unite'])} = {fmt_full(p['tot'])} FBu", font=("Segoe UI",8), bg="#F8FAFC", fg=TEXT_MAIN, anchor="w").pack(fill="x", padx=5, pady=1)
            else:
                tk.Label(fr, text="   (détails non disponibles)", font=("Segoe UI",7,"italic"), bg="white", fg=TEXT_SOFT).pack(anchor="w", padx=10, pady=(0,6))

        # DERNIERS ACHATS
        try:
            cur.execute("SELECT a.id, a.date_achat, a.montant, f.nom as fourn FROM achats a LEFT JOIN fournisseurs f ON f.id=a.fournisseur ORDER BY a.id DESC LIMIT 5")
            achats = cur.fetchall()
            for ach in achats:
                try:
                    cur.execute("SELECT p.nom, da.quantite, IFNULL(da.unite, p.unite, 'pièce') as unite, da.total FROM detail_achat da JOIN produits p ON p.id=da.produit_id WHERE da.achat_id=? UNION SELECT p.nom, da.quantite, IFNULL(da.unite, 'pièce'), da.total FROM detail_achats da JOIN produits p ON p.id=da.produit_id WHERE da.achat_id=? LIMIT 3", (ach["id"], ach["id"]))
                    dets = cur.fetchall()
                except:
                    try: cur.execute("SELECT p.nom, da.quantite, IFNULL(da.unite,'pièce') as unite, da.total FROM detail_achat da JOIN produits p ON p.id=da.produit_id WHERE da.achat_id=? LIMIT 3", (ach["id"],)); dets = cur.fetchall()
                    except: dets=[]
                fr=tk.Frame(frame_achats, bg=CARD, highlightbackground="#FEF3C7", highlightthickness=1); fr.pack(fill="x", pady=3)
                top=tk.Frame(fr, bg=CARD); top.pack(fill="x", padx=6, pady=3)
                tk.Label(top, text=f"#{ach['id']} • {str(ach['fourn'] or 'Fourn')[:12]} • {str(ach['date_achat'])[:10]}", font=("Segoe UI",8,"bold"), bg=CARD, anchor="w").pack(side="left", fill="x", expand=True)
                tk.Label(top, text=fmt_full(ach["montant"]), font=("Segoe UI",8,"bold"), bg="#FFFBEB", fg="#D97706", padx=5).pack(side="right")
                if dets:
                    for d in dets:
                        tk.Label(fr, text=f"   • {d['nom'][:14]} {fmt_qte(d['quantite'], d['unite'])} = {fmt_full(d['total'])} FBu", font=("Segoe UI",7), bg=CARD, fg=TEXT_SOFT, anchor="w").pack(fill="x", padx=6)
        except Exception as e: tk.Label(frame_achats, text=f"Erreur: {e}", bg=CARD).pack()

        try:
            cur.execute("SELECT c.nom as cat, SUM(b.benefice) as ben FROM benefices b JOIN produits p ON p.id=b.produit_id JOIN categories c ON c.id=p.categorie GROUP BY c.nom ORDER BY ben DESC LIMIT 4")
            for row in cur.fetchall():
                fr=tk.Frame(frame_cats, bg=CARD); fr.pack(fill="x", pady=2)
                tk.Label(fr, text=str(row["cat"])[:18], font=("Segoe UI",8,"bold"), bg=CARD, anchor="w").pack(side="left", fill="x", expand=True)
                tk.Label(fr, text=fmt_full(row["ben"]), font=("Segoe UI",8), bg=CARD, fg=VIVID["violet"]).pack(side="right")
        except:
            try:
                cur.execute("SELECT c.nom as cat, SUM(b.benefice) as ben FROM benefices b JOIN produits p ON p.id=b.produit_id JOIN categories c ON c.id=p.categorie_id GROUP BY c.nom ORDER BY ben DESC LIMIT 4")
                for row in cur.fetchall():
                    fr=tk.Frame(frame_cats, bg=CARD); fr.pack(fill="x", pady=2)
                    tk.Label(fr, text=str(row["cat"])[:18], font=("Segoe UI",8,"bold"), bg=CARD, anchor="w").pack(side="left", fill="x", expand=True)
                    tk.Label(fr, text=fmt_full(row["ben"]), font=("Segoe UI",8), bg=CARD, fg=VIVID["violet"]).pack(side="right")
            except: tk.Label(frame_cats, text="Pas de catégories", font=("Segoe UI",8), bg=CARD, fg=TEXT_SOFT).pack()

        # Tendances
        try:
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} >= date('now','-7 days') OR {col_date_vente} LIKE ?", (f"%{datetime.now().strftime('%d-%m-%Y')}%",))
            ca_7j = cur.fetchone()[0] or 0
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} >= date('now','-14 days') AND {col_date_vente} < date('now','-7 days')")
            ca_7j_prev = cur.fetchone()[0] or 0
            evol_7 = ((ca_7j - ca_7j_prev)/ca_7j_prev*100) if ca_7j_prev else 0
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} LIKE ? OR {col_date_vente} LIKE ?", (f"%{today_dmy}%", f"%{today_ymd}%"))
            ca_today = cur.fetchone()[0] or 0
            cur.execute(f"SELECT IFNULL(SUM(montant),0) FROM ventes WHERE {col_date_vente} LIKE ?", (f"%{(datetime.now()-timedelta(days=1)).strftime('%d-%m-%Y')}%",))
            ca_yest = cur.fetchone()[0] or 0
            evol_j = ((ca_today - ca_yest)/ca_yest*100) if ca_yest else (100 if ca_today>0 else 0)
            for title, val, evol in [("Aujourd'hui vs Hier", ca_today, evol_j), ("7j vs 7j préc.", ca_7j, evol_7)]:
                fr=tk.Frame(frame_tendance, bg=CARD); fr.pack(fill="x", pady=5)
                left=tk.Frame(fr, bg=CARD); left.pack(side="left", fill="x", expand=True)
                tk.Label(left, text=title, font=("Segoe UI",8,"bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w")
                tk.Label(left, text=f"{fmt_full(val)} FBu", font=("Segoe UI",11,"bold"), bg=CARD, fg=TEXT_MAIN).pack(anchor="w")
                col = VIVID["emerald"] if evol>=0 else VIVID["rose"]; arrow = "▲" if evol>=0 else "▼"
                tk.Label(fr, text=f"{arrow} {evol:.1f}%", font=("Segoe UI",10,"bold"), bg="#ECFDF5" if evol>=0 else "#FFF1F2", fg=col, padx=8, pady=4).pack(side="right")
            avg_7 = ca_7j/7 if ca_7j else 0
            tk.Label(frame_tendance, text=f"Moyenne / jour (7j): {fmt_full(avg_7)} FBu | Projection mois: {fmt_full(avg_7*30)} FBu", font=("Segoe UI",8), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", pady=6)
        except Exception as e: tk.Label(frame_tendance, text=f"Erreur tendance: {e}", bg=CARD, fg=TEXT_SOFT).pack()

        alertes=[]
        try:
            cur.execute("SELECT IFNULL(SUM(stock*prix_achat),0) FROM produits"); stock_val_achat = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM produits WHERE stock<=0"); ruptures = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM produits WHERE stock <= stock_min"); nb_faible = cur.fetchone()[0] or 0
            cur.execute("SELECT IFNULL(SUM(reste),0) FROM ventes WHERE reste>0"); creances = cur.fetchone()[0] or 0
            if stock_val_achat < 50000: alertes.append(f"🔴 Capital critique: Stock {fmt_full(stock_val_achat)} FBu < 50k")
            if ruptures >= 10: alertes.append(f"🔴 Ruptures: {int(ruptures)} produits à 0")
            if nb_faible >= 10: alertes.append(f"🟠 Stock faible: {int(nb_faible)} produits")
            if ca_7j < (ca_7j_prev*0.5) and ca_7j_prev>0: alertes.append(f"🔴 Chute CA: -{abs(evol_7):.0f}% sur 7j")
            if creances > (ca_7j*2) and ca_7j>0: alertes.append(f"🟠 Créances: {fmt_full(creances)} FBu impayés")
            cur.execute(f"SELECT IFNULL(SUM(benefice),0) FROM benefices WHERE date_vente >= date('now','-7 days') OR date_calcul >= date('now','-7 days')")
            ben_7 = cur.fetchone()[0] or 0
            if ben_7 < 0: alertes.append(f"🔴 Perte 7j: {fmt_full(ben_7)} FBu")
            if ca_today==0 and datetime.now().hour>16: alertes.append("🟠 Aucune vente aujourd'hui (après 16h)")
        except Exception as e: alertes.append(f"Erreur: {e}")
        if not alertes:
            tk.Label(frame_faillite, text="✅ Aucun risque - Activité saine", font=("Segoe UI",10,"bold"), bg="#FFF1F2", fg=VIVID["emerald"]).pack(anchor="w", pady=5)
        else:
            for al in alertes:
                fr=tk.Frame(frame_faillite, bg="#FFE4E6", highlightbackground="#FECDD3", highlightthickness=1); fr.pack(fill="x", pady=3)
                tk.Label(fr, text=al, font=("Segoe UI",8,"bold"), bg="#FFE4E6", fg="#991B1B", wraplength=320, justify="left", anchor="w").pack(fill="x", padx=8, pady=5)
        conn.close()
    except Exception as e:
        print("Erreur load:", e); import traceback; traceback.print_exc()

root.after(80, load); root.mainloop()
