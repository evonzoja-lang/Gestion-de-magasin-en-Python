import protection
protection.proteger()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, os, sys, calendar
from datetime import datetime, timedelta
from collections import defaultdict

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(BASE_DIR, "session.txt")
RAPPORTS_DIR = os.path.join(BASE_DIR, "rapports")
os.makedirs(RAPPORTS_DIR, exist_ok=True)

def retour_login():
    import subprocess as sp
    try:
        login_exe = os.path.join(BASE_DIR, "login.exe")
        if os.path.exists(login_exe):
            sp.Popen([login_exe], cwd=BASE_DIR, creationflags=sp.DETACHED_PROCESS if os.name=='nt' else 0)
        else:
            sp.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
    except: pass
    os._exit(0)

if not os.path.exists(SESSION_PATH): retour_login()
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

fenetre=tk.Tk()
fenetre.title("Rapports")
fenetre.geometry("1600x950")
fenetre.configure(bg=BG)
fenetre.state('zoomed')

def on_close():
    try: fenetre.destroy()
    except: pass
    os._exit(0)
fenetre.protocol("WM_DELETE_WINDOW", on_close)

# HEADER
head=tk.Frame(fenetre, bg=VIVID["slate"], height=72)
head.pack(fill="x")
tk.Label(head, text="📊  CENTRE DE RAPPORTS", font=("Segoe UI Black", 16), bg=VIVID["slate"], fg="white").pack(side="left", padx=24, pady=18)
right_head=tk.Frame(head, bg=VIVID["slate"])
right_head.pack(side="right", padx=20)
lbl_clock=tk.Label(right_head, text="", font=("Consolas", 10), bg=VIVID["slate"], fg="#38BDF8")
lbl_clock.pack(anchor="e")
tk.Label(right_head, text=f"📁 {RAPPORTS_DIR}", font=("Consolas", 8), bg=VIVID["slate"], fg="#94A3B8").pack(anchor="e")

def update_clock():
    try:
        if not fenetre.winfo_exists(): return
        lbl_clock.config(text=datetime.now().strftime("%d-%m-%Y  %H:%M:%S"))
        fenetre.after(1000, update_clock)
    except: pass
update_clock()

# FILTRES
filtre=tk.Frame(fenetre, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
filtre.pack(fill="x", padx=20, pady=12)

def add_label(text):
    return tk.Label(filtre, text=text, font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT)

add_label("VUE").pack(side="left", padx=(15,4))
comboVue=ttk.Combobox(filtre, values=["Journalier","Hebdomadaire","Mensuel","Annuel"], width=13, state="readonly")
comboVue.pack(side="left", padx=4); comboVue.set("Journalier")

add_label("PÉRIODE").pack(side="left", padx=(15,4))
comboPeriode=ttk.Combobox(filtre, values=["Aujourd'hui","Hier","Cette semaine","Ce mois","Ce trimestre","Cette année","Personnalisé"], width=15, state="readonly")
comboPeriode.pack(side="left", padx=4); comboPeriode.set("Ce mois")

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
        nonlocal annee,mois
        mois-=1
        if mois<1: mois=12; annee-=1
        dessiner(annee,mois)
    def suiv():
        nonlocal annee,mois
        mois+=1
        if mois>12: mois=1; annee+=1
        dessiner(annee,mois)
    tk.Button(fc, text="<", bd=0, bg="#EEF2F7", command=prec).pack(side="left", padx=5)
    tk.Button(fc, text=">", bd=0, bg="#EEF2F7", command=suiv).pack(side="left")
    tk.Button(fc, text="Aujourd'hui", bg=VIVID["emerald"], fg="white", bd=0, font=("Segoe UI",8,"bold"), command=lambda: choisir(now.year,now.month,now.day)).pack(side="right")
    dessiner(annee,mois)

add_label("DU").pack(side="left", padx=(15,2))
txtDebut=tk.Entry(filtre, width=11, font=("Segoe UI",10,"bold"), bg="#F8FAFC", justify="center")
txtDebut.pack(side="left", padx=2)
tk.Button(filtre, text="📅", bg=VIVID["slate"], fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtDebut)).pack(side="left", padx=2)

