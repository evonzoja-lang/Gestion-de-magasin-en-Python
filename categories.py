import sys, os, shutil, sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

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

def lancer_categories(parent=None):
    try:
        db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
        if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
            shutil.copy2(db_exe, DB_PATH)
    except: pass

    from database import conn, cur

    BG = "#F8FAFC"
    CARD = "#FFFFFF"
    BORDER = "#E2E8F0"
    TEXT_MAIN = "#0F172A"
    TEXT_SOFT = "#64748B"
    SIDEBAR_BG = "#0F172A"
    VIVID = {"blue":"#2563EB","emerald":"#059669","amber":"#D97706","violet":"#7C3AED","rose":"#E11D48","cyan":"#0891B2"}

    try:
        cur.execute("ALTER TABLE categories ADD COLUMN description TEXT")
        conn.commit()
    except: pass
    try:
        cur.execute("ALTER TABLE categories ADD COLUMN color TEXT DEFAULT '#2563EB'")
        conn.commit()
    except: pass

    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Catégories - Gestion Bénéfices Pro")
    fenetre.geometry("1100x700")
    fenetre.configure(bg=BG)
    if not parent:
        fenetre.state('zoomed')

    def on_closing():
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview", background=CARD, foreground=TEXT_MAIN, rowheight=42, fieldbackground=CARD, font=("Segoe UI", 10), borderwidth=0)
    style.configure("Treeview.Heading", background="#F1F5F9", foreground=TEXT_MAIN, font=("Segoe UI", 10, "bold"), padding=10)
    style.map("Treeview", background=[("selected", "#EFF6FF")], foreground=[("selected", TEXT_MAIN)])

    head = tk.Frame(fenetre, bg=SIDEBAR_BG, height=72)
    head.pack(fill="x")
    tk.Label(head, text="📂 GESTION DES CATÉGORIES", font=("Segoe UI", 16, "bold"), bg=SIDEBAR_BG, fg="white").pack(side="left", padx=24, pady=18)
    tk.Label(head, text=datetime.now().strftime("%d/%m/%Y"), font=("Segoe UI", 10), bg=SIDEBAR_BG, fg="#94A3B8").pack(side="right", padx=24)

    top_frame = tk.Frame(fenetre, bg=BG)
    top_frame.pack(fill="x", padx=20, pady=12)

    def carte(parent, titre, couleur, icon=""):
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        tk.Frame(card, bg=couleur, height=4).pack(fill="x", side="top")
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="both", padx=18, pady=14)
        tk.Label(inner, text=f"{icon} {titre.upper()}", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w")
        lbl = tk.Label(inner, text="0", font=("Segoe UI", 24, "bold"), bg=CARD, fg=TEXT_MAIN)
        lbl.pack(anchor="w", pady=(6,0))
        sub = tk.Label(inner, text="", font=("Segoe UI", 8), bg=CARD, fg=TEXT_SOFT)
        sub.pack(anchor="w")
        return card, lbl, sub

    c1, lblTotalCat, sub1 = carte(top_frame, "Total Catégories", VIVID["blue"], "📦")
    c1.pack(side="left", fill="both", expand=True, padx=(0,6))
    c2, lblTotalProd, sub2 = carte(top_frame, "Produits Liés", VIVID["emerald"], "🔗")
    c2.pack(side="left", fill="both", expand=True, padx=6)
    c3, lblVide, sub3 = carte(top_frame, "Catégories Vides", VIVID["amber"], "⚠")
    c3.pack(side="left", fill="both", expand=True, padx=(6,0))
    sub1.config(text="Toutes confondues")
    sub2.config(text="En stock")
    sub3.config(text="À remplir")

    form_frame = tk.Frame(fenetre, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    form_frame.pack(fill="x", padx=20, pady=10)

    form_inner = tk.Frame(form_frame, bg=CARD)
    form_inner.pack(fill="x", padx=16, pady=14)

    tk.Label(form_inner, text="Nom *", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).grid(row=0, column=0, sticky="w", padx=5)
    txtNom = tk.Entry(form_inner, width=30, font=("Segoe UI", 11), bg="#F8FAFC", bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
    txtNom.grid(row=0, column=1, padx=10, ipady=8)

    tk.Label(form_inner, text="Description", font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).grid(row=0, column=2, sticky="w", padx=15)
    txtDesc = tk.Entry(form_inner, width=38, font=("Segoe UI", 11), bg="#F8FAFC", bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
    txtDesc.grid(row=0, column=3, padx=10, ipady=8)

    def btn(parent, text, bg, fg, cmd):
        return tk.Button(parent, text=text, bg=bg, fg=fg, font=("Segoe UI", 10, "bold"), bd=0, padx=18, pady=9, cursor="hand2", command=cmd)

    btns = tk.Frame(form_inner, bg=CARD)
    btns.grid(row=0, column=4, padx=20)

    search_frame = tk.Frame(fenetre, bg=BG)
    search_frame.pack(fill="x", padx=20, pady=(5,0))
    tk.Label(search_frame, text="🔍 Filtrer :", bg=BG, font=("Segoe UI", 10, "bold"), fg=TEXT_SOFT).pack(side="left")
    txtRecherche = tk.Entry(search_frame, width=36, font=("Segoe UI", 11), bg=CARD, bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
    txtRecherche.pack(side="left", padx=10, ipady=7)
    tk.Label(search_frame, text="Double-clic pour éditer", bg=BG, font=("Segoe UI", 8), fg="#94A3B8").pack(side="right")

    table_frame = tk.Frame(fenetre, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    table_frame.pack(fill="both", expand=True, padx=20, pady=12)

    colonnes = ("ID", "Nom", "Nb Produits", "Description")
    table = ttk.Treeview(table_frame, columns=colonnes, show="headings", height=18)
    for c in colonnes: table.heading(c, text=c)
    table.column("ID", width=70, anchor="center")
    table.column("Nom", width=260)
    table.column("Nb Produits", width=130, anchor="center")
    table.column("Description", width=420)

    scroll = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    table.pack(side="left", fill="both", expand=True, padx=10, pady=10)
    scroll.pack(side="right", fill="y")

    def charger():
        table.delete(*table.get_children())
        mot = f"%{txtRecherche.get().strip()}%"
        cur.execute("""
            SELECT c.id, c.nom, c.description,
                   (SELECT COUNT(*) FROM produits p WHERE p.categorie = c.id) as nb_prod
            FROM categories c
            WHERE c.nom LIKE? OR c.description LIKE?
            ORDER BY c.nom
        """, (mot, mot))
        rows = cur.fetchall()
        total_prod = 0; vides = 0
        for id_, nom, desc, nb in rows:
            total_prod += nb or 0
            if (nb or 0)==0: vides+=1
            table.insert("", tk.END, values=(id_, nom, nb or 0, desc or ""), tags=("vide" if (nb or 0)==0 else "ok",))
        table.tag_configure("vide", foreground=VIVID["amber"])
        table.tag_configure("ok", foreground=TEXT_MAIN)
        lblTotalCat.config(text=str(len(rows)))
        lblTotalProd.config(text=str(total_prod))
        lblVide.config(text=str(vides))
        sub3.config(text=f"{vides} à remplir" if vides else "Tout est lié ✓")

    def vider():
        txtNom.delete(0, tk.END)
        txtDesc.delete(0, tk.END)
        table.selection_remove(table.selection())
        txtNom.focus()

    def ajouter():
        nom = txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Champs", "Le nom est obligatoire", parent=fenetre)
            txtNom.focus()
            return
        if len(nom) < 2:
            messagebox.showwarning("Trop court", "2 caractères minimum", parent=fenetre)
            return
        try:
            cur.execute("INSERT INTO categories (nom, description) VALUES (?,?)", (nom, txtDesc.get().strip()))
            conn.commit()
            vider(); charger()
            messagebox.showinfo("Succès", f"Catégorie '{nom}' ajoutée ✓", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", f"La catégorie '{nom}' existe déjà", parent=fenetre)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    def selection(event):
        if not table.selection(): return
        vals = table.item(table.selection()[0])["values"]
        txtNom.delete(0, tk.END); txtNom.insert(0, vals[1])
        txtDesc.delete(0, tk.END); txtDesc.insert(0, vals[3])

    def modifier():
        if not table.selection():
            messagebox.showwarning("Sélection", "Sélectionne une catégorie", parent=fenetre)
            return
        id_ = table.item(table.selection()[0])["values"][0]
        nom = txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Champs", "Nom obligatoire", parent=fenetre); return
        try:
            cur.execute("UPDATE categories SET nom=?, description=? WHERE id=?", (nom, txtDesc.get().strip(), id_))
            conn.commit()
            charger()
            messagebox.showinfo("Succès", "Catégorie modifiée ✓", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Ce nom existe déjà", parent=fenetre)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    def supprimer():
        if not table.selection(): return
        vals = table.item(table.selection()[0])["values"]
        id_, nom, nb_prod = vals[0], vals[1], vals[2]
        if nb_prod > 0:
            messagebox.showerror("Bloqué", f"Impossible de supprimer '{nom}'\nElle contient {nb_prod} produit(s).\nDéplace d'abord les produits.", parent=fenetre)
            return
        if not messagebox.askyesno("Confirmer", f"Supprimer définitivement '{nom}'?", icon="warning", parent=fenetre):
            return
        try:
            cur.execute("DELETE FROM categories WHERE id=?", (id_,))
            conn.commit()
            charger(); vider()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=fenetre)

    btn(btns, "＋ Ajouter", VIVID["emerald"], "white", lambda: ajouter()).pack(side="left", padx=4)
    btn(btns, "✎ Modifier", VIVID["blue"], "white", lambda: modifier()).pack(side="left", padx=4)
    btn(btns, "🗑", "#FFF1F2", VIVID["rose"], lambda: supprimer()).pack(side="left", padx=4)
    btn(btns, "↺", "#F1F5F9", TEXT_SOFT, lambda: vider()).pack(side="left", padx=4)

    txtRecherche.bind("<KeyRelease>", lambda e: charger())
    table.bind("<<TreeviewSelect>>", selection)
    table.bind("<Double-1>", lambda e: txtNom.focus())

    charger()
    vider()
    if not parent:
        fenetre.mainloop()

if __name__ == '__main__':
    lancer_categories()