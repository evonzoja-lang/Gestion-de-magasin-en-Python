import tkinter as tk
from tkinter import ttk, messagebox
import sys, os, sqlite3, shutil, calendar
from datetime import datetime, timedelta
from database import conn, cur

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

def lancer_ventes(parent=None):

    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    for t in ["produits","ventes","detail_vente","benefices"]:
        try: cur.execute(f"SELECT unite FROM {t} LIMIT 1")
        except:
            try: cur.execute(f"ALTER TABLE {t} ADD COLUMN unite TEXT DEFAULT 'pièce'"); conn.commit()
            except: pass

    try:
        import qrcode
        from PIL import Image, ImageTk, ImageDraw, ImageFont
        QR_OK = True
    except:
        QR_OK = False

    BG = "#F8FAFC"
    CARD = "#FFFFFF"
    BORDER = "#E2E8F0"
    TEXT_MAIN = "#0F172A"
    TEXT_SOFT = "#64748B"
    VIVID = {"blue":"#2563EB","emerald":"#059669","amber":"#D97706","violet":"#7C3AED","rose":"#E11D48"}

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Caisse Vente - Prix modifiable")
    sw = fenetre.winfo_screenwidth()
    sh = fenetre.winfo_screenheight()
    fenetre.geometry(f"{sw}x{sh}+0+0")
    fenetre.configure(bg=BG)

    def on_closing(): fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview", rowheight=32, font=("Segoe UI", 10))
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    head = tk.Frame(fenetre, bg="#0F172A", height=65)
    head.pack(fill="x", side="top")
    head.pack_propagate(False)
    tk.Label(head, text="💰 CAISSE DE VENTE", font=("Segoe UI", 16, "bold"), bg="#0F172A", fg="white").pack(side="left", padx=20, pady=15)
    lbl_mode = tk.Label(head, text="Mode: VENTE", font=("Segoe UI", 10, "bold"), bg="#1E293B", fg="#38BDF8", padx=12, pady=6)
    lbl_mode.pack(side="right", padx=20)

    main_container = tk.Frame(fenetre, bg=BG)
    main_container.pack(fill="both", expand=True)

    canvas_main = tk.Canvas(main_container, bg=BG, highlightthickness=0)
    scrollbar_main = ttk.Scrollbar(main_container, orient="vertical", command=canvas_main.yview)
    canvas_main.configure(yscrollcommand=scrollbar_main.set)

    scrollbar_main.pack(side="right", fill="y")
    canvas_main.pack(side="left", fill="both", expand=True)

    scrollable_frame = tk.Frame(canvas_main, bg=BG)
    canvas_window = canvas_main.create_window((0,0), window=scrollable_frame, anchor="nw")

    def configure_scroll(e):
        canvas_main.configure(scrollregion=canvas_main.bbox("all"))
        canvas_main.itemconfig(canvas_window, width=e.width)

    scrollable_frame.bind("<Configure>", lambda e: canvas_main.configure(scrollregion=canvas_main.bbox("all")))
    canvas_main.bind("<Configure>", configure_scroll)

    def _on_mousewheel(event):
        canvas_main.yview_scroll(int(-1*(event.delta/120)), "units")
    canvas_main.bind_all("<MouseWheel>", _on_mousewheel)

    panier = []
    produits_dict = {}
    produits_liste_complete = []
    vente_en_modification = None

    cadre_facture = tk.Frame(scrollable_frame, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    cadre_facture.pack(fill="x", padx=15, pady=8)
    inner_f = tk.Frame(cadre_facture, bg=CARD)
    inner_f.pack(fill="x", padx=12, pady=10)

    def field_fact(parent, label, w, col):
        tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).grid(row=0, column=col*2, padx=5, sticky="w")
        e = tk.Entry(parent, width=w, font=("Segoe UI", 10), bg="#F8FAFC", bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
        e.grid(row=0, column=col*2+1, padx=5, ipady=6)
        return e

    txtNumero = field_fact(inner_f, "N° Facture", 20, 0)
    txtNumero.config(state="readonly", font=("Consolas", 10, "bold"))
    txtDate = field_fact(inner_f, "Date", 12, 1)
    txtDate.insert(0, datetime.now().strftime("%d-%m-%Y"))
    txtClient = field_fact(inner_f, "Client", 22, 2)
    txtClient.insert(0, "Client Comptoir")
    tk.Label(inner_f, text="Paiement", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).grid(row=0, column=8, padx=10)
    comboPaiement = ttk.Combobox(inner_f, width=14, values=["Cash", "Mobile Money", "Banque", "Crédit"], state="readonly")
    comboPaiement.grid(row=0, column=9, padx=5)
    comboPaiement.set("Cash")

    cadre_produit = tk.Frame(scrollable_frame, bg="#EFF6FF", highlightbackground="#BFDBFE", highlightthickness=1)
    cadre_produit.pack(fill="x", padx=15, pady=5)
    inner_p = tk.Frame(cadre_produit, bg="#EFF6FF")
    inner_p.pack(fill="x", padx=12, pady=10)

    tk.Label(inner_p, text="🔍 Rech.", font=("Segoe UI", 9, "bold"), bg="#EFF6FF").grid(row=0, column=0, padx=2)
    txtRechercheProd = tk.Entry(inner_p, width=14, font=("Segoe UI", 10), bg="white")
    txtRechercheProd.grid(row=0, column=1, padx=5)

    tk.Label(inner_p, text="Produit", font=("Segoe UI", 9, "bold"), bg="#EFF6FF").grid(row=0, column=2, padx=5)
    comboProduit = ttk.Combobox(inner_p, width=28, state="readonly")
    comboProduit.grid(row=0, column=3, padx=5)

    tk.Label(inner_p, text="Stock", bg="#EFF6FF", font=("Segoe UI", 9, "bold")).grid(row=0, column=4, padx=5)
    txtStock = tk.Entry(inner_p, width=8, state="readonly", fg="#E11D48", font=("Segoe UI", 10, "bold"), justify="center")
    txtStock.grid(row=0, column=5)

    tk.Label(inner_p, text="Unité", bg="#EFF6FF", font=("Segoe UI", 9, "bold")).grid(row=0, column=6, padx=5)
    txtUnite = tk.Entry(inner_p, width=6, state="readonly", font=("Segoe UI", 9, "bold"), bg="#FFF3E0", justify="center")
    txtUnite.grid(row=0, column=7)

    tk.Label(inner_p, text="Prix", bg="#EFF6FF", font=("Segoe UI", 9, "bold")).grid(row=0, column=8, padx=5)
    txtPrixVente = tk.Entry(inner_p, width=10, font=("Segoe UI", 11, "bold"), bg="#FEF9C3", justify="center", highlightbackground="#FACC15", highlightthickness=1, relief="flat")
    txtPrixVente.grid(row=0, column=9, padx=2, ipady=4)

    tk.Label(inner_p, text="Qté", bg="#EFF6FF", font=("Segoe UI", 9, "bold")).grid(row=0, column=10, padx=5)
    txtQte = tk.Entry(inner_p, width=6, font=("Segoe UI", 11, "bold"), justify="center")
    txtQte.grid(row=0, column=11)
    txtQte.insert(0, "1")

    tk.Button(inner_p, text="＋ Ajouter", bg=VIVID["emerald"], fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=14, pady=8, cursor="hand2", command=lambda: ajouter_au_panier()).grid(row=0, column=12, padx=10)

    panier_frame = tk.Frame(scrollable_frame, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    panier_frame.pack(fill="both", expand=True, padx=15, pady=5)
    panier_frame.grid_rowconfigure(0, weight=1)
    panier_frame.grid_columnconfigure(0, weight=1)

    colonnes_panier = ("ID", "Produit", "Qté", "Unité", "Prix Vente", "Total", "Bénéfice")
    table_panier = ttk.Treeview(panier_frame, columns=colonnes_panier, show="headings", height=9)
    for c in colonnes_panier: table_panier.heading(c, text=c)
    table_panier.column("ID", width=40, anchor="center")
    table_panier.column("Produit", width=280)
    table_panier.column("Qté", width=70, anchor="center")
    table_panier.column("Unité", width=60, anchor="center")
    table_panier.column("Prix Vente", width=120, anchor="center")
    table_panier.column("Total", width=110, anchor="center")
    table_panier.column("Bénéfice", width=90, anchor="center")

    scroll_panier_y = ttk.Scrollbar(panier_frame, orient="vertical", command=table_panier.yview)
    scroll_panier_x = ttk.Scrollbar(panier_frame, orient="horizontal", command=table_panier.xview)
    table_panier.configure(yscrollcommand=scroll_panier_y.set, xscrollcommand=scroll_panier_x.set)
    table_panier.grid(row=0, column=0, sticky="nsew", padx=(10,0), pady=10)
    scroll_panier_y.grid(row=0, column=1, sticky="ns", pady=10)
    scroll_panier_x.grid(row=1, column=0, sticky="ew", padx=(10,0))

    btn_panier = tk.Frame(panier_frame, bg=CARD)
    btn_panier.grid(row=0, column=2, rowspan=2, padx=10, sticky="n")
    tk.Button(btn_panier, text="Retirer", bg="#FFF1F2", fg=VIVID["rose"], font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=8, cursor="hand2", command=lambda: retirer_du_panier()).pack(pady=4, fill="x")
    tk.Button(btn_panier, text="Qté", bg="#FFFBEB", fg=VIVID["amber"], font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=8, cursor="hand2", command=lambda: modifier_qte_panier()).pack(pady=4, fill="x")
    tk.Button(btn_panier, text="Prix", bg="#EFF6FF", fg=VIVID["blue"], font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=8, cursor="hand2", command=lambda: modifier_prix_panier()).pack(pady=4, fill="x")

    cadre_bas = tk.Frame(scrollable_frame, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    cadre_bas.pack(fill="x", padx=15, pady=5)
    inner_b = tk.Frame(cadre_bas, bg=CARD)
    inner_b.pack(fill="x", padx=15, pady=12)

    tk.Label(inner_b, text="TOTAL", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).grid(row=0, column=0)
    txtMontant = tk.Entry(inner_b, width=14, state="readonly", font=("Segoe UI", 12, "bold"))
    txtMontant.grid(row=0, column=1, padx=8)
    tk.Label(inner_b, text="Remise", bg=CARD, font=("Segoe UI", 9, "bold"), fg=TEXT_SOFT).grid(row=0, column=2, padx=10)
    txtRemise = tk.Entry(inner_b, width=8, font=("Segoe UI", 11))
    txtRemise.grid(row=0, column=3); txtRemise.insert(0, "0")
    tk.Label(inner_b, text="Payé", bg=CARD, font=("Segoe UI", 9, "bold"), fg=TEXT_SOFT).grid(row=0, column=4, padx=10)
    txtPaye = tk.Entry(inner_b, width=12, font=("Segoe UI", 11, "bold"))
    txtPaye.grid(row=0, column=5); txtPaye.insert(0, "0")
    tk.Label(inner_b, text="Reste", bg=CARD, font=("Segoe UI", 9, "bold"), fg=VIVID["rose"]).grid(row=0, column=6, padx=10)
    txtReste = tk.Entry(inner_b, width=12, state="readonly", font=("Segoe UI", 12, "bold"), fg=VIVID["rose"])
    txtReste.grid(row=0, column=7)
    tk.Label(inner_b, text="Obs", bg=CARD, font=("Segoe UI", 9, "bold"), fg=TEXT_SOFT).grid(row=0, column=8, padx=10)
    txtObservation = tk.Entry(inner_b, width=28, font=("Segoe UI", 10))
    txtObservation.grid(row=0, column=9)

    frame_btn = tk.Frame(scrollable_frame, bg=BG)
    frame_btn.pack(fill="x", padx=15, pady=8)
    tk.Button(frame_btn, text="✓ VALIDER LA VENTE", bg=VIVID["blue"], fg="white", font=("Segoe UI", 12, "bold"), bd=0, padx=30, pady=12, cursor="hand2", command=lambda: valider_vente()).pack(side="left", padx=5)
    tk.Button(frame_btn, text="Vider", bg="#E2E8F0", fg=TEXT_SOFT, font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=12, cursor="hand2", command=lambda: vider_panier()).pack(side="left", padx=5)
    tk.Button(frame_btn, text="Annuler modif", bg="#475569", fg="white", font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=12, cursor="hand2", command=lambda: annuler_modification()).pack(side="left", padx=5)

    hist_frame = tk.Frame(scrollable_frame, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    hist_frame.pack(fill="both", padx=15, pady=5, expand=True)
    hist_frame.grid_rowconfigure(1, weight=1)
    hist_frame.grid_columnconfigure(0, weight=1)

    hist_top = tk.Frame(hist_frame, bg=CARD)
    hist_top.grid(row=0, column=0, sticky="ew", padx=10, pady=8)

    def style_btn(parent, text, bg, cmd):
        return tk.Button(parent, text=text, bg=bg, fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=14, pady=7, cursor="hand2", command=cmd)

    style_btn(hist_top, "✎ Charger pour modif", VIVID["blue"], lambda: charger_vente_pour_modif()).pack(side="left", padx=4)
    style_btn(hist_top, "🗑 Supprimer", VIVID["rose"], lambda: supprimer_vente()).pack(side="left", padx=4)
    style_btn(hist_top, "👁 Aperçu Ticket + QR", "#0F172A", lambda: imprimer_ticket_qr_direct(None)).pack(side="left", padx=4)
    style_btn(hist_top, "🖨 IMPRIMER DIRECT 58mm", VIVID["emerald"], lambda: print_direct_58mm_from_selection()).pack(side="left", padx=4)
    style_btn(hist_top, "↻ Actualiser", "#64748B", lambda: charger_historique()).pack(side="left", padx=4)

    tk.Label(hist_top, text="🔍 Recherche:", bg=CARD, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(20,5))
    txtRechercheHist = tk.Entry(hist_top, width=25, font=("Segoe UI", 10))
    txtRechercheHist.pack(side="left", padx=5)

    hist_table_frame = tk.Frame(hist_frame, bg=CARD)
    hist_table_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
    hist_table_frame.grid_rowconfigure(0, weight=1)
    hist_table_frame.grid_columnconfigure(0, weight=1)

    colonnes_hist = ("ID", "N° Facture", "Date", "Client", "Montant", "Payé", "Reste", "Paiement")
    table_hist = ttk.Treeview(hist_table_frame, columns=colonnes_hist, show="headings", height=6)
    for c in colonnes_hist:
        table_hist.heading(c, text=c); table_hist.column(c, width=110, anchor="center")
    table_hist.column("N° Facture", width=140)
    table_hist.column("Client", width=150)

    scroll_hist_y = ttk.Scrollbar(hist_table_frame, orient="vertical", command=table_hist.yview)
    scroll_hist_x = ttk.Scrollbar(hist_table_frame, orient="horizontal", command=table_hist.xview)
    table_hist.configure(yscrollcommand=scroll_hist_y.set, xscrollcommand=scroll_hist_x.set)
    table_hist.grid(row=0, column=0, sticky="nsew")
    scroll_hist_y.grid(row=0, column=1, sticky="ns")
    scroll_hist_x.grid(row=1, column=0, sticky="ew")

    def charger_produits():
        cur.execute("SELECT id, nom, prix_achat, prix_vente, stock, IFNULL(unite,'pièce') FROM produits ORDER BY nom")
        produits_dict.clear()
        produits_liste_complete.clear()
        for id_, nom, pa, pv, stock, unite in cur.fetchall():
            produits_dict[nom] = (id_, float(pa or 0), float(pv or 0), float(stock or 0), unite or "pièce")
            produits_liste_complete.append(nom)
        comboProduit["values"] = produits_liste_complete

    def filtrer_produits(event=None):
        mot = txtRechercheProd.get().lower().strip()
        if not mot:
            comboProduit["values"] = produits_liste_complete
        else:
            filtres = [n for n in produits_liste_complete if mot in n.lower() or mot in produits_dict[n][4].lower()]
            comboProduit["values"] = filtres
            if filtres:
                comboProduit.set(filtres[0])
                on_produit_select()

    def on_produit_select(event=None):
        nom = comboProduit.get()
        if nom in produits_dict:
            _, _, pv, stock, unite = produits_dict[nom]
            txtStock.config(state="normal"); txtStock.delete(0, tk.END); txtStock.insert(0, f"{stock:.2f}"); txtStock.config(state="readonly")
            txtUnite.config(state="normal"); txtUnite.delete(0, tk.END); txtUnite.insert(0, unite); txtUnite.config(state="readonly")
            txtPrixVente.delete(0, tk.END)
            txtPrixVente.insert(0, f"{pv:.2f}")
            txtPrixVente.config(fg="black", bg="#FEF9C3")

    def check_prix_modifie(event=None):
        nom = comboProduit.get()
        if nom in produits_dict:
            _, _, pv_auto, _, _ = produits_dict[nom]
            try:
                prix_actuel = float(txtPrixVente.get())
                if abs(prix_actuel - pv_auto) > 0.01:
                    txtPrixVente.config(fg="#B45309", bg="#FEF3C7")
                else:
                    txtPrixVente.config(fg="black", bg="#FEF9C3")
            except: pass

    def generer_numero_facture():
        return f"FACT-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    def ajouter_au_panier():
        nom = comboProduit.get()
        if not nom:
            messagebox.showwarning("Choix", "Choisis un produit", parent=fenetre)
            return
        try:
            qte = float(txtQte.get())
            assert qte>0
        except:
            messagebox.showerror("Erreur", "Qté invalide (ex: 2.5)", parent=fenetre)
            return
        try:
            prix_saisi = float(txtPrixVente.get())
            assert prix_saisi >= 0
        except:
            messagebox.showerror("Erreur", "Prix de vente invalide", parent=fenetre)
            return
        id_, pa, pv_auto, stock, unite = produits_dict[nom]
        if vente_en_modification is None and qte > stock:
            messagebox.showerror("Stock", f"Stock dispo: {stock:.2f} {unite}", parent=fenetre)
            return
        total = qte * prix_saisi
        benef = (prix_saisi - pa) * qte
        panier.append({"id": id_, "nom": nom, "qte": qte, "unite": unite, "pa": pa, "pv": prix_saisi, "total": total, "benef": benef})
        table_panier.insert("", tk.END, values=(id_, nom, f"{qte:.2f}", unite, f"{prix_saisi:.2f}", f"{total:.0f}", f"{benef:.0f}"))
        calcul_totaux()

    def retirer_du_panier():
        sel = table_panier.selection()
        if not sel: return
        idx = table_panier.index(sel[0]); table_panier.delete(sel[0]); panier.pop(idx); calcul_totaux()

    def modifier_qte_panier():
        sel = table_panier.selection()
        if not sel: return
        idx = table_panier.index(sel[0]); item = panier[idx]
        from tkinter.simpledialog import askfloat
        new_qte = askfloat("Qté", f"{item['nom']} ({item['unite']})", initialvalue=item["qte"], minvalue=0.01, parent=fenetre)
        if new_qte:
            item["qte"]=new_qte; item["total"]=new_qte*item["pv"]; item["benef"]=(item["pv"]-item["pa"])*new_qte
            table_panier.item(sel[0], values=(item["id"], item["nom"], f"{new_qte:.2f}", item["unite"], f"{item['pv']:.2f}", f"{item['total']:.0f}", f"{item['benef']:.0f}"))
            calcul_totaux()

    def modifier_prix_panier():
        sel = table_panier.selection()
        if not sel: return
        idx = table_panier.index(sel[0]); item = panier[idx]
        from tkinter.simpledialog import askfloat
        new_prix = askfloat("Prix Vente", f"{item['nom']} - Nouveau prix", initialvalue=item["pv"], minvalue=0, parent=fenetre)
        if new_prix is not None:
            item["pv"]=new_prix; item["total"]=item["qte"]*new_prix; item["benef"]=(new_prix-item["pa"])*item["qte"]
            table_panier.item(sel[0], values=(item["id"], item["nom"], f"{item['qte']:.2f}", item["unite"], f"{new_prix:.2f}", f"{item['total']:.0f}", f"{item['benef']:.0f}"))
            calcul_totaux()

    def calcul_totaux():
        montant = sum(p["total"] for p in panier)
        txtMontant.config(state="normal"); txtMontant.delete(0, tk.END); txtMontant.insert(0, f"{montant:.2f}"); txtMontant.config(state="readonly")
        calcul_reste()

    def calcul_reste(event=None):
        try:
            montant=float(txtMontant.get() or 0); remise=float(txtRemise.get() or 0); paye=float(txtPaye.get() or 0)
            reste=(montant-remise)-paye
            txtReste.config(state="normal"); txtReste.delete(0, tk.END); txtReste.insert(0, f"{reste:.2f}"); txtReste.config(state="readonly")
        except: pass

    def vider_panier():
        nonlocal vente_en_modification
        panier.clear(); vente_en_modification=None
        table_panier.delete(*table_panier.get_children())
        for e in [txtMontant, txtReste]:
            e.config(state="normal"); e.delete(0, tk.END); e.config(state="readonly")
        txtRemise.delete(0, tk.END); txtRemise.insert(0, "0")
        txtPaye.delete(0, tk.END); txtPaye.insert(0, "0")
        txtObservation.delete(0, tk.END)
        txtNumero.config(state="normal"); txtNumero.delete(0, tk.END); txtNumero.insert(0, generer_numero_facture()); txtNumero.config(state="readonly")
        lbl_mode.config(text="Mode: VENTE", bg="#1E293B")

    def valider_vente():
        if not panier:
            messagebox.showwarning("Vide", "Panier vide", parent=fenetre); return
        if not txtClient.get().strip():
            messagebox.showwarning("Client", "Nom client obligatoire", parent=fenetre); return
        try:
            numero = txtNumero.get()
            date_v = txtDate.get()
            client = txtClient.get()
            montant = float(txtMontant.get() or 0)
            remise = float(txtRemise.get() or 0)
            paye = float(txtPaye.get() or 0)
            reste = float(txtReste.get() or 0)
            mode = comboPaiement.get()
            obs = txtObservation.get()
            unite_globale = panier[0]["unite"] if panier else "pièce"
            if vente_en_modification:
                cur.execute("SELECT produit_id, quantite FROM detail_vente WHERE vente_id=?", (vente_en_modification,))
                for pid, qte in cur.fetchall():
                    cur.execute("UPDATE produits SET stock=stock+? WHERE id=?", (float(qte), pid))
                cur.execute("DELETE FROM detail_vente WHERE vente_id=?", (vente_en_modification,))
                cur.execute("DELETE FROM benefices WHERE vente_id=?", (vente_en_modification,))
                cur.execute("DELETE FROM ventes WHERE id=?", (vente_en_modification,))
            cur.execute("""
                INSERT INTO ventes (numero_facture, date_vente, client, montant, remise, montant_paye, reste, mode_paiement, utilisateur, observation, unite)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (numero, date_v, client, montant, remise, paye, reste, mode, "Admin", obs, unite_globale))
            vente_id = cur.lastrowid
            for item in panier:
                cur.execute("""
                    INSERT INTO detail_vente (vente_id, produit_id, quantite, prix_achat, prix_vente, benefice_unitaire, benefice_total, total, unite)
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (vente_id, item["id"], item["qte"], item["pa"], item["pv"], item["pv"]-item["pa"], item["benef"], item["total"], item["unite"]))
                cur.execute("UPDATE produits SET stock=stock-? WHERE id=?", (item["qte"], item["id"]))
                cur.execute("""
                    INSERT INTO benefices (vente_id, produit_id, prix_achat, prix_vente, quantite, benefice, date_calcul, unite)
                    VALUES (?,?,?,?,?,?,?,?)
                """, (vente_id, item["id"], item["pa"], item["pv"], item["qte"], item["benef"], date_v, item["unite"]))
            conn.commit()
            messagebox.showinfo("Succès", f"Vente {numero} enregistrée! ID={vente_id}", parent=fenetre)
            if messagebox.askyesno("Imprimer", "Imprimer ticket 58mm?", parent=fenetre):
                print_direct_58mm(vente_id)
            vider_panier(); charger_produits(); charger_historique()
        except Exception as e:
            conn.rollback()
            import traceback
            traceback.print_exc()
            messagebox.showerror("Erreur SQL", f"{e}", parent=fenetre)

    historique_complet = []
    def charger_historique():
        nonlocal historique_complet
        table_hist.delete(*table_hist.get_children())
        cur.execute("SELECT id, numero_facture, date_vente, client, montant, montant_paye, reste, mode_paiement FROM ventes ORDER BY id DESC LIMIT 200")
        historique_complet = cur.fetchall()
        afficher_historique(historique_complet)

    def afficher_historique(data):
        table_hist.delete(*table_hist.get_children())
        for ligne in data:
            table_hist.insert("", tk.END, values=ligne)

    def filtrer_historique(event=None):
        mot = txtRechercheHist.get().lower().strip()
        if not mot:
            afficher_historique(historique_complet)
        else:
            filtres = [l for l in historique_complet if mot in str(l).lower()]
            afficher_historique(filtres)

    def charger_vente_pour_modif():
        nonlocal vente_en_modification
        if not table_hist.selection(): messagebox.showwarning("Choix", "Sélectionne une vente", parent=fenetre); return
        vente_id=table_hist.item(table_hist.selection()[0])["values"][0]
        cur.execute("SELECT numero_facture, date_vente, client, remise, montant_paye, mode_paiement, observation FROM ventes WHERE id=?", (vente_id,))
        v=cur.fetchone()
        if not v: return
        num, date_v, cli, remise, paye, mode, obs = v
        vider_panier()
        vente_en_modification=vente_id
        lbl_mode.config(text=f"MODIFICATION {num}", bg=VIVID["amber"])
        txtNumero.config(state="normal"); txtNumero.delete(0, tk.END); txtNumero.insert(0, num); txtNumero.config(state="readonly")
        txtDate.delete(0, tk.END); txtDate.insert(0, date_v)
        txtClient.delete(0, tk.END); txtClient.insert(0, cli)
        txtRemise.delete(0, tk.END); txtRemise.insert(0, str(remise))
        txtPaye.delete(0, tk.END); txtPaye.insert(0, str(paye))
        comboPaiement.set(mode)
        txtObservation.delete(0, tk.END); txtObservation.insert(0, obs or "")
        cur.execute("SELECT produit_id, quantite, prix_achat, prix_vente, total, benefice_total, IFNULL(unite,'pièce') FROM detail_vente WHERE vente_id=?", (vente_id,))
        for pid, qte, pa, pv, tot, ben, unite in cur.fetchall():
            cur.execute("SELECT nom FROM produits WHERE id=?", (pid,)); nom=cur.fetchone()[0]
            panier.append({"id": pid, "nom": nom, "qte": float(qte), "unite": unite, "pa": pa, "pv": pv, "total": tot, "benef": ben})
            table_panier.insert("", tk.END, values=(pid, nom, f"{float(qte):.2f}", unite, f"{pv:.2f}", f"{tot:.0f}", f"{ben:.0f}"))
        calcul_totaux()

    def annuler_modification(): vider_panier()

    def supprimer_vente():
        if not table_hist.selection(): return
        vente_id=table_hist.item(table_hist.selection()[0])["values"][0]
        if not messagebox.askyesno("Supprimer", f"Supprimer vente {vente_id}?", parent=fenetre): return
        try:
            cur.execute("SELECT produit_id, quantite FROM detail_vente WHERE vente_id=?", (vente_id,))
            for pid, qte in cur.fetchall(): cur.execute("UPDATE produits SET stock=stock+? WHERE id=?", (float(qte), pid))
            cur.execute("DELETE FROM detail_vente WHERE vente_id=?", (vente_id,))
            cur.execute("DELETE FROM benefices WHERE vente_id=?", (vente_id,))
            cur.execute("DELETE FROM ventes WHERE id=?", (vente_id,))
            conn.commit(); charger_historique(); charger_produits()
            messagebox.showinfo("OK", "Supprimée", parent=fenetre)
        except Exception as e: conn.rollback(); messagebox.showerror("Erreur", str(e), parent=fenetre)

    import os, subprocess, tempfile
    def generer_image_ticket(vente_id_param):
        cur.execute("SELECT numero_facture, date_vente, client, montant, remise, montant_paye, reste FROM ventes WHERE id=?", (vente_id_param,))
        num, date_v, client, montant, remise, paye, reste = cur.fetchone()
        cur.execute("SELECT p.nom, dv.quantite, dv.unite, dv.prix_vente, dv.total FROM detail_vente dv JOIN produits p ON p.id=dv.produit_id WHERE vente_id=?", (vente_id_param,))
        details=cur.fetchall()
        qr_data=f"{num}|{client}|{date_v}|{montant}FBu"
        qr_img=None
        if QR_OK:
            qr=qrcode.QRCode(box_size=10, border=1); qr.add_data(qr_data); qr.make(fit=True)
            qr_img=qr.make_image(fill_color="black", back_color="white").convert("RGB")
        WIDTH=384
        lines=[ "BOUTIQUE GESTION PRO", "="*32, f"FACT: {num}", f"DATE: {date_v}", f"CLIENT: {client[:22]}", "-"*32, f"{'ARTICLE':<12}{'QTE':>6} {'TOTAL':>10}", "-"*32]
        for nom,qte,unite,pv,tot in details:
            lines.append(f"{str(nom)[:12]:<12}{float(qte):.2f} {str(unite)[:3]:<2}{float(tot):.0f}")
        lines.append("-"*32)
        if float(remise or 0)>0: lines.append(f"Remise: {float(remise):.0f}")
        lines.append(f"TOTAL: {float(montant):.0f} FBu")
        if float(paye or 0)>0:
            lines.append(f"PAYE: {float(paye):.0f}"); lines.append(f"RESTE: {float(reste):.0f}")
        lines.append("="*32); lines.append("Merci!")
        try: font=ImageFont.truetype("consola.ttf", 20)
        except: font=ImageFont.load_default()
        try: font_small=ImageFont.truetype("consola.ttf", 14)
        except: font_small=ImageFont.load_default()
        line_h=24; text_h=len(lines)*line_h+20; qr_h=210 if qr_img else 0; total_h=text_h+qr_h+40
        img=Image.new("RGB", (WIDTH, total_h), "white"); draw=ImageDraw.Draw(img)
        y=10
        for i,line in enumerate(lines):
            if i==0: draw.text((WIDTH//2, y), line, font=font, fill="black", anchor="mt")
            else: draw.text((10, y), line, font=font, fill="black")
            y+=line_h
        if qr_img:
            qr_img=qr_img.resize((180,180)); img.paste(qr_img, ((WIDTH-180)//2, y+5)); y+=190
            draw.text((WIDTH//2, y), num, font=font_small, fill="black", anchor="mt")
        final_path=os.path.join(tempfile.gettempdir(), f"ticket_{vente_id_param}.png")
        img.save(final_path, dpi=(203,203))
        return final_path

    def print_direct_58mm(vente_id_param):
        try:
            path=generer_image_ticket(vente_id_param)
            if sys.platform=="win32": os.startfile(path, "print")
            else: subprocess.Popen(["lp", "-o", "media=Custom.58x200mm", path])
            messagebox.showinfo("Impression", "Ticket + QR envoyé 58mm ✓", parent=fenetre); return True
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=fenetre); return False

    def print_direct_58mm_from_selection():
        if not table_hist.selection(): messagebox.showwarning("Choix", "Sélectionne une vente", parent=fenetre); return
        vente_id=table_hist.item(table_hist.selection()[0])["values"][0]
        print_direct_58mm(vente_id)

    def imprimer_ticket_qr_direct(vente_id_param=None):
        if vente_id_param is None:
            if not table_hist.selection(): messagebox.showwarning("Choix", "Sélectionne une vente", parent=fenetre); return
            vente_id_param=table_hist.item(table_hist.selection()[0])["values"][0]
        path=generer_image_ticket(vente_id_param)
        top=tk.Toplevel(fenetre); top.title(f"Aperçu {vente_id_param}"); top.geometry("400x750"); top.configure(bg="white")
        img=Image.open(path); preview=img.resize((360, int(360*img.height/img.width)))
        photo=ImageTk.PhotoImage(preview)
        tk.Label(top, image=photo, bg="white").pack(padx=10, pady=10)
        top.image=photo
        tk.Button(top, text="IMPRIMER 58mm", bg="#0F172A", fg="white", font=("Arial", 12, "bold"), pady=12, command=lambda: print_direct_58mm(vente_id_param)).pack(fill="x", padx=20, pady=10)

    comboProduit.bind("<<ComboboxSelected>>", on_produit_select)
    txtRechercheProd.bind("<KeyRelease>", filtrer_produits)
    txtPrixVente.bind("<KeyRelease>", check_prix_modifie)
    txtRemise.bind("<KeyRelease>", calcul_reste)
    txtPaye.bind("<KeyRelease>", calcul_reste)
    txtRechercheHist.bind("<KeyRelease>", filtrer_historique)
    table_hist.bind("<Double-1>", lambda e: charger_vente_pour_modif())

    txtNumero.config(state="normal"); txtNumero.insert(0, generer_numero_facture()); txtNumero.config(state="readonly")
    charger_produits(); charger_historique()

    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_ventes()