add_label("AU").pack(side="left", padx=(8,2))
txtFin=tk.Entry(filtre, width=11, font=("Segoe UI",10,"bold"), bg="#F8FAFC", justify="center")
txtFin.pack(side="left", padx=2)
tk.Button(filtre, text="📅", bg=VIVID["slate"], fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtFin)).pack(side="left", padx=2)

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

# KPI CARDS - SANS MARGE ET PANIER
top=tk.Frame(fenetre, bg=BG)
top.pack(fill="x", padx=20, pady=8)

def tooltip(widget, text):
    tip=None
    def show(e):
        nonlocal tip
        if tip: return
        x=e.x_root+15; y=e.y_root+10
        tip=tk.Toplevel(fenetre); tip.wm_overrideredirect(True); tip.wm_geometry(f"+{x}+{y}")
        tk.Label(tip, text=text, bg="#0F172A", fg="white", font=("Segoe UI",9), padx=12, pady=8, justify="left").pack()
    def hide(e):
        nonlocal tip
        if tip: tip.destroy(); tip=None
    widget.bind("<Enter>", show); widget.bind("<Leave>", hide)

def carte_pro(parent, icone, titre, couleur_bg, couleur_bar, couleur_text, tip):
    card=tk.Frame(parent, bg=couleur_bg, highlightbackground=BORDER, highlightthickness=1)
    card.pack(side="left", fill="both", expand=True, padx=5)
    tk.Frame(card, bg=couleur_bar, height=4).pack(fill="x", side="top")
    inner=tk.Frame(card, bg=couleur_bg)
    inner.pack(fill="both", padx=14, pady=10)
    tk.Label(inner, text=f"{icone}  {titre.upper()}", font=("Segoe UI", 8, "bold"), bg=couleur_bg, fg=TEXT_SOFT).pack(anchor="w")
    big=tk.Label(inner, text="0", font=("Segoe UI Black", 16), bg=couleur_bg, fg=couleur_text)
    big.pack(anchor="w", pady=(6,2))
    small=tk.Label(inner, text="", font=("Segoe UI", 8), bg=couleur_bg, fg=TEXT_SOFT, justify="left")
    small.pack(anchor="w")
    tooltip(card, tip); tooltip(inner, tip); tooltip(big, tip); tooltip(small, tip)
    return big, small

lblVentes, subVentes = carte_pro(top, "💰", "Chiffre d'Affaires", "#EFF6FF", VIVID["blue"], VIVID["blue"], "Total des ventes TTC sur la période")
lblAchats, subAchats = carte_pro(top, "📦", "Achats Fournisseurs", "#FFFBEB", VIVID["amber"], VIVID["amber"], "Total dépensé chez fournisseurs")
lblBenef, subBenef = carte_pro(top, "📈", "Bénéfice Net", "#ECFDF5", VIVID["emerald"], VIVID["emerald"], "Bénéfice réel = Ventes - Achats")
# Carte stock élargie
card_stock=tk.Frame(top, bg="#ECFEFF", highlightbackground=BORDER, highlightthickness=1)
card_stock.pack(side="left", fill="both", expand=True, padx=5)
tk.Frame(card_stock, bg=VIVID["cyan"], height=4).pack(fill="x", side="top")
inner_stock=tk.Frame(card_stock, bg="#ECFEFF")
inner_stock.pack(fill="both", padx=14, pady=8)
tk.Label(inner_stock, text="🏬  CAPITAL EN STOCK", font=("Segoe UI", 8, "bold"), bg="#ECFEFF", fg=TEXT_SOFT).pack(anchor="w")
lblStockAchat=tk.Label(inner_stock, text="0 FBu", font=("Segoe UI Black", 13), bg="#ECFEFF", fg=VIVID["cyan"])
lblStockAchat.pack(anchor="w", pady=(4,0))
lblStockVente=tk.Label(inner_stock, text="Revente: 0", font=("Segoe UI", 8), bg="#ECFEFF", fg=TEXT_MAIN)
lblStockVente.pack(anchor="w")
lblStockBenef=tk.Label(inner_stock, text="Bénéf futur: 0", font=("Segoe UI", 8, "bold"), bg="#ECFEFF", fg=VIVID["emerald"])
lblStockBenef.pack(anchor="w")
tooltip(card_stock, "ARGENT IMMOBILISÉ EN RAYON\n• Investi: ce que tu as payé\n• Revente: ce que tu vas encaisser\n• Bénéf futur: marge si tout vendu")

