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

def lancer_detail_achats(parent=None):

    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Colonnes unite
    for t in ["produits","achats","detail_achat"]:
        try: cur.execute(f"SELECT unite FROM {t} LIMIT 1")
        except:
            try: cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'"); conn.commit()
            except: pass

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Détail des Achats - PRO + Unités")
    fenetre.geometry("1480x900")
    fenetre.configure(bg="#EEF2F7")
    if not parent:
        fenetre.state('zoomed')

    def on_closing():
        conn.close(); fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    tk.Label(fenetre, text="JOURNAL DÉTAILLÉ DES ACHATS", font=("Segoe UI", 16, "bold"), bg="#0F2C4D", fg="white", pady=14).pack(fill="x")

    top_frame = tk.Frame(fenetre, bg="#EEF2F7")
    top_frame.pack(fill="x", padx=20, pady=12)

    def carte(parent, titre, couleur):
        card = tk.Frame(parent, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        tk.Frame(card, bg=couleur, height=4).pack(fill="x", side="top")
        inner = tk.Frame(card, bg="white"); inner.pack(fill="both", padx=16, pady=12)
        tk.Label(inner, text=titre.upper(), font=("Segoe UI", 9, "bold"), bg="white", fg="#94A3B8").pack(anchor="w")
        lbl = tk.Label(inner, text="0", font=("Segoe UI", 20, "bold"), bg="white", fg="#0F172A"); lbl.pack(anchor="w", pady=(6,0))
        sub = tk.Label(inner, text="", font=("Segoe UI", 9), bg="white", fg="#64748B"); sub.pack(anchor="w")
        return card, lbl, sub

    c1, lblTotalInvest, subInvest = carte(top_frame, "Total Investi", "#EF4444")
    c1.pack(side="left", fill="both", expand=True, padx=(0,8))
    c2, lblNbLignes, subLignes = carte(top_frame, "Lignes d'Achat", "#3B82F6")
    c2.pack(side="left", fill="both", expand=True, padx=8)
    c3, lblQteTotale, subQte = carte(top_frame, "Qté Achetée", "#10B981")
    c3.pack(side="left", fill="both", expand=True, padx=8)
    c4, lblPrixMoyen, subMoyen = carte(top_frame, "Prix Moyen", "#F59E0B")
    c4.pack(side="left", fill="both", expand=True, padx=(8,0))

    def parse_date(s):
        if not s: return None
        s = str(s).strip()
        for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
            try: return datetime.strptime(s[:10], fmt)
            except: pass
        return None

    def ouvrir_calendrier(entry_cible):
        top = tk.Toplevel(fenetre); top.title("Calendrier"); top.geometry("320x350"); top.configure(bg="white"); top.grab_set(); top.transient(fenetre)
        now = datetime.now(); annee, mois = now.year, now.month
        frame_ctrl = tk.Frame(top, bg="white"); frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white"); lbl_mois.pack(side="left")
        frame_cal = tk.Frame(top, bg="white"); frame_cal.pack(padx=10, pady=10)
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
            entry_cible.delete(0, tk.END); entry_cible.insert(0, f"{d:02d}-{m:02d}-{y}"); top.destroy(); appliquer_filtres()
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
    txtRechercheProduit = tk.Entry(filtre_frame, width=22, font=("Segoe UI",10))
    txtRechercheProduit.pack(side="left", padx=5)

    tk.Label(filtre_frame, text="Fournisseur", bg="white").pack(side="left", padx=5)
    comboFournisseur = ttk.Combobox(filtre_frame, width=18, state="readonly")
    comboFournisseur.pack(side="left", padx=5)

    tk.Button(filtre_frame, text="Tout", bg="#EEF2F7", bd=0, padx=12, pady=6, cursor="hand2", command=lambda: reset_filtres()).pack(side="left", padx=10)
    tk.Button(filtre_frame, text="🗑 Supprimer Ligne", bg="#FFF1F2", fg="#E11D48", font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=6, cursor="hand2", command=lambda: supprimer_ligne()).pack(side="right", padx=15)

    table_frame = tk.Frame(fenetre, bg="white")
    table_frame.pack(fill="both", expand=True, padx=20, pady=10)

    colonnes = ("ID", "Date Achat", "ID Achat", "Fournisseur", "Produit", "Qté", "Unité", "Prix Achat", "Total", "Stock Actuel")
    table = ttk.Treeview(table_frame, columns=colonnes, show="headings", height=20)
    style = ttk.Style()
    style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
    for c in colonnes:
        table.heading(c, text=c, command=lambda col=c: trier_colonne(col, False))
    table.column("ID", width=50, anchor="center")
    table.column("Date Achat", width=100, anchor="center")
    table.column("ID Achat", width=70, anchor="center")
    table.column("Fournisseur", width=160, anchor="w")
    table.column("Produit", width=240, anchor="w")
    table.column("Qté", width=70, anchor="center")
    table.column("Unité", width=60, anchor="center")
    table.column("Prix Achat", width=100, anchor="e")
    table.column("Total", width=110, anchor="e")
    table.column("Stock Actuel", width=110, anchor="center")

    scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=table.xview)
    table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
    table.grid(row=0, column=0, sticky="nsew")
    scroll_y.grid(row=0, column=1, sticky="ns")
    scroll_x.grid(row=1, column=0, sticky="ew")
    table_frame.grid_rowconfigure(0, weight=1)
    table_frame.grid_columnconfigure(0, weight=1)

    all_rows = []

    def format_money(v):
        try: return f"{float(v):,.0f}"
        except: return "0"

    def charger_fournisseurs():
        cur.execute("SELECT nom FROM fournisseurs ORDER BY nom")
        comboFournisseur["values"] = [""] + [r[0] for r in cur.fetchall()]

    def charger_toutes_donnees():
        nonlocal all_rows
        # SEULEMENT detail_achat - avec LEFT JOIN pour ne rien perdre
        try:
            cur.execute("""
                SELECT da.id, a.date_achat, a.id, COALESCE(f.nom,'-'), p.nom, da.quantite, COALESCE(da.unite, p.unite, 'pièce'), da.prix, da.total, p.stock
                FROM detail_achat da
                LEFT JOIN achats a ON da.achat_id = a.id
                LEFT JOIN produits p ON da.produit_id = p.id
                LEFT JOIN fournisseurs f ON a.fournisseur = f.id
                ORDER BY a.id DESC, da.id DESC
            """)
            all_rows = cur.fetchall()
            print(f"DEBUG: {len(all_rows)} lignes trouvées dans detail_achat")
        except Exception as e:
            messagebox.showerror("Erreur SQL", str(e), parent=fenetre)
            all_rows = []

    def appliquer_filtres():
        table.delete(*table.get_children())
        if not all_rows:
            charger_toutes_donnees()

        d_debut = parse_date(txtDateDebut.get().strip())
        d_fin = parse_date(txtDateFin.get().strip())
        prod_filtre = txtRechercheProduit.get().strip().lower()
        four_filtre = comboFournisseur.get().strip().lower()

        filtrées = []
        for r in all_rows:
            id_det, date_str, id_achat, four_nom, prod_nom, qte, unite, prix, total, stock = r
            # filtre date - seulement si date valide
            if d_debut and d_fin:
                dt = parse_date(str(date_str))
                if dt:
                    if not (d_debut.replace(hour=0, minute=0, second=0) <= dt <= d_fin.replace(hour=23, minute=59, second=59)):
                        continue
            if prod_filtre and prod_filtre not in str(prod_nom).lower() and prod_filtre not in str(unite).lower():
                continue
            if four_filtre and four_filtre!= str(four_nom).lower():
                continue
            filtrées.append(r)

        total_invest = 0
        total_qte = 0
        for r in filtrées:
            qte_float = float(r[5] or 0)
            qte_str = f"{qte_float:g}"
            stock_float = float(r[9] or 0)
            stock_str = f"{stock_float:g} {r[6]}"
            table.insert("", tk.END, values=(
                r[0], r[1], r[2], r[3], r[4],
                qte_str,
                r[6],
                format_money(r[7]),
                format_money(r[8]),
                stock_str
            ))
            total_invest += float(r[8] or 0)
            total_qte += qte_float

        lblTotalInvest.config(text=f"{format_money(total_invest)} FBu")
        subInvest.config(text=f"{len(filtrées)} lignes")
        lblNbLignes.config(text=str(len(filtrées)))
        subLignes.config(text="Filtrées" if len(filtrées)!=len(all_rows) else "Total")
        lblQteTotale.config(text=f"{total_qte:g}")
        subQte.config(text="unités")
        moy = (total_invest / total_qte) if total_qte > 0 else 0
        lblPrixMoyen.config(text=f"{format_money(moy)} FBu")
        subMoyen.config(text="Moyenne")

    def reset_filtres():
        txtDateDebut.delete(0, tk.END); txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        txtDateFin.delete(0, tk.END); txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        txtRechercheProduit.delete(0, tk.END); comboFournisseur.set(""); appliquer_filtres()

    def trier_colonne(col, reverse):
        data = [(table.set(k, col), k) for k in table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ', '').replace('FBu','') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)
        for idx, (val, k) in enumerate(data):
            table.move(k, '', idx)
        table.heading(col, command=lambda: trier_colonne(col, not reverse))

    def supprimer_ligne():
        if not table.selection():
            messagebox.showwarning("Sélection", "Sélectionne une ligne", parent=fenetre); return
        vals = table.item(table.selection()[0])["values"]
        id_detail, produit_nom, qte = vals[0], vals[4], vals[5]
        if not messagebox.askyesno("Confirmer", f"Supprimer {produit_nom} - {qte}?\nStock diminué.", parent=fenetre):
            return
        try:
            cur.execute("SELECT produit_id, quantite FROM detail_achat WHERE id=?", (id_detail,))
            row = cur.fetchone()
            if not row:
                messagebox.showerror("Erreur", "Ligne introuvable", parent=fenetre); return
            prod_id, qte_db = row
            cur.execute("UPDATE produits SET stock = stock -? WHERE id=?", (float(qte_db), prod_id))
            cur.execute("DELETE FROM detail_achat WHERE id=?", (id_detail,))
            achat_id = vals[2]
            cur.execute("SELECT IFNULL(SUM(total),0) FROM detail_achat WHERE achat_id=?", (achat_id,))
            new_montant = cur.fetchone()[0]
            cur.execute("UPDATE achats SET montant=? WHERE id=?", (new_montant, achat_id))
            conn.commit()
            charger_toutes_donnees()
            appliquer_filtres()
            messagebox.showinfo("Succès", "Supprimé et stock ajusté", parent=fenetre)
        except Exception as e:
            conn.rollback()
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    txtRechercheProduit.bind("<KeyRelease>", lambda e: appliquer_filtres())
    comboFournisseur.bind("<<ComboboxSelected>>", lambda e: appliquer_filtres())

    charger_fournisseurs()
    charger_toutes_donnees()
    appliquer_filtres()

    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_detail_achats()