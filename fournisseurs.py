import sys, os, sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

def get_writable_dir():
    if os.name == 'nt':
        appdata = os.getenv('APPDATA')
        if appdata:
            path = os.path.join(appdata, "GestionMagasin")
            try:
                os.makedirs(path, exist_ok=True)
                return path
            except: pass
    return os.path.dirname(os.path.abspath(__file__))

DATA_DIR = get_writable_dir()
DB_PATH = os.path.join(DATA_DIR, "gestion_benefices.db")

BG = "#F8FAFC"
CARD = "#FFFFFF"
BORDER = "#E2E8F0"
TEXT_MAIN = "#0F172A"
TEXT_SOFT = "#64748B"
SIDEBAR_BG = "#0F172A"
VIVID = {"blue":"#2563EB","emerald":"#059669","amber":"#D97706","violet":"#7C3AED","rose":"#E11D48","cyan":"#0891B2"}

def lancer_fournisseurs(parent=None):
    fenetre = tk.Toplevel(parent) if parent else tk.Tk()
    fenetre.title("Fournisseurs - Gestion Bénéfices Pro")
    fenetre.geometry("1200x700")
    fenetre.configure(bg=BG)
    if not parent:
        fenetre.state('zoomed')

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS fournisseurs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT NOT NULL UNIQUE,
        telephone TEXT, email TEXT, adresse TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview", background=CARD, foreground=TEXT_MAIN, rowheight=38, fieldbackground=CARD, font=("Segoe UI", 10), borderwidth=0)
    style.configure("Treeview.Heading", background="#F1F5F9", foreground=TEXT_MAIN, font=("Segoe UI", 10, "bold"), padding=10)
    style.map("Treeview", background=[("selected", "#EFF6FF")], foreground=[("selected", TEXT_MAIN)])

    head = tk.Frame(fenetre, bg=SIDEBAR_BG, height=72)
    head.pack(fill="x")
    tk.Label(head, text="🏢 GESTION DES FOURNISSEURS", font=("Segoe UI", 16, "bold"), bg=SIDEBAR_BG, fg="white").pack(side="left", padx=24, pady=18)
    tk.Label(head, text=f"{datetime.now().strftime('%d/%m/%Y')}", font=("Segoe UI", 10), bg=SIDEBAR_BG, fg="#94A3B8").pack(side="right", padx=24)

    body = tk.Frame(fenetre, bg=BG)
    body.pack(fill="both", expand=True, padx=20, pady=20)

    left = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=380)
    left.pack(side="left", fill="y", padx=(0,12))
    left.pack_propagate(False)
    tk.Label(left, text="INFORMATIONS FOURNISSEUR", font=("Segoe UI", 11, "bold"), bg=CARD, fg=TEXT_MAIN).pack(anchor="w", padx=20, pady=(20,15))

    def field(parent_frame, label):
        tk.Label(parent_frame, text=label.upper(), font=("Segoe UI", 9, "bold"), bg=CARD, fg=TEXT_SOFT).pack(anchor="w", padx=20, pady=(10,4))
        entry = tk.Entry(parent_frame, font=("Segoe UI", 11), bg="#F8FAFC", fg=TEXT_MAIN, bd=0, highlightbackground=BORDER, highlightthickness=1, relief="flat")
        entry.pack(fill="x", padx=20, ipady=8)
        return entry

    txtNom = field(left, "Nom *")
    txtTelephone = field(left, "Téléphone")
    txtEmail = field(left, "Email")
    txtAdresse = field(left, "Adresse")

    btn_wrap = tk.Frame(left, bg=CARD)
    btn_wrap.pack(fill="x", padx=20, pady=20)

    right = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    right.pack(side="left", fill="both", expand=True)

    top_right = tk.Frame(right, bg=CARD)
    top_right.pack(fill="x", padx=16, pady=14)
    tk.Label(top_right, text="Liste des fournisseurs", font=("Segoe UI", 12, "bold"), bg=CARD, fg=TEXT_MAIN).pack(side="left")
    lbl_count = tk.Label(top_right, text="", font=("Segoe UI", 9), bg="#EFF6FF", fg=VIVID["blue"], padx=10, pady=4)
    lbl_count.pack(side="left", padx=12)

    search_wrap = tk.Frame(top_right, bg=CARD)
    search_wrap.pack(side="right")
    tk.Label(search_wrap, text="🔍", font=("Segoe UI", 11), bg=CARD).pack(side="left", padx=4)
    txtRecherche = tk.Entry(search_wrap, font=("Segoe UI", 11), bg="#F8FAFC", bd=0, width=28, highlightbackground=BORDER, highlightthickness=1, relief="flat")
    txtRecherche.pack(side="left", ipady=6, padx=4)

    table_frame = tk.Frame(right, bg=CARD)
    table_frame.pack(fill="both", expand=True, padx=12, pady=(0,12))
    cols = ("ID", "Nom", "Téléphone", "Email", "Adresse")
    table = ttk.Treeview(table_frame, columns=cols, show="headings")
    table.heading("ID", text="ID"); table.column("ID", width=50, anchor="center")
    table.heading("Nom", text="Nom"); table.column("Nom", width=200)
    table.heading("Téléphone", text="Téléphone"); table.column("Téléphone", width=140, anchor="center")
    table.heading("Email", text="Email"); table.column("Email", width=220)
    table.heading("Adresse", text="Adresse"); table.column("Adresse", width=260)
    scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll_y.set)
    table.pack(side="left", fill="both", expand=True)
    scroll_y.pack(side="right", fill="y")

    # --- CORRECTION PRINCIPALE ---
    selected = {"id": None, "nom": ""}

    def clear_entries():
        for e in [txtNom, txtTelephone, txtEmail, txtAdresse]:
            e.delete(0, tk.END)

    def vider():
        clear_entries()
        selected["id"] = None
        selected["nom"] = ""
        try: table.selection_remove(table.selection())
        except: pass
        txtNom.focus()

    def charger():
        table.delete(*table.get_children())
        cur.execute("SELECT id, nom, telephone, email, adresse FROM fournisseurs ORDER BY nom ASC")
        for row in cur.fetchall():
            table.insert("", tk.END, values=row)
        cur.execute("SELECT COUNT(*) FROM fournisseurs")
        lbl_count.config(text=f"{cur.fetchone()[0]} fournisseurs")

    def ajouter():
        nom = txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Validation", "Nom obligatoire.", parent=fenetre); return
        try:
            cur.execute("INSERT INTO fournisseurs (nom, telephone, email, adresse) VALUES (?,?,?,?)",
                        (nom, txtTelephone.get().strip(), txtEmail.get().strip(), txtAdresse.get().strip()))
            conn.commit(); charger(); vider()
            messagebox.showinfo("Succès", f"'{nom}' ajouté", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", f"'{nom}' existe déjà.", parent=fenetre)

    def modifier():
        if selected["id"] is None:
            messagebox.showwarning("Sélection", "Clique d'abord sur un fournisseur dans la table", parent=fenetre); return
        nom = txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Validation", "Nom obligatoire.", parent=fenetre); return
        try:
            cur.execute("UPDATE fournisseurs SET nom=?, telephone=?, email=?, adresse=? WHERE id=?",
                        (nom, txtTelephone.get().strip(), txtEmail.get().strip(), txtAdresse.get().strip(), selected["id"]))
            conn.commit(); charger(); vider()
            messagebox.showinfo("Succès", "Modifié avec succès", parent=fenetre)
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Ce nom existe déjà", parent=fenetre)

    def supprimer():
        if selected["id"] is None:
            messagebox.showwarning("Sélection", "Clique d'abord sur un fournisseur", parent=fenetre); return
        if not messagebox.askyesno("Confirmer", f"Supprimer '{selected['nom']}'?", parent=fenetre): return
        try:
            cur.execute("DELETE FROM fournisseurs WHERE id=?", (selected["id"],))
            conn.commit(); charger(); vider()
        except Exception as e:
            messagebox.showerror("Bloqué", f"Fournisseur utilisé dans des achats", parent=fenetre)

    def selection(event):
        sel = table.selection()
        if not sel: return
        vals = table.item(sel[0])["values"]
        selected["id"] = vals[0]
        selected["nom"] = vals[1]
        clear_entries()
        txtNom.insert(0, vals[1] or "")
        txtTelephone.insert(0, vals[2] or "")
        txtEmail.insert(0, vals[3] or "")
        txtAdresse.insert(0, vals[4] or "")

    def rechercher(event=None):
        mot = txtRecherche.get().strip()
        table.delete(*table.get_children())
        if not mot:
            charger(); return
        cur.execute("SELECT id, nom, telephone, email, adresse FROM fournisseurs WHERE nom LIKE? OR telephone LIKE? OR email LIKE? ORDER BY nom", (f"%{mot}%", f"%{mot}%", f"%{mot}%"))
        for row in cur.fetchall():
            table.insert("", tk.END, values=row)

    def btn_pro(parent_frame, text, bg, fg, cmd):
        b = tk.Button(parent_frame, text=text, bg=bg, fg=fg, font=("Segoe UI", 10, "bold"), bd=0, padx=10, pady=10, cursor="hand2", command=cmd)
        b.pack(fill="x", pady=4)
        return b

    btn_pro(btn_wrap, "＋ Ajouter fournisseur", VIVID["emerald"], "white", ajouter)
    btn_pro(btn_wrap, "✎ Modifier sélection", VIVID["blue"], "white", modifier)
    btn_pro(btn_wrap, "🗑 Supprimer", "#FFF1F2", VIVID["rose"], supprimer)
    btn_pro(btn_wrap, "↺ Vider formulaire", "#F1F5F9", TEXT_SOFT, vider)

    table.bind("<<TreeviewSelect>>", selection)
    txtRecherche.bind("<KeyRelease>", rechercher)

    def on_closing():
        try: conn.close()
        except: pass
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)

    charger()
    if not parent:
        fenetre.mainloop()

if __name__ == "__main__":
    lancer_fournisseurs()