center=tk.Frame(fenetre, bg=BG)
center.pack(fill="both", expand=True, padx=20, pady=5)
center.grid_columnconfigure(0, weight=3)
center.grid_columnconfigure(1, weight=2)
center.grid_rowconfigure(0, weight=1)

# CORRECTION BUG GRID/PACK - frame_left tout en GRID
frame_left=tk.Frame(center, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
frame_left.grid(row=0, column=0, sticky="nsew", padx=(0,6), pady=5)
frame_left.grid_rowconfigure(1, weight=1)
frame_left.grid_columnconfigure(0, weight=1)

tk.Label(frame_left, text="📈  Évolution par période  •  Clique sur colonne pour trier", font=("Segoe UI", 10, "bold"), bg=CARD).grid(row=0, column=0, sticky="w", padx=12, pady=8)

cols=("Periode","Ventes","Achats","Bénéfice","Factures")
table=ttk.Treeview(frame_left, columns=cols, show="headings", height=15)
for c in cols: table.heading(c, text=c, command=lambda col=c: trier_col(col, False))
table.column("Periode", width=150, anchor="w")
for c in cols[1:]: table.column(c, width=130, anchor="center")
table.tag_configure("pair", background="#F8FAFC"); table.tag_configure("impair", background="white")
table.grid(row=1, column=0, sticky="nsew", padx=(10,0), pady=(0,5))

sy=ttk.Scrollbar(frame_left, orient="vertical", command=table.yview)
sx=ttk.Scrollbar(frame_left, orient="horizontal", command=table.xview)
table.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
sy.grid(row=1, column=1, sticky="ns", pady=(0,5))
sx.grid(row=2, column=0, sticky="ew", padx=(10,0))

frame_right=tk.Frame(center, bg=BG)
frame_right.grid(row=0, column=1, sticky="nsew", padx=(6,0), pady=5)
frame_right.grid_rowconfigure(0, weight=1); frame_right.grid_rowconfigure(1, weight=1)
frame_right.grid_columnconfigure(0, weight=1)

ft=tk.Frame(frame_right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
ft.grid(row=0, column=0, sticky="nsew", pady=(0,5))
ft.grid_rowconfigure(1, weight=1); ft.grid_columnconfigure(0, weight=1)
tk.Label(ft, text="🏆  Top 10 Produits les plus rentables", font=("Segoe UI", 10, "bold"), bg=CARD, fg=VIVID["violet"]).grid(row=0, column=0, sticky="w", padx=10, pady=6)
list_top_prod=tk.Listbox(ft, font=("Consolas", 9), bd=0, highlightthickness=0, height=12)
list_top_prod.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

fb=tk.Frame(frame_right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
fb.grid(row=1, column=0, sticky="nsew", pady=(5,0))
fb.grid_rowconfigure(1, weight=1); fb.grid_columnconfigure(0, weight=1)
tk.Label(fb, text="⚠️  Alertes Stock Faible / Ruptures", font=("Segoe UI", 10, "bold"), bg=CARD, fg=VIVID["rose"]).grid(row=0, column=0, sticky="w", padx=10, pady=6)
list_top_cli=tk.Listbox(fb, font=("Consolas", 9), bd=0, highlightthickness=0, height=12)
list_top_cli.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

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
    global rapport_data, capital_data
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
        cur.execute("SELECT IFNULL(SUM(stock*prix_achat),0), IFNULL(SUM(stock*prix_vente),0) FROM produits")
        achat_stock, vente_stock=cur.fetchone(); benef_futur=vente_stock-achat_stock
        capital_data={"achat":achat_stock,"vente":vente_stock,"benef":benef_futur}
        lblStockAchat.config(text=f"{fmt(achat_stock)} FBu")
        lblStockVente.config(text=f"Revente: {fmt(vente_stock)} FBu")
        lblStockBenef.config(text=f"Bénéf futur: {fmt(benef_futur)} FBu  ({(benef_futur/achat_stock*100) if achat_stock else 0:.0f}%)")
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
        for nom,ben in cur.fetchall(): list_top_prod.insert(tk.END, f"{nom[:24]:24} │ {fmt(ben):>10} FBu")
        cur.execute("SELECT nom, stock, stock_min FROM produits WHERE stock <= stock_min ORDER BY stock LIMIT 10")
        rows=cur.fetchall()
        if not rows: list_top_cli.insert(tk.END, "✅ Aucune rupture - Stock OK")
        else:
            for nom,stock,mini in rows: list_top_cli.insert(tk.END, f"⚠️  {nom[:20]:20} │ {stock:>3}/{mini:<3} RUPTURE")
    except Exception as e: messagebox.showerror("Erreur", str(e))

def export_excel_pro():
    if not EXCEL_OK: messagebox.showerror("Lib","pip install openpyxl"); return
    if not rapport_data: messagebox.showwarning("Vide","Génère d'abord"); return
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
    for row in rapport_data:
        ws.append([row[0],row[1],row[2],row[3],row[4]])
    wb.save(path); messagebox.showinfo("OK", f"Excel PRO enregistré:\n{path}")

def export_pdf_pro():
    if not PDF_OK: messagebox.showerror("Lib","pip install reportlab"); return
    if not rapport_data: messagebox.showwarning("Vide","Génère d'abord"); return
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
    resume_data=[["CA Ventes","Achats","Bénéf Net","Capital Investi","Revente / Benef futur"],
                 [lblVentes.cget("text"),lblAchats.cget("text"),lblBenef.cget("text"),lblStockAchat.cget("text"), f"{fmt(capital_data['vente'])} / {fmt(capital_data['benef'])}"]]
    t=Table(resume_data, colWidths=[3.2*cm]*5)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor("#0F172A")),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('GRID',(0,0),(-1,-1),0.5,colors.HexColor("#E2E8F0")),('BOTTOMPADDING',(0,0),(-1,-1),8),]))
    story.append(t); story.append(Spacer(1,0.8*cm))
    detail=[["Période","Ventes","Achats","Bénéfice","Fact"]]
    for r in rapport_data: detail.append([r[0],fmt(r[1]),fmt(r[2]),fmt(r[3]),str(r[4])])
    t2=Table(detail, colWidths=[3.2*cm,3*cm,3*cm,3*cm,2*cm])
    t2.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor("#2563EB")),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('GRID',(0,0),(-1,-1),0.5,colors.HexColor("#E2E8F0")),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor("#F8FAFC")]),]))
    story.append(t2); doc.build(story); messagebox.showinfo("OK", f"PDF PRO enregistré:\n{path}")

