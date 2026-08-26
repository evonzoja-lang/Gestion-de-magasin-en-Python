import sys, os, shutil, sqlite3, calendar
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox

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

def lancer_detail_ventes(parent=None):

    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for t in ["produits","detail_vente","ventes","benefices"]:
        try: cur.execute(f"SELECT unite FROM {t} LIMIT 1")
        except:
            try: cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'"); conn.commit()
            except: pass

    BG = "#F8FAFC"
    CARD = "#FFFFFF"
    BORDER = "#E2E8F0"
    TEXT_MAIN = "#0F172A"
    TEXT_SOFT = "#64748B"
    VIVID = {"blue":"#2563EB","emerald":"#059669","amber":"#D97706","violet":"#7C3AED","rose":"#E11D48"}

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Détail des Ventes")
    fenetre.geometry("1500x900")
    fenetre.configure(bg=BG)
    if not parent:
        fenetre.state('zoomed')

    def on_close():
        try: conn.close()
        except: pass
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_close)

    tk.Label(fenetre, text="JOURNAL DÉTAILLÉ DES VENTES", font=("Segoe UI", 16, "bold"), bg="#0F172A", fg="white", pady=14).pack(fill="x")

    top = tk.Frame(fenetre, bg=BG)
    top.pack(fill="x", padx=20, pady=12)

    def carte(title, color):
        w = tk.Frame(top, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        w.pack(side="left", fill="both", expand=True, padx=6)
        tk.Frame(w, bg=color, height=4).pack(fill="x", side="top")
        inner = tk.Frame(w, bg=CARD)
        inner.pack(fill="both", padx=16, pady=12)
        tk.Label(inner, text=str(title).upper(), font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w")
        big = tk.Label(inner, text="0", font=("Segoe UI", 20, "bold"), bg=CARD, fg=TEXT_MAIN)
        big.pack(anchor="w", pady=(6,0))
        small = tk.Label(inner, text="", font=("Segoe UI", 9), bg=CARD, fg=TEXT_SOFT)
        small.pack(anchor="w")
        return big, small

    lblVendu, subVendu = carte("Total Vendu", VIVID["violet"])
    lblBenef, subBenef = carte("Bénéfice Total", VIVID["emerald"])
    lblQte, subQte = carte("Qté Vendue", VIVID["blue"])

    def parse_date(s):
        if not s: return None
        s = str(s).strip()
        for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
            try: return datetime.strptime(s[:10], fmt)
            except: pass
        return None

    def ouvrir_calendrier(entry_cible):
        top_cal = tk.Toplevel(fenetre)
        top_cal.title("Calendrier"); top_cal.geometry("320x350"); top_cal.configure(bg="white"); top_cal.grab_set(); top_cal.transient(fenetre)
        now = datetime.now(); annee, mois = now.year, now.month
        frame_ctrl = tk.Frame(top_cal, bg="white"); frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white"); lbl_mois.pack(side="left")
        frame_cal = tk.Frame(top_cal, bg="white"); frame_cal.pack(padx=10, pady=10)
        def dessiner(y, m):
            for w in frame_cal.winfo_children(): w.destroy()
            lbl_mois.config(text=f"{calendar.month_name[m]} {y}")
            for i, j in enumerate(["Lu","Ma","Me","Je","Ve","Sa","Di"]):
                tk.Label(frame_cal, text=j, font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B", width=4).grid(row=0, column=i)
            for r, sem in enumerate(calendar.monthcalendar(y, m), 1):
                for c, jour in enumerate(sem):
                    if jour == 0: tk.Label(frame_cal, text="", bg="white", width=4).grid(row=r, column=c)
                    else:
                        b = tk.Button(frame_cal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI",9), command=lambda j=jour, yy=y, mm=m: choisir(yy,mm,j))
                        if y==now.year and m==now.month and jour==now.day: b.config(bg="#0F2C4D", fg="white")
                        b.grid(row=r, column=c, padx=1, pady=1)
        def choisir(y,m,d):
            entry_cible.delete(0, tk.END); entry_cible.insert(0, f"{d:02d}-{m:02d}-{y}"); top_cal.destroy(); appliquer_filtres()
        def prec():
            nonlocal annee, mois; mois-=1
            if mois<1: mois=12; annee-=1
            dessiner(annee, mois)
        def suiv():
            nonlocal annee, mois; mois+=1
            if mois>12: mois=1; annee+=1
            dessiner(annee, mois)
        tk.Button(frame_ctrl, text="<", bd=0, bg="#EEF2F7", command=prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg="#EEF2F7", command=suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg="#10B981", fg="white", bd=0, font=("Segoe UI",8,"bold"), command=lambda: choisir(now.year, now.month, now.day)).pack(side="right")
        dessiner(annee, mois)

    filtre = tk.Frame(fenetre, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    filtre.pack(fill="x", padx=20, pady=(0,10))

    tk.Label(filtre, text="Du", bg=CARD, font=("Segoe UI",9,"bold")).pack(side="left", padx=(12,2))
    txtDebut = tk.Entry(filtre, width=12, font=("Segoe UI",10,"bold"), bg="#F8FAFC", justify="center")
    txtDebut.pack(side="left", padx=2)
    txtDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
    tk.Button(filtre, text="📅", bg="#0F2C4D", fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtDebut)).pack(side="left", padx=2)

    tk.Label(filtre, text="Au", bg=CARD, font=("Segoe UI",9,"bold")).pack(side="left", padx=(8,2))
    txtFin = tk.Entry(filtre, width=12, font=("Segoe UI",10,"bold"), bg="#F8FAFC", justify="center")
    txtFin.pack(side="left", padx=2)
    txtFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
    tk.Button(filtre, text="📅", bg="#0F2C4D", fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtFin)).pack(side="left", padx=2)

    tk.Label(filtre, text="Produit", bg=CARD).pack(side="left", padx=(12,2))
    txtProd = tk.Entry(filtre, width=20, font=("Segoe UI",10))
    txtProd.pack(side="left", padx=5)

    tk.Label(filtre, text="Facture / Client", bg=CARD).pack(side="left", padx=(8,2))
    txtFact = tk.Entry(filtre, width=22, font=("Segoe UI",10))
    txtFact.pack(side="left", padx=5)

    tk.Button(filtre, text="Tout", bg="#EEF2F7", bd=0, padx=12, pady=6, cursor="hand2", command=lambda: reset_filtres()).pack(side="left", padx=10)
    tk.Button(filtre, text="🗑 Supprimer", bg="#FFF1F2", fg=VIVID["rose"], font=("Segoe UI",9,"bold"), bd=0, padx=12, pady=6, cursor="hand2", command=lambda: supprimer()).pack(side="right", padx=12)

    table_frame = tk.Frame(fenetre, bg=CARD)
    table_frame.pack(fill="both", expand=True, padx=20, pady=10)

    cols = ("ID", "Date", "Facture", "Produit", "Qté", "Unité", "Achat", "Vente", "Total", "Ben/U", "Ben Total")
    table = ttk.Treeview(table_frame, columns=cols, show="headings", height=20)
    style = ttk.Style()
    style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
    for c in cols:
        table.heading(c, text=str(c), command=lambda col=c: trier_colonne(col, False))
    table.column("ID", width=45, anchor="center")
    table.column("Date", width=90, anchor="center")
    table.column("Facture", width=130, anchor="w")
    table.column("Produit", width=200, anchor="w")
    table.column("Qté", width=65, anchor="center")
    table.column("Unité", width=55, anchor="center")
    table.column("Achat", width=75, anchor="e")
    table.column("Vente", width=75, anchor="e")
    table.column("Total", width=95, anchor="e")
    table.column("Ben/U", width=80, anchor="e")
    table.column("Ben Total", width=95, anchor="e")

    scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=table.xview)
    table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
    table.grid(row=0, column=0, sticky="nsew")
    scroll_y.grid(row=0, column=1, sticky="ns")
    scroll_x.grid(row=1, column=0, sticky="ew")
    table_frame.grid_rowconfigure(0, weight=1)
    table_frame.grid_columnconfigure(0, weight=1)

    all_rows = []

    def fmt_money(v):
        try: return f"{float(v or 0):,.0f}"
        except: return "0"

    def charger_toutes_donnees():
        nonlocal all_rows
        try:
            cur.execute("""
                SELECT dv.id, v.date_vente, v.numero_facture, p.nom, dv.quantite, COALESCE(dv.unite, p.unite, 'pièce'),
                       dv.prix_achat, dv.prix_vente, dv.total,
                       dv.benefice_unitaire, dv.benefice_total
                FROM detail_vente dv
                JOIN ventes v ON dv.vente_id=v.id
                JOIN produits p ON dv.produit_id=p.id
                ORDER BY v.id DESC
            """)
        except:
            cur.execute("""
                SELECT dv.id, v.date_vente, v.numero_facture, p.nom, dv.quantite, 'pièce',
                       dv.prix_achat, dv.prix_vente, dv.total,
                       dv.benefice_unitaire, dv.benefice_total
                FROM detail_vente dv
                JOIN ventes v ON dv.vente_id=v.id
                JOIN produits p ON dv.produit_id=p.id
                ORDER BY v.id DESC
            """)
        all_rows = cur.fetchall()

    def appliquer_filtres():
        table.delete(*table.get_children())
        d_debut = parse_date(txtDebut.get().strip())
        d_fin = parse_date(txtFin.get().strip())
        prod_f = txtProd.get().strip().lower()
        fact_f = txtFact.get().strip().lower()
        filtrées = []
        for r in all_rows:
            dt = parse_date(str(r[1]))
            if d_debut and d_fin and dt:
                if not (d_debut.replace(hour=0,minute=0,second=0) <= dt <= d_fin.replace(hour=23,minute=59,second=59)):
                    continue
            if prod_f and prod_f not in str(r[3]).lower() and prod_f not in str(r[5]).lower():
                continue
            if fact_f and fact_f not in str(r[2]).lower():
                continue
            filtrées.append(r)

        tot_vendu=0.0; tot_ben=0.0; tot_qte=0.0
        for r in filtrées:
            id_, date_, fact_, nom, qte, unite, pa, pv, tot, ben_u, ben_t = r
            qte_f = float(qte or 0)
            pa_f = float(pa or 0); pv_f = float(pv or 0); tot_f = float(tot or 0); ben_t_f = float(ben_t or 0); ben_u_f = float(ben_u or 0)
            table.insert("", tk.END, values=(
                str(id_), str(date_), str(fact_), str(nom), f"{qte_f:g}", str(unite),
                fmt_money(pa_f), fmt_money(pv_f), fmt_money(tot_f),
                fmt_money(ben_u_f), fmt_money(ben_t_f)
            ))
            tot_vendu += tot_f; tot_ben += ben_t_f; tot_qte += qte_f

        lblVendu.config(text=f"{fmt_money(tot_vendu)} FBu")
        subVendu.config(text=f"{len(filtrées)} lignes")
        lblBenef.config(text=f"{fmt_money(tot_ben)} FBu")
        subBenef.config(text="Bénéfice net")
        lblQte.config(text=f"{tot_qte:g}")
        subQte.config(text="kg/l/pc")

    def reset_filtres():
        txtDebut.delete(0, tk.END); txtDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        txtFin.delete(0, tk.END); txtFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        txtProd.delete(0, tk.END); txtFact.delete(0, tk.END); appliquer_filtres()

    def trier_colonne(col, reverse):
        data = [(table.set(k, col), k) for k in table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ','').replace('%','') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)
        for idx, (val, k) in enumerate(data):
            table.move(k, '', idx)
        table.heading(col, command=lambda: trier_colonne(col, not reverse))

    def supprimer():
        if not table.selection(): return
        vals = table.item(table.selection()[0])["values"]
        id_detail = int(vals[0])
        if not messagebox.askyesno("Confirmer", f"Supprimer {vals[3]} {vals[4]} {vals[5]}?\nStock rendu.", parent=fenetre):
            return
        try:
            cur.execute("SELECT produit_id, quantite, vente_id FROM detail_vente WHERE id=?", (id_detail,))
            prod_id, qte, vente_id = cur.fetchone()
            cur.execute("UPDATE produits SET stock=stock+? WHERE id=?", (float(qte), int(prod_id)))
            cur.execute("DELETE FROM detail_vente WHERE id=?", (id_detail,))
            cur.execute("SELECT COALESCE(SUM(total),0) FROM detail_vente WHERE vente_id=?", (int(vente_id),))
            new_mont = cur.fetchone()[0]
            cur.execute("UPDATE ventes SET montant=? WHERE id=?", (float(new_mont), int(vente_id)))
            cur.execute("DELETE FROM benefices WHERE vente_id=?", (int(vente_id),))
            if float(new_mont) > 0:
                cur.execute("""
                    INSERT INTO benefices (vente_id, produit_id, prix_achat, prix_vente, quantite, benefice, date_calcul, unite)
                    SELECT vente_id, produit_id, prix_achat, prix_vente, quantite, benefice_total,?, unite
                    FROM detail_vente WHERE vente_id=?
                """, (str(vals[1]), int(vente_id)))
            conn.commit()
            charger_toutes_donnees()
            appliquer_filtres()
            messagebox.showinfo("Succès", "Ligne supprimée, stock rendu", parent=fenetre)
        except Exception as e:
            conn.rollback()
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    txtProd.bind("<KeyRelease>", lambda e: appliquer_filtres())
    txtFact.bind("<KeyRelease>", lambda e: appliquer_filtres())

    charger_toutes_donnees()
    appliquer_filtres()
    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_detail_ventes()