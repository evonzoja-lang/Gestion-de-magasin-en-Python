import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import sys, os, shutil, sqlite3
import calendar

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

def lancer_achats(parent=None):
    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for t in ["produits","achats","detail_achat","detail_achats"]:
        try: cur.execute(f"SELECT unite FROM {t} LIMIT 1")
        except:
            try:
                cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'")
                conn.commit()
            except: pass

    try:
        cur.execute("SELECT nom FROM unites ORDER BY nom")
        UNITES = [r[0] for r in cur.fetchall()]
    except:
        UNITES = ["pièce","kg","g","litre","m","boîte","carton","sachet","paquet","bouteille","rouleau"]

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Gestion des Achats")
    fenetre.geometry("1450x900")
    fenetre.configure(bg="#EEF2F7")
    if not parent:
        fenetre.state('zoomed')

    def on_closing():
        conn.close()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    tk.Label(fenetre, text="APPROVISIONNEMENT DU STOCK", font=("Segoe UI", 18, "bold"), bg="#0F2C4D", fg="white", pady=14).pack(fill="x")

    panier = []
    produits_dict = {}

    cadre_fact = tk.LabelFrame(fenetre, text="Informations Achat", font=("Segoe UI", 11, "bold"), padx=10, pady=10, bg="white")
    cadre_fact.pack(fill="x", padx=15, pady=8)

    tk.Label(cadre_fact, text="Date", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, padx=5)
    txtDate = tk.Entry(cadre_fact, width=14, font=("Segoe UI", 10, "bold"), bg="#F8FAFC", justify="center")
    txtDate.grid(row=0, column=1, padx=5)
    txtDate.insert(0, datetime.now().strftime("%d-%m-%Y"))

    def ouvrir_calendrier():
        top = tk.Toplevel(fenetre); top.title("Choisir une date"); top.geometry("320x340"); top.configure(bg="white"); top.grab_set(); top.transient(fenetre)
        now = datetime.now(); annee = now.year; mois = now.month
        frame_ctrl = tk.Frame(top, bg="white"); frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white"); lbl_mois.pack(side="left")
        frame_cal = tk.Frame(top, bg="white"); frame_cal.pack(padx=10, pady=10)
        def dessiner_calendrier(y, m):
            for w in frame_cal.winfo_children(): w.destroy()
            lbl_mois.config(text=f"{calendar.month_name[m]} {y}")
            for i, j in enumerate(["Lu","Ma","Me","Je","Ve","Sa","Di"]):
                tk.Label(frame_cal, text=j, font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B", width=4).grid(row=0, column=i)
            cal = calendar.monthcalendar(y, m)
            for r, semaine in enumerate(cal, 1):
                for c, jour in enumerate(semaine):
                    if jour == 0:
                        tk.Label(frame_cal, text="", bg="white", width=4).grid(row=r, column=c)
                    else:
                        btn = tk.Button(frame_cal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI", 9), command=lambda j=jour: choisir_date(y, m, j))
                        if y == now.year and m == now.month and jour == now.day:
                            btn.config(bg="#0F2C4D", fg="white")
                        btn.grid(row=r, column=c, padx=1, pady=1)
        def choisir_date(y, m, d):
            txtDate.delete(0, tk.END); txtDate.insert(0, f"{d:02d}-{m:02d}-{y}"); top.destroy()
        def mois_prec():
            nonlocal annee, mois; mois -=1
            if mois <1: mois=12; annee-=1
            dessiner_calendrier(annee, mois)
        def mois_suiv():
            nonlocal annee, mois; mois+=1
            if mois>12: mois=1; annee+=1
            dessiner_calendrier(annee, mois)
        tk.Button(frame_ctrl, text="<", bd=0, bg="#EEF2F7", command=mois_prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg="#EEF2F7", command=mois_suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg="#10B981", fg="white", bd=0, font=("Segoe UI", 8, "bold"), command=lambda: choisir_date(now.year, now.month, now.day)).pack(side="right")
        dessiner_calendrier(annee, mois)

    tk.Button(cadre_fact, text="📅", bg="#0F2C4D", fg="white", bd=0, font=("Segoe UI", 10, "bold"), cursor="hand2", command=ouvrir_calendrier).grid(row=0, column=1, padx=(110,0))
    tk.Label(cadre_fact, text="Fournisseur *", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, padx=15)
    comboFournisseur = ttk.Combobox(cadre_fact, width=30, state="readonly")
    comboFournisseur.grid(row=0, column=3, padx=5)
    tk.Label(cadre_fact, text="Montant Total", bg="white").grid(row=0, column=4, padx=20)
    txtMontantGlobal = tk.Entry(cadre_fact, width=18, state="readonly", font=("Segoe UI", 12, "bold"))
    txtMontantGlobal.grid(row=0, column=5, padx=5)

    cadre_prod = tk.LabelFrame(fenetre, text="Ajouter produit", font=("Segoe UI", 11, "bold"), padx=10, pady=12, bg="#E3F2FD")
    cadre_prod.pack(fill="x", padx=15, pady=5)

    tk.Label(cadre_prod, text="Produit *", bg="#E3F2FD", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, padx=5)
    comboProduit = ttk.Combobox(cadre_prod, width=28, state="readonly")
    comboProduit.grid(row=0, column=1, padx=5)

    tk.Label(cadre_prod, text="Stock", bg="#E3F2FD").grid(row=0, column=2, padx=8)
    txtStockActuel = tk.Entry(cadre_prod, width=8, state="readonly", fg="#1565C0", font=("Segoe UI", 10, "bold"))
    txtStockActuel.grid(row=0, column=3, padx=5)

    txtUniteProd = tk.Entry(cadre_prod, width=6, state="readonly", font=("Segoe UI", 9, "bold"), bg="#FFF3E0", justify="center")
    txtUniteProd.grid(row=0, column=4, padx=2)

    tk.Label(cadre_prod, text="Qté *", bg="#E3F2FD").grid(row=0, column=5, padx=8)
    txtQuantite = tk.Entry(cadre_prod, width=8)
    txtQuantite.grid(row=0, column=6, padx=5)
    txtQuantite.insert(0, "1")

    tk.Label(cadre_prod, text="Unité", bg="#E3F2FD").grid(row=0, column=7, padx=5)
    comboUnite = ttk.Combobox(cadre_prod, width=8, values=UNITES, state="readonly")
    comboUnite.grid(row=0, column=8, padx=5)
    comboUnite.set("pièce")

    tk.Label(cadre_prod, text="Prix Achat *", bg="#E3F2FD").grid(row=0, column=9, padx=8)
    txtPrix = tk.Entry(cadre_prod, width=10)
    txtPrix.grid(row=0, column=10, padx=5)

    tk.Label(cadre_prod, text="Total", bg="#E3F2FD").grid(row=0, column=11, padx=8)
    txtTotal = tk.Entry(cadre_prod, width=12, state="readonly", font=("Segoe UI", 10, "bold"))
    txtTotal.grid(row=0, column=12, padx=5)

    tk.Button(cadre_prod, text="Ajouter au bon", bg="#2E7D32", fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=15, pady=6, cursor="hand2", command=lambda: ajouter_au_panier()).grid(row=0, column=13, padx=10)

    panier_frame = tk.Frame(fenetre, bg="white")
    panier_frame.pack(fill="both", expand=True, padx=15, pady=8)

    colonnes = ("ID", "Produit", "Qté", "Unité", "Prix Achat", "Total", "Nouveau Stock")
    table = ttk.Treeview(panier_frame, columns=colonnes, show="headings", height=8)
    for c in colonnes: table.heading(c, text=c)
    table.column("ID", width=40, anchor="center")
    table.column("Produit", width=300)
    table.column("Qté", width=70, anchor="center")
    table.column("Unité", width=60, anchor="center")
    table.column("Prix Achat", width=100, anchor="e")
    table.column("Total", width=110, anchor="e")
    table.column("Nouveau Stock", width=120, anchor="center")

    scroll_panier_y = ttk.Scrollbar(panier_frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll_panier_y.set)
    table.pack(side="left", fill="both", expand=True)
    scroll_panier_y.pack(side="right", fill="y")

    btns_panier = tk.Frame(panier_frame, bg="white")
    btns_panier.pack(side="right", padx=5, anchor="n")
    tk.Button(btns_panier, text="Retirer", bg="#EF4444", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=15, pady=6, cursor="hand2", command=lambda: retirer_panier()).pack(pady=2)
    tk.Button(btns_panier, text="Vider", bg="#F59E0B", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=15, pady=6, cursor="hand2", command=lambda: vider_panier()).pack(pady=2)

    btn_frame = tk.Frame(fenetre, bg="#EEF2F7")
    btn_frame.pack(fill="x", padx=15, pady=8)
    tk.Button(btn_frame, text="✅ VALIDER L'ACHAT", bg="#0F2C4D", fg="white", font=("Segoe UI", 12, "bold"), width=30, height=2, bd=0, cursor="hand2", command=lambda: valider_achat()).pack(side="left")
    tk.Label(btn_frame, text="🔍 Recherche historique:", bg="#EEF2F7", font=("Segoe UI", 10)).pack(side="left", padx=(20,5))
    txtRechercheHist = tk.Entry(btn_frame, width=30, font=("Segoe UI", 10))
    txtRechercheHist.pack(side="left", padx=5)

    hist_frame = tk.LabelFrame(fenetre, text="Historique achats", bg="white", padx=5, pady=5)
    hist_frame.pack(fill="both", padx=15, pady=(0,15))
    colonnes_h = ("ID", "Date", "Fournisseur", "Produit", "Qté", "Unité", "Prix", "Total")
    table_hist = ttk.Treeview(hist_frame, columns=colonnes_h, show="headings", height=8)
    for c in colonnes_h:
        table_hist.heading(c, text=c)
        table_hist.column(c, width=100, anchor="center")
    table_hist.column("Produit", width=250, anchor="w")
    table_hist.column("Fournisseur", width=160, anchor="w")
    table_hist.grid(row=0, column=0, sticky="nsew")
    hist_frame.grid_rowconfigure(0, weight=1); hist_frame.grid_columnconfigure(0, weight=1)

    def charger_fournisseurs():
        cur.execute("SELECT id, nom FROM fournisseurs ORDER BY nom")
        fournisseurs = cur.fetchall()
        comboFournisseur["values"] = [f[1] for f in fournisseurs]
        charger_fournisseurs.dict = {nom: id_ for id_, nom in fournisseurs}

    def charger_produits():
        cur.execute("SELECT id, nom, stock, prix_achat, IFNULL(unite,'pièce') FROM produits ORDER BY nom")
        produits_dict.clear()
        for id_, nom, stock, pa, unite in cur.fetchall():
            produits_dict[nom] = (id_, float(stock or 0), float(pa or 0), unite or "pièce")
        comboProduit["values"] = list(produits_dict.keys())

    def on_produit_select(event=None):
        nom = comboProduit.get()
        if nom in produits_dict:
            id_, stock, pa, unite = produits_dict[nom]
            txtStockActuel.config(state="normal"); txtStockActuel.delete(0, tk.END); txtStockActuel.insert(0, f"{stock:g}"); txtStockActuel.config(state="readonly")
            txtUniteProd.config(state="normal"); txtUniteProd.delete(0, tk.END); txtUniteProd.insert(0, unite); txtUniteProd.config(state="readonly")
            comboUnite.set(unite)
            if pa:
                txtPrix.delete(0, tk.END); txtPrix.insert(0, str(pa))
            calcul_total()

    def calcul_total(event=None):
        try:
            qte = float(txtQuantite.get() or 0)
            prix = float(txtPrix.get() or 0)
            total = qte * prix
            txtTotal.config(state="normal"); txtTotal.delete(0, tk.END); txtTotal.insert(0, f"{total:.2f}"); txtTotal.config(state="readonly")
        except: pass

    def ajouter_au_panier():
        if not comboProduit.get() or not txtQuantite.get() or not txtPrix.get():
            messagebox.showwarning("Champs", "Produit, Quantité et Prix obligatoires", parent=fenetre); return
        try:
            qte = float(txtQuantite.get()); prix = float(txtPrix.get())
            if qte <=0 or prix <=0: raise ValueError
        except:
            messagebox.showerror("Erreur", "Qté et Prix doivent être >0 (ex: 2.5)", parent=fenetre); return
        nom = comboProduit.get()
        id_, stock_actuel, ancien_prix, unite_prod = produits_dict[nom]
        unite = comboUnite.get() or unite_prod or "pièce"
        if unite!= unite_prod:
            if not messagebox.askyesno("Unité différente", f"Produit est en {unite_prod} mais tu achètes en {unite}.\nContinuer?", parent=fenetre):
                return
        total = qte * prix
        nouveau_stock = stock_actuel + qte
        for item in panier:
            if item["id"] == id_ and item["unite"] == unite:
                messagebox.showwarning("Déjà", "Déjà dans le bon avec même unité", parent=fenetre); return
        panier.append({"id": id_, "nom": nom, "qte": qte, "unite": unite, "prix": prix, "total": total, "new_stock": nouveau_stock, "ancien_prix": ancien_prix})
        table.insert("", tk.END, values=(id_, nom, f"{qte:g}", unite, f"{prix:.2f}", f"{total:.2f}", f"{nouveau_stock:g} {unite}"))
        calcul_global()
        comboProduit.set(""); txtQuantite.delete(0, tk.END); txtQuantite.insert(0, "1"); txtPrix.delete(0, tk.END)
        txtTotal.config(state="normal"); txtTotal.delete(0, tk.END); txtTotal.config(state="readonly")
        txtStockActuel.config(state="normal"); txtStockActuel.delete(0, tk.END); txtStockActuel.config(state="readonly")
        txtUniteProd.config(state="normal"); txtUniteProd.delete(0, tk.END); txtUniteProd.config(state="readonly")

    def retirer_panier():
        sel = table.selection()
        if not sel: return
        idx = table.index(sel[0]); table.delete(sel[0]); panier.pop(idx); calcul_global()

    def calcul_global():
        total = sum(p["total"] for p in panier)
        txtMontantGlobal.config(state="normal"); txtMontantGlobal.delete(0, tk.END); txtMontantGlobal.insert(0, f"{total:.2f} FBu"); txtMontantGlobal.config(state="readonly")

    def vider_panier():
        panier.clear(); table.delete(*table.get_children()); calcul_global()

    def valider_achat():
        if not panier:
            messagebox.showwarning("Vide", "Ajoute un produit", parent=fenetre); return
        if not comboFournisseur.get():
            messagebox.showwarning("Fournisseur", "Choisis fournisseur", parent=fenetre); return
        try:
            fournisseur_id = charger_fournisseurs.dict.get(comboFournisseur.get())
            date_achat = txtDate.get()
            montant_global = sum(p["total"] for p in panier)
            unite_globale = panier[0]["unite"] if panier else "pièce"
            cur.execute("INSERT INTO achats (date_achat, fournisseur, montant, unite) VALUES (?,?,?,?)", (date_achat, fournisseur_id, montant_global, unite_globale))
            achat_id = cur.lastrowid
            for p in panier:
                try:
                    cur.execute("INSERT INTO detail_achat (achat_id, produit_id, quantite, prix, total, unite) VALUES (?,?,?,?,?,?)",
                                (achat_id, p["id"], p["qte"], p["prix"], p["total"], p["unite"]))
                except:
                    cur.execute("INSERT INTO detail_achats (achat_id, produit_id, quantite, prix, total, unite) VALUES (?,?,?,?,?,?)",
                                (achat_id, p["id"], p["qte"], p["prix"], p["total"], p["unite"]))
                cur.execute("UPDATE produits SET stock = stock +?, prix_achat =?, unite =? WHERE id =?", (p["qte"], p["prix"], p["unite"], p["id"]))
            conn.commit()
            messagebox.showinfo("Succès", f"Achat validé: {len(panier)} lignes", parent=fenetre)
            vider_panier(); charger_produits(); charger_historique()
        except Exception as e:
            conn.rollback(); messagebox.showerror("Erreur", f"{e}", parent=fenetre)

    def charger_historique():
        table_hist.delete(*table_hist.get_children())
        try:
            cur.execute("""
                SELECT a.id, a.date_achat, f.nom, p.nom, da.quantite, da.unite, da.prix, da.total
                FROM achats a JOIN fournisseurs f ON a.fournisseur=f.id
                JOIN detail_achat da ON a.id=da.achat_id
                JOIN produits p ON da.produit_id=p.id ORDER BY a.id DESC LIMIT 200
            """)
        except:
            try:
                cur.execute("""
                    SELECT a.id, a.date_achat, f.nom, p.nom, da.quantite, da.unite, da.prix, da.total
                    FROM achats a JOIN fournisseurs f ON a.fournisseur=f.id
                    JOIN detail_achats da ON a.id=da.achat_id
                    JOIN produits p ON da.produit_id=p.id ORDER BY a.id DESC LIMIT 200
                """)
            except:
                return
        for ligne in cur.fetchall():
            try:
                q = float(ligne[4]); q_str = f"{q:g}"
                ligne = (ligne[0], ligne[1], ligne[2], ligne[3], q_str, ligne[5], ligne[6], ligne[7])
            except: pass
            table_hist.insert("", tk.END, values=ligne)

    comboProduit.bind("<<ComboboxSelected>>", on_produit_select)
    txtQuantite.bind("<KeyRelease>", calcul_total)
    txtPrix.bind("<KeyRelease>", calcul_total)

    charger_fournisseurs()
    charger_produits()
    charger_historique()
    calcul_global()

    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_achats()