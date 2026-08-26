import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import random, sys, os, sqlite3, shutil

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

def lancer_produits(parent=None):
    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    try:
        cur.execute("SELECT unite FROM produits LIMIT 1")
    except:
        try:
            cur.execute("ALTER TABLE produits ADD COLUMN unite TEXT DEFAULT 'pièce'")
            conn.commit()
        except: pass

    try:
        cur.execute("SELECT unite FROM unites LIMIT 1")
        cur.execute("SELECT nom FROM unites ORDER BY nom")
        UNITES_LIST = [r[0] for r in cur.fetchall()]
    except:
        UNITES_LIST = ["pièce", "kg", "g", "litre", "m", "boîte", "carton", "sachet", "paquet", "bouteille", "rouleau", "autre"]

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Gestion des Produits")
    fenetre.geometry("1480x880")
    fenetre.configure(bg="#EEF2F7")
    if not parent:
        fenetre.state('zoomed')

    def on_closing():
        conn.close()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    tk.Label(fenetre, text="CATALOGUE DES PRODUITS", font=("Segoe UI", 18, "bold"), bg="#0F2C4D", fg="white", pady=14).pack(fill="x")

    top_frame = tk.Frame(fenetre, bg="#EEF2F7")
    top_frame.pack(fill="x", padx=20, pady=12)

    def carte(parent_frame, titre, couleur):
        card = tk.Frame(parent_frame, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        tk.Frame(card, bg=couleur, height=4).pack(fill="x", side="top")
        inner = tk.Frame(card, bg="white")
        inner.pack(fill="both", padx=16, pady=12)
        tk.Label(inner, text=titre.upper(), font=("Segoe UI", 9, "bold"), bg="white", fg="#94A3B8").pack(anchor="w")
        lbl = tk.Label(inner, text="0", font=("Segoe UI", 22, "bold"), bg="white", fg="#0F172A")
        lbl.pack(anchor="w", pady=(6,0))
        return card, lbl

    c1, lblNb = carte(top_frame, "Total Produits", "#3B82F6")
    c1.pack(side="left", fill="both", expand=True, padx=(0,8))
    c2, lblStockVal = carte(top_frame, "Valeur Stock Vente", "#10B981")
    c2.pack(side="left", fill="both", expand=True, padx=8)
    c3, lblRupture = carte(top_frame, "Rupture Stock", "#EF4444")
    c3.pack(side="left", fill="both", expand=True, padx=8)
    c4, lblAlerte = carte(top_frame, "Stock Faible", "#F59E0B")
    c4.pack(side="left", fill="both", expand=True, padx=(8,0))

    form_frame = tk.LabelFrame(fenetre, text="Fiche Produit", font=("Segoe UI", 11, "bold"), bg="white", padx=15, pady=12)
    form_frame.pack(fill="x", padx=20, pady=5)

    tk.Label(form_frame, text="Référence", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, padx=5, sticky="w")
    txtReference = tk.Entry(form_frame, width=16, bg="#F8FAFC")
    txtReference.grid(row=0, column=1, padx=5)

    tk.Label(form_frame, text="Nom *", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, padx=10, sticky="w")
    txtNom = tk.Entry(form_frame, width=28)
    txtNom.grid(row=0, column=3, padx=5)

    tk.Label(form_frame, text="Catégorie", bg="white").grid(row=0, column=4, padx=10, sticky="w")
    comboCategorie = ttk.Combobox(form_frame, width=16, state="readonly")
    comboCategorie.grid(row=0, column=5, padx=5)

    tk.Label(form_frame, text="Fournisseur", bg="white").grid(row=0, column=6, padx=10, sticky="w")
    comboFournisseur = ttk.Combobox(form_frame, width=18, state="readonly")
    comboFournisseur.grid(row=0, column=7, padx=5)

    tk.Label(form_frame, text="Prix Achat *", bg="white").grid(row=1, column=0, padx=5, pady=10, sticky="w")
    txtAchat = tk.Entry(form_frame, width=16)
    txtAchat.grid(row=1, column=1, padx=5, pady=10)

    tk.Label(form_frame, text="Prix Vente *", bg="white").grid(row=1, column=2, padx=10, sticky="w")
    txtVente = tk.Entry(form_frame, width=14)
    txtVente.grid(row=1, column=3, padx=5)

    tk.Label(form_frame, text="Marge", bg="white").grid(row=1, column=4, padx=10, sticky="w")
    txtMarge = tk.Entry(form_frame, width=10, state="readonly", font=("Segoe UI", 10, "bold"), fg="#10B981")
    txtMarge.grid(row=1, column=5, padx=5)

    tk.Label(form_frame, text="Unité *", bg="white", font=("Segoe UI", 9, "bold"), fg="#0F2C4D").grid(row=1, column=6, padx=10, sticky="w")
    comboUnite = ttk.Combobox(form_frame, width=12, values=UNITES_LIST, state="readonly")
    comboUnite.grid(row=1, column=7, padx=5, sticky="w")
    comboUnite.set("pièce")

    tk.Label(form_frame, text="Stock Initial", bg="white", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, padx=5, pady=5, sticky="w")
    txtStock = tk.Entry(form_frame, width=16, bg="#E3F2FD")
    txtStock.grid(row=2, column=1, padx=5, pady=5)
    txtStock.insert(0, "0")

    tk.Label(form_frame, text="Stock Min", bg="white").grid(row=2, column=2, padx=10, sticky="w")
    txtStockMin = tk.Entry(form_frame, width=10)
    txtStockMin.grid(row=2, column=3, padx=5, sticky="w")
    txtStockMin.insert(0, "5")

    lbl_unite_info = tk.Label(form_frame, text="Ex: 2.5 kg, 0.5 litre autorisé", bg="white", fg="#64748B", font=("Segoe UI", 8, "italic"))
    lbl_unite_info.grid(row=2, column=6, columnspan=2, sticky="w", padx=10)

    btn_frame = tk.Frame(fenetre, bg="#EEF2F7")
    btn_frame.pack(fill="x", padx=20, pady=8)

    table_frame = tk.Frame(fenetre, bg="white")
    table_frame.pack(fill="both", expand=True, padx=20, pady=(0,15))

    colonnes = ("ID", "Référence", "Nom", "Catégorie", "Fournisseur", "Achat", "Vente", "Marge", "Stock", "Unité", "Min", "Statut")
    table = ttk.Treeview(table_frame, columns=colonnes, show="headings", height=18)
    style = ttk.Style()
    style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    for c in colonnes:
        table.heading(c, text=c)

    table.column("ID", width=45, anchor="center")
    table.column("Référence", width=100)
    table.column("Nom", width=200)
    table.column("Catégorie", width=100)
    table.column("Fournisseur", width=110)
    table.column("Achat", width=80, anchor="e")
    table.column("Vente", width=80, anchor="e")
    table.column("Marge", width=70, anchor="e")
    table.column("Stock", width=70, anchor="center")
    table.column("Unité", width=60, anchor="center")
    table.column("Min", width=50, anchor="center")
    table.column("Statut", width=80, anchor="center")

    table.tag_configure("rupture", background="#FEE2E2", foreground="#B91C1C")
    table.tag_configure("faible", background="#FEF3C7", foreground="#92400E")
    table.tag_configure("ok", background="white")

    scroll = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    table.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    categories_dict = {}
    fournisseurs_dict = {}
    selected = {"id": None}

    def generer_reference():
        return f"PRD-{datetime.now().strftime('%y%m%d')}-{random.randint(100,999)}"

    def charger_categories():
        cur.execute("SELECT id, nom FROM categories ORDER BY nom")
        data = cur.fetchall()
        categories_dict.clear()
        for id_, nom in data:
            categories_dict[nom] = id_
        comboCategorie["values"] = list(categories_dict.keys())

    def charger_fournisseurs():
        cur.execute("SELECT id, nom FROM fournisseurs ORDER BY nom")
        data = cur.fetchall()
        fournisseurs_dict.clear()
        for id_, nom in data:
            fournisseurs_dict[nom] = id_
        comboFournisseur["values"] = list(fournisseurs_dict.keys())

    def calcul_marge(event=None):
        try:
            achat = float(txtAchat.get() or 0)
            vente = float(txtVente.get() or 0)
            if achat > 0:
                marge = vente - achat
                pourc = (marge / achat) * 100
                txtMarge.config(state="normal")
                txtMarge.delete(0, tk.END)
                txtMarge.insert(0, f"{marge:.0f} ({pourc:.0f}%)")
                txtMarge.config(state="readonly")
        except: pass

    def charger():
        table.delete(*table.get_children())
        mot = f"%{txtRecherche.get()}%"
        cur.execute("""
            SELECT p.id, p.reference, p.nom, c.nom, f.nom, p.prix_achat, p.prix_vente, p.stock, p.stock_min, p.unite
            FROM produits p
            LEFT JOIN categories c ON p.categorie = c.id
            LEFT JOIN fournisseurs f ON p.fournisseur = f.id
            WHERE p.nom LIKE? OR p.reference LIKE? OR p.unite LIKE?
            ORDER BY p.nom
        """, (mot, mot, mot))
        total_valeur = 0
        nb_rupture = 0
        nb_faible = 0
        for row in cur.fetchall():
            id_, ref, nom, cat, four, pa, pv, stock, stock_min, unite = row
            pa = pa or 0; pv = pv or 0
            stock = float(stock or 0)
            stock_min = float(stock_min or 5)
            unite = unite or "pièce"
            marge = pv - pa
            total_valeur += pv * stock
            if stock <= 0:
                statut = "RUPTURE"; tag = "rupture"; nb_rupture+=1
            elif stock <= stock_min:
                statut = "FAIBLE"; tag = "faible"; nb_faible+=1
            else:
                statut = "OK"; tag = "ok"
            table.insert("", tk.END, values=(
                id_, ref, nom, cat or "-", four or "-",
                f"{pa:.0f}", f"{pv:.0f}", f"{marge:.0f}",
                f"{stock:g}", unite, f"{stock_min:g}", statut
            ), tags=(tag,))
        cur.execute("SELECT COUNT(*) FROM produits")
        nb = cur.fetchone()[0]
        lblNb.config(text=str(nb))
        lblStockVal.config(text=f"{total_valeur:,.0f} FBu")
        lblRupture.config(text=str(nb_rupture))
        lblAlerte.config(text=str(nb_faible))

    def vider():
        selected["id"] = None
        txtReference.delete(0, tk.END)
        txtReference.insert(0, generer_reference())
        txtNom.delete(0, tk.END)
        txtAchat.delete(0, tk.END)
        txtVente.delete(0, tk.END)
        txtStock.delete(0, tk.END); txtStock.insert(0, "0")
        txtStockMin.delete(0, tk.END); txtStockMin.insert(0, "5")
        txtMarge.config(state="normal"); txtMarge.delete(0, tk.END); txtMarge.config(state="readonly")
        comboCategorie.set(""); comboFournisseur.set(""); comboUnite.set("pièce")
        try: table.selection_remove(table.selection())
        except: pass

    def ajouter():
        if not txtNom.get().strip() or not txtAchat.get() or not txtVente.get():
            messagebox.showwarning("Champs", "Nom, Prix Achat et Vente obligatoires", parent=fenetre); return
        unite = comboUnite.get() or "pièce"
        try:
            pa = float(txtAchat.get()); pv = float(txtVente.get())
            stock_initial = float(txtStock.get() or 0)
            stock_min = float(txtStockMin.get() or 5)
        except Exception as e:
            messagebox.showerror("Erreur", f"Prix/Stock invalide: {e}", parent=fenetre); return
        try:
            cat_id = categories_dict.get(comboCategorie.get())
            four_id = fournisseurs_dict.get(comboFournisseur.get())
            cur.execute("INSERT INTO produits (reference, nom, categorie, fournisseur, prix_achat, prix_vente, stock, stock_min, unite) VALUES (?,?,?,?,?,?,?,?,?)",
                        (txtReference.get(), txtNom.get().strip(), cat_id, four_id, pa, pv, stock_initial, stock_min, unite))
            prod_id = cur.lastrowid
            if stock_initial > 0:
                if not four_id:
                    cur.execute("SELECT id FROM fournisseurs WHERE nom='Stock Initial'")
                    r = cur.fetchone()
                    if r: four_id = r[0]
                    else:
                        cur.execute("INSERT INTO fournisseurs (nom, telephone) VALUES ('Stock Initial','-')")
                        four_id = cur.lastrowid
                montant = pa * stock_initial
                date_achat = datetime.now().strftime("%d-%m-%Y")
                cur.execute("INSERT INTO achats (date_achat, fournisseur, montant, unite) VALUES (?,?,?,?)", (date_achat, four_id, montant, unite))
                achat_id = cur.lastrowid
                try:
                    cur.execute("INSERT INTO detail_achat (achat_id, produit_id, quantite, prix, total, unite) VALUES (?,?,?,?,?,?)",
                                (achat_id, prod_id, stock_initial, pa, montant, unite))
                except:
                    cur.execute("INSERT INTO detail_achats (achat_id, produit_id, quantite, prix, total, unite) VALUES (?,?,?,?,?,?)",
                                (achat_id, prod_id, stock_initial, pa, montant, unite))
            conn.commit(); vider(); charger()
            messagebox.showinfo("Succès", f"Produit créé", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Erreur", "Référence déjà existante", parent=fenetre)
        except Exception as e:
            conn.rollback(); messagebox.showerror("Erreur", str(e), parent=fenetre)

    def selection(event):
        if not table.selection(): return
        vals = table.item(table.selection()[0])["values"]
        selected["id"] = vals[0]
        txtReference.delete(0, tk.END); txtReference.insert(0, vals[1])
        txtNom.delete(0, tk.END); txtNom.insert(0, vals[2])
        comboCategorie.set(vals[3] if vals[3]!="-" else "")
        comboFournisseur.set(vals[4] if vals[4]!="-" else "")
        txtAchat.delete(0, tk.END); txtAchat.insert(0, vals[5])
        txtVente.delete(0, tk.END); txtVente.insert(0, vals[6])
        txtStock.delete(0, tk.END); txtStock.insert(0, vals[8])
        comboUnite.set(vals[9] if vals[9] else "pièce")
        txtStockMin.delete(0, tk.END); txtStockMin.insert(0, vals[10])
        calcul_marge()

    def modifier():
        if selected["id"] is None:
            messagebox.showwarning("Sélection", "Sélectionne un produit dans la liste", parent=fenetre); return
        try:
            cat_id = categories_dict.get(comboCategorie.get())
            four_id = fournisseurs_dict.get(comboFournisseur.get())
            unite = comboUnite.get() or "pièce"
            cur.execute("UPDATE produits SET reference=?, nom=?, categorie=?, fournisseur=?, prix_achat=?, prix_vente=?, stock_min=?, unite=? WHERE id=?",
                        (txtReference.get(), txtNom.get().strip(), cat_id, four_id, float(txtAchat.get()), float(txtVente.get()), float(txtStockMin.get() or 5), unite, selected["id"]))
            conn.commit(); charger()
            messagebox.showinfo("Succès", f"Modifié en {unite}", parent=fenetre)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    def maj_prix():
        if selected["id"] is None:
            messagebox.showwarning("Sélection", "Sélectionne un produit", parent=fenetre); return
        try:
            cur.execute("UPDATE produits SET prix_achat=?, prix_vente=? WHERE id=?", (float(txtAchat.get()), float(txtVente.get()), selected["id"]))
            conn.commit(); charger()
            messagebox.showinfo("Succès", "Prix mis à jour", parent=fenetre)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    def supprimer():
        if selected["id"] is None:
            messagebox.showwarning("Sélection", "Sélectionne un produit", parent=fenetre); return
        if not messagebox.askyesno("Confirmer", "Supprimer ce produit?", parent=fenetre): return
        try:
            cur.execute("DELETE FROM produits WHERE id=?", (selected["id"],))
            conn.commit(); charger(); vider()
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible:\n{e}", parent=fenetre)

    tk.Button(btn_frame, text="Ajouter Produit (+ Achat si stock>0)", bg="#0F2C4D", fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=10, cursor="hand2", command=ajouter).pack(side="left")
    tk.Button(btn_frame, text="Modifier Catalogue", bg="#3B82F6", fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=10, cursor="hand2", command=modifier).pack(side="left", padx=8)
    tk.Button(btn_frame, text="Mise à jour des Prix", bg="#F59E0B", fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=15, pady=10, cursor="hand2", command=maj_prix).pack(side="left", padx=8)
    tk.Button(btn_frame, text="Supprimer", bg="#EF4444", fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=10, cursor="hand2", command=supprimer).pack(side="left", padx=8)
    tk.Button(btn_frame, text="Vider", bg="white", font=("Segoe UI", 10), bd=1, padx=15, pady=10, cursor="hand2", command=vider).pack(side="left", padx=8)

    tk.Label(btn_frame, text="Recherche:", bg="#EEF2F7", font=("Segoe UI", 10)).pack(side="left", padx=(30,5))
    txtRecherche = tk.Entry(btn_frame, width=28)
    txtRecherche.pack(side="left", padx=5)

    txtAchat.bind("<KeyRelease>", calcul_marge)
    txtVente.bind("<KeyRelease>", calcul_marge)
    txtRecherche.bind("<KeyRelease>", lambda e: charger())
    table.bind("<<TreeviewSelect>>", selection)

    charger_categories()
    charger_fournisseurs()
    vider()
    charger()
    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_produits()