btn_frame=tk.Frame(fenetre, bg=BG)
btn_frame.pack(fill="x", padx=20, pady=12)
tk.Button(btn_frame, text="↻  Générer Rapport", bg=VIVID["slate"], fg="white", font=("Segoe UI",10,"bold"), bd=0, padx=22, pady=11, cursor="hand2", command=generer_rapport).pack(side="left", padx=5)
tk.Button(btn_frame, text="📊 Export Excel PRO", bg=VIVID["emerald"], fg="white", font=("Segoe UI",10,"bold"), bd=0, padx=18, pady=11, cursor="hand2", command=export_excel_pro).pack(side="left", padx=5)
tk.Button(btn_frame, text="📄 Export PDF PRO", bg=VIVID["rose"], fg="white", font=("Segoe UI",10,"bold"), bd=0, padx=18, pady=11, cursor="hand2", command=export_pdf_pro).pack(side="left", padx=5)
tk.Button(btn_frame, text="📁 Ouvrir dossier rapports", bg="white", fg=TEXT_MAIN, font=("Segoe UI",9,"bold"), bd=1, padx=14, pady=11, cursor="hand2", command=lambda: os.startfile(RAPPORTS_DIR) if os.path.exists(RAPPORTS_DIR) else messagebox.showinfo("Dossier", RAPPORTS_DIR)).pack(side="right", padx=5)

comboVue.bind("<<ComboboxSelected>>", lambda e: generer_rapport())
set_dates()
generer_rapport()
fenetre.mainloop()
