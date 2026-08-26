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

def lancer_benefices(parent=None):

    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Gestion des Bénéfices")
    fenetre.geometry("1400x900")
    fenetre.configure(bg="#EEF2F7")
    if not parent:
        fenetre.state('zoomed')

    def on_closing():
        conn.close()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    tk.Label(fenetre, text="ANALYSE DES BÉNÉFICES", font=("Segoe UI", 18, "bold"), bg="#0F2C4D", fg="white", pady=16).pack(fill="x")

    top_frame = tk.Frame(fenetre, bg="#EEF2F7")
    top_frame.pack(fill="x", padx=20, pady=15)

    def carte(parent_frame, titre, couleur):
        card = tk.Frame(parent_frame, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        tk.Frame(card, bg=couleur, height=4).pack(fill="x", side="top")
        inner = tk.Frame(card, bg="white")
        inner.pack(fill="both", padx=18, pady=14)
        tk.Label(inner, text=titre.upper(), font=("Segoe UI", 9, "bold"), bg="white", fg="#94A3B8").pack(anchor="w")
        lbl_val = tk.Label(inner, text="0 FBu", font=("Segoe UI", 20, "bold"), bg="white", fg="#0F172A")
        lbl_val.pack(anchor="w", pady=(8,2))
        lbl_sub = tk.Label(inner, text="", font=("Segoe UI", 9), bg="white", fg="#64748B")
        lbl_sub.pack(anchor="w")
        return card, lbl_val, lbl_sub

    c1, lblTotalBenef, subTotal = carte(top_frame, "Bénéfice Total", "#10B981")
    c1.pack(side="left", fill="both", expand=True, padx=(0,10))
    c2, lblBenefJour, subJour = carte(top_frame, "Bénéfice Aujourd'hui", "#3B82F6")
    c2.pack(side="left", fill="both", expand=True, padx=10)
    c3, lblBenefMois, subMois = carte(top_frame, "Bénéfice du Mois", "#8B5CF6")
    c3.pack(side="left", fill="both", expand=True, padx=10)
    c4, lblMarge, subMarge = carte(top_frame, "Marge Moyenne", "#F59E0B")
    c4.pack(side="left", fill="both", expand=True, padx=(10,0))

    def parse_date(s):
        if not s: return None
        s = str(s).strip()
        for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
            try: return datetime.strptime(s[:10], fmt)
            except: pass
        return None

    def ouvrir_calendrier(entry_cible):
        top_cal = tk.Toplevel(fenetre)
        top_cal.title("Calendrier")
        top_cal.geometry("320x350")
        top_cal.configure(bg="white")
        top_cal.grab_set()
        top_cal.transient(fenetre)
        now = datetime.now()
        annee, mois = now.year, now.month
        frame_ctrl = tk.Frame(top_cal, bg="white")
        frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white")
        lbl_mois.pack(side="left")
        frame_cal = tk.Frame(top_cal, bg="white")
        frame_cal.pack(padx=10, pady=10)

        def dessiner(y, m):
            for w in frame_cal.winfo_children(): w.destroy()
            lbl_mois.config(text=f"{calendar.month_name[m]} {y}")
            for i, j in enumerate(["Lu","Ma","Me","Je","Ve","Sa","Di"]):
                tk.Label(frame_cal, text=j, font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B", width=4).grid(row=0, column=i)
            for r, sem in enumerate(calendar.monthcalendar(y, m), 1):
                for c, jour in enumerate(sem):
                    if jour == 0:
                        tk.Label(frame_cal, text="", bg="white", width=4).grid(row=r, column=c)
                    else:
                        b = tk.Button(frame_cal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI",9),
                                      command=lambda j=jour, yy=y, mm=m: choisir(yy,mm,j))
                        if y==now.year and m==now.month and jour==now.day:
                            b.config(bg="#0F2C4D", fg="white")
                        b.grid(row=r, column=c, padx=1, pady=1)

        def choisir(y,m,d):
            entry_cible.delete(0, tk.END)
            entry_cible.insert(0, f"{d:02d}-{m:02d}-{y}")
            top_cal.destroy()
            appliquer_filtres()

        def prec():
            nonlocal annee, mois
            mois-=1
            if mois<1: mois=12; annee-=1
            dessiner(annee, mois)
        def suiv():
            nonlocal annee, mois
            mois+=1
            if mois>12: mois=1; annee+=1
            dessiner(annee, mois)

        tk.Button(frame_ctrl, text="<", bd=0, bg="#EEF2F7", command=prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg="#EEF2F7", command=suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg="#10B981", fg="white", bd=0, font=("Segoe UI",8,"bold"),
                  command=lambda: choisir(now.year, now.month, now.day)).pack(side="right")
        dessiner(annee, mois)

    filtre_frame = tk.Frame(fenetre, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
    filtre_frame.pack(fill="x", padx=20, pady=(0,10))

    tk.Label(filtre_frame, text="Du", bg="white", font=("Segoe UI",9,"bold")).pack(side="left", padx=(15,2))
    txtDateDebut = tk.Entry(filtre_frame, width=12, font=("Segoe UI",10,"bold"), bg="#F8FAFC", justify="center")
    txtDateDebut.pack(side="left", padx=2)
    txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
    tk.Button(filtre_frame, text="📅", bg="#0F2C4D", fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtDateDebut)).pack(side="left", padx=2)

    tk.Label(filtre_frame, text="Au", bg="white", font=("Segoe UI",9,"bold")).pack(side="left", padx=(10,2))
    txtDateFin = tk.Entry(filtre_frame, width=12, font=("Segoe UI",10,"bold"), bg="#F8FAFC", justify="center")
    txtDateFin.pack(side="left", padx=2)
    txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
    tk.Button(filtre_frame, text="📅", bg="#0F2C4D", fg="white", bd=0, cursor="hand2", command=lambda: ouvrir_calendrier(txtDateFin)).pack(side="left", padx=2)

    tk.Label(filtre_frame, text="Produit", bg="white").pack(side="left", padx=(15,2))
    txtRecherche = tk.Entry(filtre_frame, width=25, font=("Segoe UI",10))
    txtRecherche.pack(side="left", padx=5)

    tk.Button(filtre_frame, text="Tout", bg="#EEF2F7", font=("Segoe UI", 9), bd=0, padx=12, pady=6, cursor="hand2", command=lambda: reset_filtres()).pack(side="left", padx=10)
    tk.Button(filtre_frame, text="Aujourd'hui", bg="#EEF2F7", font=("Segoe UI", 9), bd=0, padx=12, pady=6, cursor="hand2", command=lambda: filtre_aujourdhui()).pack(side="left", padx=5)
    tk.Button(filtre_frame, text="Recalculer", bg="#10B981", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=14, pady=6, cursor="hand2", command=lambda: recalculer_benefices()).pack(side="right", padx=15)

    table_frame = tk.Frame(fenetre, bg="white")
    table_frame.pack(fill="both", expand=True, padx=20, pady=10)

    colonnes = ("ID", "Date", "N° Facture", "Produit", "Qté", "Achat", "Vente", "Bénéfice U.", "Bénéfice Total")
    table = ttk.Treeview(table_frame, columns=colonnes, show="headings", height=18)
    style = ttk.Style()
    style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    for c in colonnes:
        table.heading(c, text=c, command=lambda col=c: trier_colonne(col, False))

    table.column("ID", width=60, anchor="center")
    table.column("Date", width=110, anchor="center")
    table.column("N° Facture", width=150, anchor="w")
    table.column("Produit", width=250, anchor="w")
    table.column("Qté", width=60, anchor="center")
    table.column("Achat", width=100, anchor="e")
    table.column("Vente", width=100, anchor="e")
    table.column("Bénéfice U.", width=110, anchor="e")
    table.column("Bénéfice Total", width=130, anchor="e")

    scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=table.xview)
    table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
    table.grid(row=0, column=0, sticky="nsew")
    scroll_y.grid(row=0, column=1, sticky="ns")
    scroll_x.grid(row=1, column=0, sticky="ew")
    table_frame.grid_rowconfigure(0, weight=1)
    table_frame.grid_columnconfigure(0, weight=1)

    all_rows = []

    def format_money(val):
        try: return f"{float(val):,.0f}"
        except: return "0"

    def charger_toutes_donnees():
        nonlocal all_rows
        cur.execute("""
            SELECT b.id, b.date_calcul, v.numero_facture, p.nom, b.quantite,
                   b.prix_achat, b.prix_vente, (b.prix_vente - b.prix_achat), b.benefice
            FROM benefices b
            LEFT JOIN ventes v ON b.vente_id = v.id
            LEFT JOIN produits p ON b.produit_id = p.id
            ORDER BY b.id DESC
        """)
        all_rows = cur.fetchall()

    def appliquer_filtres():
        table.delete(*table.get_children())
        d_debut = parse_date(txtDateDebut.get().strip())
        d_fin = parse_date(txtDateFin.get().strip())
        recherche = txtRecherche.get().strip().lower()

        filtrées = []
        for r in all_rows:
            dt = parse_date(str(r[1]))
            if d_debut and d_fin and dt:
                if not (d_debut.replace(hour=0,minute=0,second=0) <= dt <= d_fin.replace(hour=23,minute=59,second=59)):
                    continue
            if recherche and recherche not in str(r[3]).lower():
                continue
            filtrées.append(r)

        total = 0
        for r in filtrées:
            table.insert("", tk.END, values=(
                r[0], r[1], r[2], r[3], f"{float(r[4] or 0):g}",
                format_money(r[5]),
                format_money(r[6]),
                format_money(r[7]),
                format_money(r[8])
            ))
            total += r[8] if r[8] else 0

        lblTotalBenef.config(text=f"{format_money(total)} FBu")
        subTotal.config(text=f"{len(filtrées)} lignes filtrées")
        charger_resume_global()

    def charger_resume_global():
        try:
            today_str = datetime.now().strftime("%d-%m-%Y")
            today_dt = parse_date(today_str)
            cur.execute("SELECT date_calcul, benefice FROM benefices")
            rows = cur.fetchall()
            total_jour = 0
            total_mois = 0
            total = 0
            for ds, ben in rows:
                dt = parse_date(str(ds))
                b = float(ben or 0)
                total += b
                if dt and today_dt and dt.date() == today_dt.date():
                    total_jour += b
                if dt and today_dt and dt.month == today_dt.month and dt.year == today_dt.year:
                    total_mois += b
            cur.execute("SELECT AVG(prix_vente - prix_achat) FROM benefices")
            marge = cur.fetchone()[0] or 0

            lblBenefJour.config(text=f"{format_money(total_jour)} FBu")
            subJour.config(text=f"{today_str}")
            lblBenefMois.config(text=f"{format_money(total_mois)} FBu")
            subMois.config(text=f"Mois {datetime.now().strftime('%m/%Y')}")
            lblMarge.config(text=f"{format_money(marge)} FBu")
            subMarge.config(text="Moyenne / produit")
        except Exception as e:
            print("Erreur resume:", e)

    def reset_filtres():
        txtDateDebut.delete(0, tk.END)
        txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        txtDateFin.delete(0, tk.END)
        txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        txtRecherche.delete(0, tk.END)
        appliquer_filtres()

    def filtre_aujourdhui():
        today = datetime.now().strftime("%d-%m-%Y")
        txtDateDebut.delete(0, tk.END); txtDateDebut.insert(0, today)
        txtDateFin.delete(0, tk.END); txtDateFin.insert(0, today)
        appliquer_filtres()

    def trier_colonne(col, reverse):
        data = [(table.set(k, col), k) for k in table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ','') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)
        for idx, (val, k) in enumerate(data):
            table.move(k, '', idx)
        table.heading(col, command=lambda: trier_colonne(col, not reverse))

    def recalculer_benefices():
        if not messagebox.askyesno("Recalculer", "Vider et recréer tous les bénéfices depuis detail_vente?", parent=fenetre):
            return
        try:
            cur.execute("DELETE FROM benefices")
            cur.execute("""
                INSERT INTO benefices (vente_id, produit_id, prix_achat, prix_vente, quantite, benefice, date_calcul)
                SELECT dv.vente_id, dv.produit_id, dv.prix_achat, dv.prix_vente, dv.quantite, dv.benefice_total, v.date_vente
                FROM detail_vente dv JOIN ventes v ON dv.vente_id = v.id
            """)
            conn.commit()
            messagebox.showinfo("Succès", "Bénéfices recalculés", parent=fenetre)
            charger_toutes_donnees()
            appliquer_filtres()
        except Exception as e:
            conn.rollback()
            messagebox.showerror("Erreur", f"{e}", parent=fenetre)

    txtRecherche.bind("<KeyRelease>", lambda e: appliquer_filtres())

    charger_toutes_donnees()
    appliquer_filtres()

    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_benefices()