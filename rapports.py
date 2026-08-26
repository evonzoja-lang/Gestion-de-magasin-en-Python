import sys, os, shutil, sqlite3, calendar
from datetime import datetime, timedelta
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_writable_dir():
    if os.name == 'nt':
        appdata = os.getenv('APPDATA')
        if appdata:
            path = os.path.join(appdata, "GestionMagasin")
            try:
                os.makedirs(path, exist_ok=True)
                return path
            except: pass
    return get_base_dir()

BASE_DIR = get_base_dir()
DATA_DIR = get_writable_dir()
DB_PATH = os.path.join(DATA_DIR, "gestion_benefices.db")

def lancer_rapports(parent=None):

    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    SESSION_PATH = os.path.join(DATA_DIR, "session.txt")
    RAPPORTS_DIR = os.path.join(DATA_DIR, "rapports")
    os.makedirs(RAPPORTS_DIR, exist_ok=True)

    def retour_login():
        import subprocess as sp
        try:
            login_exe = os.path.join(BASE_DIR, "login.exe")
            if os.path.exists(login_exe):
                sp.Popen([login_exe], cwd=BASE_DIR)
            else:
                sp.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
        except: pass
        os._exit(0)

    if not os.path.exists(SESSION_PATH):
        old = os.path.join(BASE_DIR, "session.txt")
        if os.path.exists(old):
            try: shutil.copy2(old, SESSION_PATH)
            except: pass
        if not os.path.exists(SESSION_PATH):
            retour_login()

    # ===== VERIF ADMIN =====
    def is_admin():
        try:
            if not os.path.exists(SESSION_PATH): return False
            with open(SESSION_PATH, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read().strip()
            # format possible: username ou id ou role
            user_ident = content.split("\n")[0].strip()
            conn_tmp = sqlite3.connect(DB_PATH)
            cur_tmp = conn_tmp.cursor()
            # cherche dans utilisateurs
            cur_tmp.execute("SELECT role, username, nom FROM utilisateurs WHERE username=? OR nom=? OR id=?", (user_ident, user_ident, user_ident))
            row = cur_tmp.fetchone()
            if row:
                role = str(row[0]).lower()
                conn_tmp.close()
                return role in ("admin", "administrateur", "administrator")
            # fallback: si contient admin dans le fichier
            conn_tmp.close()
            return "admin" in content.lower()
        except:
            return False

    IS_ADMIN = is_admin()

    try:
        import licence
        ok,_,_,_ = licence.verifier_licence()
        if not ok: retour_login()
    except: pass

    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
        EXCEL_OK = True
    except: EXCEL_OK=False
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.enums import TA_CENTER
        PDF_OK=True
    except: PDF_OK=False

    BG="#F1F5F9"; CARD="#FFFFFF"; BORDER="#E2E8F0"
    TEXT_MAIN="#0F172A"; TEXT_SOFT="#64748B"
    VIVID={"blue":"#2563EB","emerald":"#10B981","amber":"#F59E0B","violet":"#8B5CF6","rose":"#EF4444","cyan":"#06B6D4","slate":"#0F172A"}

    conn=sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory=sqlite3.Row
    cur=conn.cursor()

    fenetre=tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title(f"Rapports {'[ADMIN]' if IS_ADMIN else ''}")
    fenetre.geometry("1200x700")
    fenetre.minsize(900, 600)
    fenetre.configure(bg=BG)
    if not parent:
        try: fenetre.state('zoomed')
        except: pass

    def on_close():
        try: conn.close()
        except: pass
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_close)

    head=tk.Frame(fenetre, bg=VIVID["slate"], height=62)
    head.pack(fill="x", side="top")
    head.pack_propagate(False)
    tk.Label(head, text=f"📊 CENTRE DE RAPPORTS {' - ADMIN' if IS_ADMIN else ''}", font=("Segoe UI Black", 13), bg=VIVID["slate"], fg="white").pack(side="left", padx=18, pady=12)
    right_head=tk.Frame(head, bg=VIVID["slate"])
    right_head.pack(side="right", padx=12)
    lbl_clock=tk.Label(right_head, text="", font=("Consolas", 9), bg=VIVID["slate"], fg="#38BDF8")
    lbl_clock.pack(anchor="e")
    tk.Label(right_head, text=f"📁 {RAPPORTS_DIR} | Role: {'ADMIN' if IS_ADMIN else 'USER'}", font=("Consolas", 7), bg=VIVID["slate"], fg="#94A3B8").pack(anchor="e")
    def update_clock():
        try:
            if not fenetre.winfo_exists(): return
            lbl_clock.config(text=datetime.now().strftime("%d-%m-%Y %H:%M:%S"))
            fenetre.after(1000, update_clock)
        except: pass
    update_clock()

    outer=tk.Frame(fenetre, bg=BG)
    outer.pack(fill="both", expand=True)
    canvas=tk.Canvas(outer, bg=BG, highlightthickness=0)
    vbar=ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    hbar=ttk.Scrollbar(outer, orient="horizontal", command=canvas.xview)
    canvas.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
    vbar.pack(side="right", fill="y")
    hbar.pack(side="bottom", fill="x")
    canvas.pack(side="left", fill="both", expand=True)
    scroll_frame=tk.Frame(canvas, bg=BG)
    win_id=canvas.create_window((0,0), window=scroll_frame, anchor="nw")
    def on_canvas_config(e): canvas.itemconfig(win_id, width=e.width)
    canvas.bind("<Configure>", on_canvas_config)
    def on_frame_config(e): canvas.configure(scrollregion=canvas.bbox("all"))
    scroll_frame.bind("<Configure>", on_frame_config)
    def _on_mousewheel(e):
        try: canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        except:
            if e.num==4: canvas.yview_scroll(-1,"units")
            elif e.num==5: canvas.yview_scroll(1,"units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    filtre=tk.Frame(scroll_frame, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    filtre.pack(fill="x", padx=12, pady=10)
    def add_label(text, r, c): return tk.Label(filtre, text=text, font=("Segoe UI", 8, "bold"), bg=CARD, fg=TEXT_SOFT)
    add_label("VUE",0,0).grid(row=0, column=0, sticky="w", padx=8, pady=4)
    comboVue=ttk.Combobox(filtre, values=["Journalier","Hebdomadaire","Mensuel","Annuel"], width=12, state="readonly")
    comboVue.grid(row=0, column=1, padx=4, pady=4, sticky="ew"); comboVue.set("Journalier")
    add_label("PÉRIODE",0,2).grid(row=0, column=2, sticky="w", padx=8, pady=4)
    comboPeriode=ttk.Combobox(filtre, values=["Aujourd'hui","Hier","Cette semaine","Ce mois","Ce trimestre","Cette année","Personnalisé"], width=14, state="readonly")
    comboPeriode.grid(row=0, column=3, padx=4, pady=4, sticky="ew"); comboPeriode.set("Ce mois")

    def ouvrir_calendrier(entry):
        top=tk.Toplevel(fenetre); top.title("Calendrier"); top.geometry("320x340"); top.configure(bg="white"); top.grab_set(); top.transient(fenetre)
        now=datetime.now(); annee, mois = now.year, now.month
        fc=tk.Frame(top, bg="white"); fc.pack(fill="x", padx=10, pady=10)
        lbl=tk.Label(fc, text="", font=("Segoe UI",11,"bold"), bg="white"); lbl.pack(side="left")
        fcal=tk.Frame(top, bg="white"); fcal.pack(padx=10, pady=10)
        def dessiner(y,m):
            for w in fcal.winfo_children(): w.destroy()
            lbl.config(text=f"{calendar.month_name[m]} {y}")
            for i,j in enumerate(["Lu","Ma","Me","Je","Ve","Sa","Di"]): tk.Label(fcal, text=j, font=("Segoe UI",8,"bold"), bg="white", fg="#64748B", width=4).grid(row=0,column=i)
            for r,sem in enumerate(calendar.monthcalendar(y,m),1):
                for c,jour in enumerate(sem):
                    if jour==0: tk.Label(fcal, text="", bg="white", width=4).grid(row=r,column=c)
                    else:
                        b=tk.Button(fcal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI",9), command=lambda j=jour,yy=y,mm=m: choisir(yy,mm,j))
                        if y==now.year and m==now.month and jour==now.day: b.config(bg=VIVID["slate"], fg="white")
                        b.grid(row=r,column=c, padx=1,pady=1)
        def choisir(y,m,d): entry.delete(0,tk.END); entry.insert(0,f"{d:02d}-{m:02d}-{y}"); top.destroy(); generer_rapport()
        def prec():
            nonlocal annee,mois; mois-=1
            if mois<1: mois=12; annee-=1
            dessiner(annee,mois)
        def suiv():
            nonlocal annee,mois; mois+=1
            if mois>12: mois=1; annee+=1
            dessiner(annee,mois)
        tk.Button(fc, text="<", bd=0, bg="#EEF2F7", command=prec).pack(side="left", padx=5)
        tk.Button(fc, text=">", bd=0, bg="#EEF2F7", command=suiv).pack(side="left")
        tk.Button(fc, text="Aujourd'hui", bg=VIVID["emerald"], fg="white", bd=0, font=("Segoe UI",8,"bold"), command=lambda: choisir(now.year,now.month,now.day)).pack(side="right")
        dessiner(annee,mois)

    add_label("DU",0,4).grid(row=0, column=4, sticky="w", padx=8)
    txtDebut=tk.Entry(filtre, width=11, font=("Segoe UI",9,"bold"), bg="#F8FAFC", justify="center")
    txtDebut.grid(row=0, column=5, padx=2, sticky="ew")
    tk.Button(filtre, text="📅", bg=VIVID["slate"], fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtDebut)).grid(row=0, column=6, padx=2)
    add_label("AU",0,7).grid(row=0, column=7, sticky="w", padx=8)
    txtFin=tk.Entry(filtre, width=11, font=("Segoe UI",9,"bold"), bg="#F8FAFC", justify="center")
    txtFin.grid(row=0, column=8, padx=2, sticky="ew")
    tk.Button(filtre, text="📅", bg=VIVID["slate"], fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtFin)).grid(row=0, column=9, padx=2)

    def parse_date(s):
        if not s: return None
        s=str(s).strip()
        for fmt in ("%d-%m-%Y","%Y-%m-%d","%d/%m/%Y","%Y/%m/%d"):
            try: return datetime.strptime(s, fmt)
            except: pass
        try: return datetime.strptime(s[:10], "%Y-%m-%d")
        except:
            try: return datetime.strptime(s[:10], "%d-%m-%Y")
            except: return None

    def set_dates(event=None):
        today=datetime.now(); p=str(comboPeriode.get())
        if p=="Aujourd'hui": d=f=today
        elif p=="Hier": d=f=today-timedelta(days=1)
        elif p=="Cette semaine": d=today-timedelta(days=today.weekday()); f=today
        elif p=="Ce mois": d=today.replace(day=1); f=today
        elif p=="Ce trimestre": q=(today.month-1)//3; d=today.replace(month=q*3+1, day=1); f=today
        elif p=="Cette année": d=today.replace(month=1, day=1); f=today
        else: return
        txtDebut.delete(0,tk.END); txtDebut.insert(0,d.strftime("%d-%m-%Y"))
        txtFin.delete(0,tk.END); txtFin.insert(0,f.strftime("%d-%m-%Y"))
        generer_rapport()
    comboPeriode.bind("<<ComboboxSelected>>", set_dates)

    top=tk.Frame(scroll_frame, bg=BG)
    top.pack(fill="x", padx=12, pady=6)
    for i in range(4): top.grid_columnconfigure(i, weight=1, uniform="cards")
    def carte_pro(parent, icone, titre, couleur_bg, couleur_bar, couleur_text, tip, r, c):
        card=tk.Frame(parent, bg=couleur_bg, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)
        tk.Frame(card, bg=couleur_bar, height=4).pack(fill="x", side="top")
        inner=tk.Frame(card, bg=couleur_bg)
        inner.pack(fill="both", padx=12, pady=8, expand=True)
        tk.Label(inner, text=f"{icone} {titre.upper()}", font=("Segoe UI", 8, "bold"), bg=couleur_bg, fg=TEXT_SOFT, wraplength=200).pack(anchor="w")
        big=tk.Label(inner, text="0", font=("Segoe UI Black", 13), bg=couleur_bg, fg=couleur_text)
        big.pack(anchor="w", pady=(4,0))
        small=tk.Label(inner, text="", font=("Segoe UI", 8), bg=couleur_bg, fg=TEXT_SOFT, wraplength=200, justify="left")
        small.pack(anchor="w")
        return big, small

    lblVentes, subVentes = carte_pro(top, "💰", "Chiffre d'Affaires", "#EFF6FF", VIVID["blue"], VIVID["blue"], "", 0,0)
    lblAchats, subAchats = carte_pro(top, "📦", "Achats", "#FFFBEB", VIVID["amber"], VIVID["amber"], "", 0,1)
    lblBenef, subBenef = carte_pro(top, "📈", "Bénéfice Net", "#ECFDF5", VIVID["emerald"], VIVID["emerald"], "", 0,2)
    card_stock=tk.Frame(top, bg="#ECFEFF", highlightbackground=BORDER, highlightthickness=1)
    card_stock.grid(row=0, column=3, sticky="nsew", padx=4, pady=4)
    tk.Frame(card_stock, bg=VIVID["cyan"], height=4).pack(fill="x", side="top")
    inner_stock=tk.Frame(card_stock, bg="#ECFEFF")
    inner_stock.pack(fill="both", padx=12, pady=6, expand=True)
    tk.Label(inner_stock, text="🏬 CAPITAL EN STOCK", font=("Segoe UI", 8, "bold"), bg="#ECFEFF", fg=TEXT_SOFT).pack(anchor="w")
    lblStockAchat=tk.Label(inner_stock, text="0 FBu", font=("Segoe UI Black", 12), bg="#ECFEFF", fg=VIVID["cyan"]); lblStockAchat.pack(anchor="w")
    lblStockVente=tk.Label(inner_stock, text="Revente: 0", font=("Segoe UI", 8), bg="#ECFEFF", fg=TEXT_MAIN); lblStockVente.pack(anchor="w")
    lblStockBenef=tk.Label(inner_stock, text="Bénéf futur: 0", font=("Segoe UI", 8, "bold"), bg="#ECFEFF", fg=VIVID["emerald"]); lblStockBenef.pack(anchor="w")

    center=tk.Frame(scroll_frame, bg=BG)
    center.pack(fill="both", expand=True, padx=12, pady=5)
    center.grid_columnconfigure(0, weight=3); center.grid_columnconfigure(1, weight=2); center.grid_rowconfigure(0, weight=1)

    frame_left=tk.Frame(center, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    frame_left.grid(row=0, column=0, sticky="nsew", padx=(0,4), pady=5)
    frame_left.grid_rowconfigure(1, weight=1); frame_left.grid_columnconfigure(0, weight=1)
    tk.Label(frame_left, text="📈 Évolution par période • Clique sur colonne pour trier", font=("Segoe UI", 9, "bold"), bg=CARD).grid(row=0, column=0, sticky="w", padx=10, pady=6)
    cols=("Periode","Ventes","Achats","Bénéfice","Factures")
    table=ttk.Treeview(frame_left, columns=cols, show="headings", height=12)
    for c in cols: table.heading(c, text=c, command=lambda col=c: trier_col(col, False))
    table.column("Periode", width=120, anchor="w", minwidth=80)
    for c in cols[1:]: table.column(c, width=100, anchor="center", minwidth=70)
    table.tag_configure("pair", background="#F8FAFC"); table.tag_configure("impair", background="white")
    table.grid(row=1, column=0, sticky="nsew", padx=(8,0), pady=(0,5))
    sy=ttk.Scrollbar(frame_left, orient="vertical", command=table.yview)
    sx=ttk.Scrollbar(frame_left, orient="horizontal", command=table.xview)
    table.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
    sy.grid(row=1, column=1, sticky="ns"); sx.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(8,0))

    frame_right=tk.Frame(center, bg=BG)
    frame_right.grid(row=0, column=1, sticky="nsew", padx=(4,0), pady=5)
    frame_right.grid_rowconfigure(0, weight=1); frame_right.grid_rowconfigure(1, weight=1); frame_right.grid_columnconfigure(0, weight=1)
    ft=tk.Frame(frame_right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    ft.grid(row=0, column=0, sticky="nsew", pady=(0,4))
    ft.grid_rowconfigure(1, weight=1); ft.grid_columnconfigure(0, weight=1)
    tk.Label(ft, text="🏆 Top 10 Produits rentables", font=("Segoe UI", 9, "bold"), bg=CARD, fg=VIVID["violet"]).grid(row=0, column=0, sticky="w", padx=8, pady=5)
    list_top_prod=tk.Listbox(ft, font=("Consolas", 8), bd=0, highlightthickness=0, height=8)
    list_top_prod.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
    sb1=ttk.Scrollbar(ft, orient="vertical", command=list_top_prod.yview); list_top_prod.config(yscrollcommand=sb1.set); sb1.grid(row=1, column=1, sticky="ns")
    fb=tk.Frame(frame_right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    fb.grid(row=1, column=0, sticky="nsew", pady=(4,0))
    fb.grid_rowconfigure(1, weight=1); fb.grid_columnconfigure(0, weight=1)
    tk.Label(fb, text="⚠ Alertes Stock", font=("Segoe UI", 9, "bold"), bg=CARD, fg=VIVID["rose"]).grid(row=0, column=0, sticky="w", padx=8, pady=5)
    list_top_cli=tk.Listbox(fb, font=("Consolas", 8), bd=0, highlightthickness=0, height=8)
    list_top_cli.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
    sb2=ttk.Scrollbar(fb, orient="vertical", command=list_top_cli.yview); list_top_cli.config(yscrollcommand=sb2.set); sb2.grid(row=1, column=1, sticky="ns")

    def fmt(n):
        try: return f"{float(n or 0):,.0f}".replace(",", " ")
        except: return "0"

    rapport_data=[]; capital_data={"achat":0,"vente":0,"benef":0}

    def trier_col(col, rev):
        data=[(table.set(k,col), k) for k in table.get_children('')]
        try: data.sort(key=lambda t: float(str(t[0]).replace(' ','').replace('%','') or 0), reverse=rev)
        except: data.sort(key=lambda t: str(t[0]).lower(), reverse=rev)
        for idx,(v,k) in enumerate(data): table.move(k,'',idx)
        table.heading(col, command=lambda: trier_col(col, not rev))

    def generer_rapport():
        nonlocal rapport_data, capital_data
        d_str=txtDebut.get().strip(); f_str=txtFin.get().strip()
        dd=parse_date(d_str); ff=parse_date(f_str)
        if not dd or not ff: return
        dd_s=dd.replace(hour=0,minute=0,second=0); ff_e=ff.replace(hour=23,minute=59,second=59)
        vue=comboVue.get()
        try:
            table.delete(*table.get_children()); rapport_data.clear(); list_top_prod.delete(0,tk.END); list_top_cli.delete(0,tk.END)
            cur.execute("SELECT date_vente, montant FROM ventes")
            ventes_all=cur.fetchall()
            cur.execute("SELECT date_achat, montant FROM achats")
            achats_all=cur.fetchall()
            cur.execute("SELECT date_calcul, benefice FROM benefices")
            benef_all=cur.fetchall()
            grouped=defaultdict(lambda: {"v":0,"a":0,"b":0,"nb":0})
            total_v=total_a=total_b=0; nb_fact=0
            for ds,m in ventes_all:
                dt=parse_date(str(ds))
                if dt and dd_s<=dt<=ff_e:
                    total_v+=float(m or 0); nb_fact+=1
                    key=dt.strftime("%d-%m-%Y")
                    if vue=="Hebdomadaire": key=f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                    if vue=="Mensuel": key=dt.strftime("%m/%Y")
                    if vue=="Annuel": key=dt.strftime("%Y")
                    grouped[key]["v"]+=float(m or 0); grouped[key]["nb"]+=1
            for ds,m in achats_all:
                dt=parse_date(str(ds))
                if dt and dd_s<=dt<=ff_e:
                    total_a+=float(m or 0)
                    key=dt.strftime("%d-%m-%Y")
                    if vue=="Hebdomadaire": key=f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                    if vue=="Mensuel": key=dt.strftime("%m/%Y")
                    if vue=="Annuel": key=dt.strftime("%Y")
                    grouped[key]["a"]+=float(m or 0)
            for ds,b in benef_all:
                dt=parse_date(str(ds))
                if dt and dd_s<=dt<=ff_e:
                    total_b+=float(b or 0)
                    key=dt.strftime("%d-%m-%Y")
                    if vue=="Hebdomadaire": key=f"S{dt.isocalendar()[1]} - {dt.strftime('%Y')}"
                    if vue=="Mensuel": key=dt.strftime("%m/%Y")
                    if vue=="Annuel": key=dt.strftime("%Y")
                    grouped[key]["b"]+=float(b or 0)
            if total_b==0:
                try:
                    cur.execute("SELECT v.date_vente, dv.benefice_total FROM detail_vente dv JOIN ventes v ON v.id=dv.vente_id")
                    for ds,b in cur.fetchall():
                        dt=parse_date(str(ds))
                        if dt and dd_s<=dt<=ff_e:
                            total_b+=float(b or 0)
                            key=dt.strftime("%d-%m-%Y")
                            if vue=="Mensuel": key=dt.strftime("%m/%Y")
                            if vue=="Annuel": key=dt.strftime("%Y")
                            grouped[key]["b"]+=float(b or 0)
                except: pass
            lblVentes.config(text=f"{fmt(total_v)} FBu"); subVentes.config(text=f"{nb_fact} factures • {comboVue.get()}")
            lblAchats.config(text=f"{fmt(total_a)} FBu"); subAchats.config(text=f"Approvisionnement {comboPeriode.get()}")
            lblBenef.config(text=f"{fmt(total_b)} FBu"); subBenef.config(text=f"Net gagné")
            cur.execute("SELECT COALESCE(SUM(stock*prix_achat),0), COALESCE(SUM(stock*prix_vente),0) FROM produits")
            achat_stock, vente_stock=cur.fetchone(); benef_futur=vente_stock-achat_stock
            capital_data={"achat":achat_stock,"vente":vente_stock,"benef":benef_futur}
            lblStockAchat.config(text=f"{fmt(achat_stock)} FBu")
            lblStockVente.config(text=f"Revente: {fmt(vente_stock)} FBu")
            lblStockBenef.config(text=f"Bénéf futur: {fmt(benef_futur)} FBu ({(benef_futur/achat_stock*100) if achat_stock else 0:.0f}%)")
            def sort_key(k):
                try:
                    if k.startswith("S"): return datetime.strptime(k.split("-")[-1].strip(), "%Y")
                    if "/" in k and len(k)==7: return datetime.strptime(k, "%m/%Y")
                    if len(k)==4: return datetime.strptime(k, "%Y")
                    return datetime.strptime(k, "%d-%m-%Y")
                except: return datetime.min
            for idx,key in enumerate(sorted(grouped.keys(), key=sort_key)):
                g=grouped[key]; tag="pair" if idx%2==0 else "impair"
                table.insert("", tk.END, values=(key, fmt(g['v']), fmt(g['a']), fmt(g['b']), g['nb']), tags=(tag,))
                rapport_data.append([key, g['v'], g['a'], g['b'], g['nb']])
            cur.execute("SELECT p.nom, SUM(b.benefice) as ben FROM benefices b JOIN produits p ON p.id=b.produit_id GROUP BY p.nom ORDER BY ben DESC LIMIT 10")
            for nom,ben in cur.fetchall(): list_top_prod.insert(tk.END, f"{nom[:22]:22} │ {fmt(ben):>10} FBu")
            cur.execute("SELECT nom, stock, stock_min FROM produits WHERE stock <= stock_min ORDER BY stock LIMIT 10")
            rows=cur.fetchall()
            if not rows: list_top_cli.insert(tk.END, "✅ Aucune rupture - Stock OK")
            else:
                for nom,stock,mini in rows: list_top_cli.insert(tk.END, f"⚠ {nom[:18]:18} │ {stock:>3}/{mini:<3} RUPTURE")
        except Exception as e: messagebox.showerror("Erreur", str(e), parent=fenetre)

    # ===== SUPPRESSION ADMIN =====
    def supprimer_rapport():
        if not IS_ADMIN:
            messagebox.showerror("Accès refusé", "Seul l'admin peut supprimer les rapports.", parent=fenetre)
            return
        sel = table.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionne une ligne du tableau à supprimer.", parent=fenetre)
            return
        periode = table.item(sel[0])["values"][0]
        if not messagebox.askyesno("CONFIRMER SUPPRESSION ADMIN", f"⚠ Tu vas SUPPRIMER définitivement toutes les données de:\n\n{periode}\n\n• Ventes\n• Achats\n• Bénéfices\n\nCette action est IRRÉVERSIBLE!\nContinuer?", parent=fenetre, icon="warning"):
            return

        # demande mot de passe admin pour sécurité
        top_pass = tk.Toplevel(fenetre)
        top_pass.title("Sécurité Admin")
        top_pass.geometry("320x160")
        top_pass.configure(bg="white")
        top_pass.grab_set()
        top_pass.transient(fenetre)
        tk.Label(top_pass, text="🔐 Mot de passe Admin requis", font=("Segoe UI", 10, "bold"), bg="white").pack(pady=10)
        entry_pass = tk.Entry(top_pass, show="*", font=("Segoe UI", 11), justify="center")
        entry_pass.pack(pady=10, padx=20, fill="x")
        entry_pass.focus()
        result = {"ok": False}

        def valider():
            pwd = entry_pass.get().strip()
            try:
                cur.execute("SELECT mot_de_passe FROM utilisateurs WHERE role IN ('admin','administrateur','administrator') LIMIT 1")
                r = cur.fetchone()
                if r and (pwd == r[0] or pwd == str(r[0])):
                    result["ok"] = True
                    top_pass.destroy()
                else:
                    # essaie aussi avec username du session
                    with open(SESSION_PATH, "r", encoding="utf-8", errors="ignore") as f:
                        u = f.read().split("\n")[0].strip()
                    cur.execute("SELECT mot_de_passe FROM utilisateurs WHERE username=? OR nom=?", (u,u))
                    rr = cur.fetchone()
                    if rr and pwd == str(rr[0]):
                        result["ok"] = True
                        top_pass.destroy()
                    else:
                        messagebox.showerror("Erreur", "Mot de passe incorrect", parent=top_pass)
            except Exception as e:
                messagebox.showerror("Erreur", str(e), parent=top_pass)

        tk.Button(top_pass, text="Valider", bg=VIVID["rose"], fg="white", bd=0, font=("Segoe UI", 10, "bold"), padx=20, pady=8, command=valider).pack(pady=10)
        entry_pass.bind("<Return>", lambda e: valider())
        fenetre.wait_window(top_pass)

        if not result["ok"]:
            return

        try:
            # conversion periode -> dates pour suppression
            # periode peut etre 25-08-2026 ou 08/2026 ou 2026 ou S35 - 2026
            conn.execute("BEGIN")
            # on supprime sur la période globale filtrée DU-AU, plus précis que par ligne
            dd = parse_date(txtDebut.get())
            ff = parse_date(txtFin.get())
            if dd and ff:
                dd_s = dd.strftime("%Y-%m-%d")
                ff_s = ff.strftime("%Y-%m-%d")
                # les dates en DB sont souvent %d-%m-%Y ou %Y-%m-%d, on supprime avec LIKE pour couvrir les 2 formats
                # suppression simple: on vide les 3 tables pour l'intervalle si la periode sélectionnée = toute la période
                # Si Journalier, on supprime juste le jour sélectionné
                if "/" in periode and len(periode)==7: # Mensuel 08/2026
                    m,y = periode.split("/")
                    # delete where month/year match
                    cur.execute(f"DELETE FROM ventes WHERE strftime('%m/%Y', date_vente) =? OR substr(date_vente,4,7)=?", (periode, periode))
                    cur.execute(f"DELETE FROM achats WHERE strftime('%m/%Y', date_achat) =? OR substr(date_achat,4,7)=?", (periode, periode))
                    cur.execute(f"DELETE FROM benefices WHERE strftime('%m/%Y', date_calcul) =? OR substr(date_calcul,4,7)=?", (periode, periode))
                elif len(periode)==4 and periode.isdigit(): # Annuel
                    cur.execute("DELETE FROM ventes WHERE date_vente LIKE?", (f"%{periode}%",))
                    cur.execute("DELETE FROM achats WHERE date_achat LIKE?", (f"%{periode}%",))
                    cur.execute("DELETE FROM benefices WHERE date_calcul LIKE?", (f"%{periode}%",))
                else: # Journalier ou semaine -> on supprime le jour exact
                    # essaie les 2 formats
                    cur.execute("DELETE FROM ventes WHERE date_vente =? OR date_vente =?", (periode, parse_date(periode).strftime("%Y-%m-%d") if parse_date(periode) else ""))
                    cur.execute("DELETE FROM achats WHERE date_achat =? OR date_achat =?", (periode, parse_date(periode).strftime("%Y-%m-%d") if parse_date(periode) else ""))
                    cur.execute("DELETE FROM benefices WHERE date_calcul =? OR date_calcul =?", (periode, parse_date(periode).strftime("%Y-%m-%d") if parse_date(periode) else ""))
                    # supprime aussi detail_vente liés
                    try:
                        cur.execute("DELETE FROM detail_vente WHERE vente_id NOT IN (SELECT id FROM ventes)")
                    except: pass

            conn.commit()
            messagebox.showinfo("Supprimé", f"Période {periode} supprimée par ADMIN.\nBase mise à jour.", parent=fenetre)
            generer_rapport()
        except Exception as e:
            conn.rollback()
            messagebox.showerror("Erreur suppression", str(e), parent=fenetre)

    def export_excel_pro():
        if not EXCEL_OK: messagebox.showerror("Lib","pip install openpyxl", parent=fenetre); return
        if not rapport_data: messagebox.showwarning("Vide","Génère d'abord", parent=fenetre); return
        os.makedirs(RAPPORTS_DIR, exist_ok=True)
        nom=f"Rapport_{comboVue.get()}_{txtDebut.get().replace('-','')}_{txtFin.get().replace('-','')}.xlsx"
        path=filedialog.asksaveasfilename(initialdir=RAPPORTS_DIR, initialfile=nom, defaultextension=".xlsx", filetypes=[("Excel","*.xlsx")])
        if not path: return
        wb=openpyxl.Workbook(); ws=wb.active; ws.title="Résumé"
        header_fill=PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        header_font=Font(color="FFFFFF", bold=True, size=11)
        blue_fill=PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
        thin=Side(style="thin", color="E2E8F0"); border=Border(left=thin,right=thin,top=thin,bottom=thin)
        ws.merge_cells('A1:E1'); ws['A1']=f"GESTION PRO ULTRA - {comboVue.get().upper()} DU {txtDebut.get()} AU {txtFin.get()}"; ws['A1'].font=Font(bold=True,size=14); ws['A1'].alignment=Alignment(horizontal="center")
        ws.append([]); ws.append(["Chiffre Affaires","Achats","Bénéfice Net","Capital Investi","Revente + Benef futur"])
        for col in range(1,6):
            c=ws.cell(row=3,column=col); c.fill=header_fill; c.font=header_font; c.border=border; c.alignment=Alignment(horizontal="center")
        ws.append([lblVentes.cget("text"),lblAchats.cget("text"),lblBenef.cget("text"),lblStockAchat.cget("text"), f"{fmt(capital_data['vente'])} / {fmt(capital_data['benef'])}"])
        ws.append([]); ws.append(["Période","Ventes","Achats","Bénéfice","Factures"])
        for col in range(1,6):
            c=ws.cell(row=7,column=col); c.fill=blue_fill; c.font=header_font; c.border=border; c.alignment=Alignment(horizontal="center")
        for row in rapport_data: ws.append([row[0],row[1],row[2],row[3],row[4]])
        wb.save(path); messagebox.showinfo("OK", f"Excel PRO enregistré:\n{path}", parent=fenetre)

    def export_pdf_pro():
        if not PDF_OK: messagebox.showerror("Lib","pip install reportlab", parent=fenetre); return
        if not rapport_data: messagebox.showwarning("Vide","Génère d'abord", parent=fenetre); return
        os.makedirs(RAPPORTS_DIR, exist_ok=True)
        nom=f"Rapport_{comboVue.get()}_{txtDebut.get().replace('-','')}_{txtFin.get().replace('-','')}.pdf"
        path=filedialog.asksaveasfilename(initialdir=RAPPORTS_DIR, initialfile=nom, defaultextension=".pdf", filetypes=[("PDF","*.pdf")])
        if not path: return
        doc=SimpleDocTemplate(path, pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm, topMargin=1.5*cm, bottomMargin=1.5*cm)
        from reportlab.lib.styles import getSampleStyleSheet
        styles=getSampleStyleSheet()
        style_title=ParagraphStyle('title', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor("#0F172A"), alignment=TA_CENTER, spaceAfter=6)
        style_sub=ParagraphStyle('sub', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor("#64748B"), alignment=TA_CENTER, spaceAfter=12)
        story=[]; story.append(Paragraph("GESTION MAGASIN - RAPPORT PRO ULTRA", style_title))
        story.append(Paragraph(f"{comboVue.get()} | {txtDebut.get()} au {txtFin.get()} | {datetime.now().strftime('%d-%m-%Y %H:%M')}", style_sub)); story.append(Spacer(1,0.5*cm))
        resume_data=[["CA Ventes","Achats","Bénéf Net","Capital Investi","Revente / Benef futur"], [lblVentes.cget("text"),lblAchats.cget("text"),lblBenef.cget("text"),lblStockAchat.cget("text"), f"{fmt(capital_data['vente'])} / {fmt(capital_data['benef'])}"]]
        t=Table(resume_data, colWidths=[3.2*cm]*5)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor("#0F172A")),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('GRID',(0,0),(-1,-1),0.5,colors.HexColor("#E2E8F0")),('BOTTOMPADDING',(0,0),(-1,-1),8),]))
        story.append(t); story.append(Spacer(1,0.8*cm))
        detail=[["Période","Ventes","Achats","Bénéfice","Fact"]]
        for r in rapport_data: detail.append([r[0],fmt(r[1]),fmt(r[2]),fmt(r[3]),str(r[4])])
        t2=Table(detail, colWidths=[3.2*cm,3*cm,3*cm,3*cm,2*cm])
        t2.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor("#2563EB")),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('GRID',(0,0),(-1,-1),0.5,colors.HexColor("#E2E8F0")),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor("#F8FAFC")]),]))
        story.append(t2); doc.build(story); messagebox.showinfo("OK", f"PDF PRO enregistré:\n{path}", parent=fenetre)

    btn_frame=tk.Frame(scroll_frame, bg=BG)
    btn_frame.pack(fill="x", padx=12, pady=10)
    for i in range(5): btn_frame.grid_columnconfigure(i, weight=1)
    tk.Button(btn_frame, text="↻ Générer", bg=VIVID["slate"], fg="white", font=("Segoe UI",9,"bold"), bd=0, pady=10, cursor="hand2", command=generer_rapport).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
    tk.Button(btn_frame, text="📊 Excel", bg=VIVID["emerald"], fg="white", font=("Segoe UI",9,"bold"), bd=0, pady=10, cursor="hand2", command=export_excel_pro).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
    tk.Button(btn_frame, text="📄 PDF", bg=VIVID["rose"], fg="white", font=("Segoe UI",9,"bold"), bd=0, pady=10, cursor="hand2", command=export_pdf_pro).grid(row=0, column=2, sticky="ew", padx=3, pady=3)
    tk.Button(btn_frame, text="📁 Dossier", bg="white", fg=TEXT_MAIN, font=("Segoe UI",9,"bold"), bd=1, pady=10, cursor="hand2", command=lambda: os.startfile(RAPPORTS_DIR) if os.name=='nt' and os.path.exists(RAPPORTS_DIR) else messagebox.showinfo("Dossier", RAPPORTS_DIR, parent=fenetre)).grid(row=0, column=3, sticky="ew", padx=3, pady=3)

    # BOUTON ADMIN SEULEMENT
    if IS_ADMIN:
        tk.Button(btn_frame, text="🗑️ SUPPRIMER (Admin)", bg="#DC2626", fg="white", font=("Segoe UI",9,"bold"), bd=0, pady=10, cursor="hand2", command=supprimer_rapport).grid(row=0, column=4, sticky="ew", padx=3, pady=3)
    else:
        # bouton grisé pour user normal
        tk.Button(btn_frame, text="🔒 Suppression Admin", bg="#94A3B8", fg="white", font=("Segoe UI",8,"bold"), bd=0, pady=10, state="disabled").grid(row=0, column=4, sticky="ew", padx=3, pady=3)

    comboVue.bind("<<ComboboxSelected>>", lambda e: generer_rapport())
    set_dates()
    generer_rapport()
    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_rapports()