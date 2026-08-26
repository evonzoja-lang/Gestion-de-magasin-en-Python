import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3, hashlib, os, json
from datetime import datetime
import shutil, sys

try:
    import protection
    protection.proteger()
except: pass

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
DB = DB_PATH

def lancer_utilisateurs(parent=None):

    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    BG="#F8FAFC"; CARD="#FFFFFF"; BORDER="#E2E8F0"; TEXT_MAIN="#0F172A"; TEXT_SOFT="#64748B"
    VIVID={"blue":"#2563EB","emerald":"#059669","rose":"#E11D48","amber":"#D97706"}

    def hash_password(pw):
        salt=os.urandom(16).hex()
        return f"{salt}${hashlib.sha256((salt+pw).encode()).hexdigest()}"

    MODULES = ["produits","categories","fournisseurs","achats","ventes","benefices","rapports","utilisateurs"]

    fenetre=tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Gestion Utilisateurs - Admin")
    fenetre.geometry("1150x680")
    fenetre.configure(bg=BG)
    if not parent:
        fenetre.state('zoomed')

    style=ttk.Style(); style.theme_use("clam")
    style.configure("Treeview", rowheight=38, font=("Segoe UI",10))
    style.configure("Treeview.Heading", font=("Segoe UI",10,"bold"))

    selected_id = None

    head=tk.Frame(fenetre, bg="#0F172A", height=65)
    head.pack(fill="x")
    tk.Label(head, text="👥 GESTION DES UTILISATEURS", font=("Segoe UI",15,"bold"), bg="#0F172A", fg="white").pack(side="left", padx=20, pady=15)
    tk.Label(head, text="Admin uniquement", font=("Segoe UI",9), bg="#1E293B", fg="#38BDF8", padx=10, pady=4).pack(side="right", padx=20)

    body=tk.Frame(fenetre, bg=BG)
    body.pack(fill="both", expand=True, padx=20, pady=15)

    left_container = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=380)
    left_container.pack(side="left", fill="y", padx=(0,12))
    left_container.pack_propagate(False)

    canvas_left = tk.Canvas(left_container, bg=CARD, highlightthickness=0)
    scroll_left = tk.Scrollbar(left_container, orient="vertical", command=canvas_left.yview)
    canvas_left.configure(yscrollcommand=scroll_left.set)

    scroll_left.pack(side="right", fill="y")
    canvas_left.pack(side="left", fill="both", expand=True)

    left = tk.Frame(canvas_left, bg=CARD)
    win_left = canvas_left.create_window((0,0), window=left, anchor="nw")

    def update_scroll_left(event=None):
        canvas_left.configure(scrollregion=canvas_left.bbox("all"))
        canvas_left.itemconfig(win_left, width=canvas_left.winfo_width())

    left.bind("<Configure>", update_scroll_left)
    canvas_left.bind("<Configure>", update_scroll_left)

    tk.Label(left, text="FICHE UTILISATEUR", font=("Segoe UI",11,"bold"), bg=CARD, fg=TEXT_MAIN).pack(anchor="w", padx=18, pady=(15,10))

    def field(parent, label):
        tk.Label(parent, text=label, font=("Segoe UI",9,"bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=18, pady=(10,2))
        e=tk.Entry(parent, font=("Segoe UI",11), bg="#F8FAFC", bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
        e.pack(fill="x", padx=18, ipady=8)
        return e

    txtNom=field(left, "Nom complet *")
    txtUsername=field(left, "Username *")
    txtPhone=field(left, "Téléphone")
    txtPass=field(left, "Mot de passe (laisser vide pour garder)")

    tk.Label(left, text="Rôle *", font=("Segoe UI",9,"bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=18, pady=(10,2))
    comboRole=ttk.Combobox(left, values=["Admin","Vendeur","Gestionnaire"], state="readonly", font=("Segoe UI",11))
    comboRole.pack(fill="x", padx=18, pady=2)
    comboRole.set("Vendeur")

    tk.Label(left, text="Permissions", font=("Segoe UI",9,"bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=18, pady=(12,5))
    perm_frame=tk.Frame(left, bg=CARD)
    perm_frame.pack(fill="x", padx=18)
    vars_perm={}
    for mod in MODULES:
        var=tk.BooleanVar(value=True)
        tk.Checkbutton(perm_frame, text=mod.capitalize(), variable=var, font=("Segoe UI",9), bg=CARD, anchor="w").pack(anchor="w", pady=1)
        vars_perm[mod]=var

    def set_perms_from_role(e=None):
        role=comboRole.get()
        if role=="Admin":
            for v in vars_perm.values(): v.set(True)
        elif role=="Vendeur":
            for k,v in vars_perm.items(): v.set(k in ["produits","ventes","achats"])
        else:
            for k,v in vars_perm.items(): v.set(k not in ["utilisateurs","benefices"])

    comboRole.bind("<<ComboboxSelected>>", set_perms_from_role)

    btns=tk.Frame(left, bg=CARD)
    btns.pack(fill="x", padx=18, pady=15)
    def btn(t, bg, fg, cmd): return tk.Button(btns, text=t, bg=bg, fg=fg, font=("Segoe UI",10,"bold"), bd=0, padx=12, pady=9, cursor="hand2", command=cmd)

    def vider(clear_selection=True):
        nonlocal selected_id
        selected_id = None
        for e in [txtNom, txtUsername, txtPhone, txtPass]: e.delete(0, tk.END)
        comboRole.set("Vendeur")
        if clear_selection:
            try: table.selection_remove(table.selection())
            except: pass
        set_perms_from_role()

    def charger():
        table.delete(*table.get_children())
        conn=sqlite3.connect(DB); cur=conn.cursor()
        cur.execute("SELECT id, nom_complet, username, role, telephone, actif FROM utilisateurs ORDER BY role DESC, nom_complet")
        for row in cur.fetchall():
            actif="✅ Actif" if row[5]==1 else "❌ Bloqué"
            table.insert("", tk.END, values=(row[0], row[1], row[2], row[3], row[4] or "", actif))
        conn.close()

    def selection(e=None):
        nonlocal selected_id
        if not table.selection(): return
        vals=table.item(table.selection()[0])["values"]
        selected_id = vals[0]
        conn=sqlite3.connect(DB); cur=conn.cursor()
        cur.execute("SELECT nom_complet, username, telephone, role, permissions FROM utilisateurs WHERE id=?", (selected_id,))
        r=cur.fetchone(); conn.close()
        if not r: return
        vider(clear_selection=False)
        selected_id = vals[0]
        txtNom.insert(0, r[0]); txtUsername.insert(0, r[1]); txtPhone.insert(0, r[2] or ""); comboRole.set(r[3])
        try:
            perms=json.loads(r[4]) if r[4] and r[4]!="all" else {m:True for m in MODULES}
            if r[4]=="all": perms={m:True for m in MODULES}
            for k,v in perms.items():
                if k in vars_perm: vars_perm[k].set(bool(v))
        except: pass

    def ajouter():
        if not txtNom.get().strip() or not txtUsername.get().strip() or not txtPass.get().strip():
            messagebox.showwarning("Champs", "Nom, username et mot de passe obligatoires", parent=fenetre); return
        perms={k:v.get() for k,v in vars_perm.items()}
        perm_json="all" if all(perms.values()) else json.dumps(perms)
        try:
            conn=sqlite3.connect(DB); cur=conn.cursor()
            cur.execute("INSERT INTO utilisateurs (nom_complet, username, password, role, telephone, permissions) VALUES (?,?,?,?,?,?)",
                        (txtNom.get().strip(), txtUsername.get().strip().lower(), hash_password(txtPass.get().strip()), comboRole.get(), txtPhone.get().strip(), perm_json))
            conn.commit(); conn.close()
            charger(); vider()
            messagebox.showinfo("OK", "Utilisateur créé ✓", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Username existe déjà", parent=fenetre)
        except Exception as e: messagebox.showerror("Erreur", str(e), parent=fenetre)

    def modifier():
        nonlocal selected_id
        if selected_id is None:
            messagebox.showwarning("Choix", "Sélectionne un utilisateur dans la table", parent=fenetre); return
        if not txtNom.get().strip() or not txtUsername.get().strip():
            messagebox.showwarning("Champs", "Nom et username obligatoires", parent=fenetre); return
        perms={k:v.get() for k,v in vars_perm.items()}
        perm_json="all" if all(perms.values()) else json.dumps(perms)
        try:
            conn=sqlite3.connect(DB); cur=conn.cursor()
            if txtPass.get().strip():
                cur.execute("UPDATE utilisateurs SET nom_complet=?, username=?, password=?, role=?, telephone=?, permissions=? WHERE id=?",
                            (txtNom.get().strip(), txtUsername.get().strip().lower(), hash_password(txtPass.get().strip()), comboRole.get(), txtPhone.get().strip(), perm_json, selected_id))
            else:
                cur.execute("UPDATE utilisateurs SET nom_complet=?, username=?, role=?, telephone=?, permissions=? WHERE id=?",
                            (txtNom.get().strip(), txtUsername.get().strip().lower(), comboRole.get(), txtPhone.get().strip(), perm_json, selected_id))
            conn.commit(); conn.close()
            charger(); vider()
            messagebox.showinfo("OK", "Modifié ✓", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Username existe déjà", parent=fenetre)
        except Exception as e: messagebox.showerror("Erreur", str(e), parent=fenetre)

    def supprimer():
        nonlocal selected_id
        if selected_id is None:
            if not table.selection(): return
            selected_id = table.item(table.selection()[0])["values"][0]
        nom = txtNom.get() or "cet utilisateur"
        if not messagebox.askyesno("Supprimer", f"Supprimer {nom}?", parent=fenetre): return
        if selected_id==1: messagebox.showerror("Bloqué", "Impossible de supprimer l'admin principal", parent=fenetre); return
        conn=sqlite3.connect(DB); cur=conn.cursor()
        cur.execute("DELETE FROM utilisateurs WHERE id=?", (selected_id,)); conn.commit(); conn.close()
        charger(); vider()

    def toggle_actif():
        nonlocal selected_id
        if selected_id is None:
            if not table.selection(): return
            selected_id = table.item(table.selection()[0])["values"][0]
        conn=sqlite3.connect(DB); cur=conn.cursor()
        cur.execute("SELECT actif FROM utilisateurs WHERE id=?", (selected_id,))
        row=cur.fetchone()
        if not row: return
        actif=row[0]
        cur.execute("UPDATE utilisateurs SET actif=? WHERE id=?", (0 if actif==1 else 1, selected_id))
        conn.commit(); conn.close(); charger(); vider()

    btn("＋ Ajouter", VIVID["emerald"], "white", ajouter).pack(fill="x", pady=3)
    btn("✎ Modifier", VIVID["blue"], "white", modifier).pack(fill="x", pady=3)
    btn("🚫 Bloquer / Débloquer", VIVID["amber"], "white", toggle_actif).pack(fill="x", pady=3)
    btn("🗑 Supprimer", "#FFF1F2", VIVID["rose"], supprimer).pack(fill="x", pady=3)
    btn("↺ Vider", "#F1F5F9", TEXT_SOFT, vider).pack(fill="x", pady=3)

    right=tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    right.pack(side="left", fill="both", expand=True)

    top_r=tk.Frame(right, bg=CARD)
    top_r.pack(fill="x", padx=12, pady=10)
    tk.Label(top_r, text="Liste des utilisateurs", font=("Segoe UI",12,"bold"), bg=CARD).pack(side="left")
    tk.Label(top_r, text="Clique sur une ligne", font=("Segoe UI",9), bg=CARD, fg=TEXT_SOFT).pack(side="right")

    cols=("ID","Nom complet","Username","Rôle","Téléphone","Statut")
    table=ttk.Treeview(right, columns=cols, show="headings")
    for c in cols: table.heading(c, text=c)
    table.column("ID", width=50, anchor="center")
    table.column("Nom complet", width=200)
    table.column("Username", width=120)
    table.column("Rôle", width=110, anchor="center")
    table.column("Téléphone", width=120)
    table.column("Statut", width=100, anchor="center")
    table.pack(fill="both", expand=True, padx=10, pady=10)
    table.bind("<<TreeviewSelect>>", selection)
    table.bind("<Double-1>", selection)

    charger()
    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_utilisateurs()