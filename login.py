import tkinter as tk
from tkinter import messagebox
import sqlite3, hashlib, subprocess, sys, os, re, time, shutil
import licence

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_writable_dir():
    if os.name == 'nt':
        appdata = os.getenv('APPDATA')
        if appdata:
            path = os.path.join(appdata, "GestionMagasin")
            os.makedirs(path, exist_ok=True)
            return path
    return get_base_dir()

BASE_DIR = get_base_dir()
DATA_DIR = get_writable_dir()
DB_PATH = os.path.join(DATA_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(DATA_DIR, "session.txt")

try:
    db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
    if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
        shutil.copy2(db_exe, DB_PATH)
except: pass

def format_cle_25(text):
    clean = re.sub(r'[^A-Z0-9]', '', text.upper())[:25]
    return "-".join([clean[i:i+5] for i in range(0, len(clean), 5)])

def fenetre_activation(parent=None, mode_blocage=False, current_msg="", current_mid=""):
    win = tk.Toplevel() if parent else tk.Tk()
    win.title("Activation Licence")
    win.geometry("620x560")
    win.configure(bg="#0F172A")
    win.resizable(False, False)
    win.grab_set()
    win.update_idletasks()
    w, h = 620, 560
    x = (win.winfo_screenwidth()//2) - (w//2)
    y = (win.winfo_screenheight()//2) - (h//2)
    win.geometry(f"{w}x{h}+{x}+{y}")

    tk.Label(win, text="🔑 ACTIVATION LICENCE" if not mode_blocage else "🔒 LICENCE REQUISE",
             font=("Segoe UI Black", 18), bg="#0F172A", fg="#10B981" if not mode_blocage else "#EF4444").pack(pady=(25,10))
    tk.Label(win, text=current_msg, font=("Segoe UI", 10), bg="#0F172A", fg="#CBD5E1", wraplength=560).pack(pady=5, padx=20)

    tk.Label(win, text="ID Unique de ce PC :", font=("Segoe UI", 9, "bold"), bg="#0F172A", fg="#94A3B8").pack(pady=(15,5))
    frame_id = tk.Frame(win, bg="#1E293B")
    frame_id.pack(padx=20, fill="x")
    txt_id = tk.Entry(frame_id, font=("Consolas", 11, "bold"), bg="#1E293B", fg="#38BDF8", bd=0, justify="center")
    txt_id.pack(fill="x", ipady=12, padx=10)
    txt_id.insert(0, current_mid)
    txt_id.config(state="readonly")

    def copier_id():
        win.clipboard_clear()
        win.clipboard_append(current_mid)
        messagebox.showinfo("Copié", f"ID PC copié:\n{current_mid}")

    tk.Button(win, text="📋 Copier ID PC", bg="#1E293B", fg="white", bd=0, padx=15, pady=8, cursor="hand2", command=copier_id).pack(pady=8)

    tk.Label(win, text="Colle ta clé:", font=("Segoe UI", 9, "bold"), bg="#0F172A", fg="white").pack(anchor="w", padx=20, pady=(12,5))
    frame_cle = tk.Frame(win, bg="#F8FAFC", highlightbackground="#10B981", highlightthickness=2)
    frame_cle.pack(fill="x", padx=20)
    txt_cle = tk.Entry(frame_cle, font=("Consolas", 13, "bold"), bg="#F8FAFC", fg="#0F172A", bd=0, justify="center")
    txt_cle.pack(fill="x", ipady=14, padx=10)
    txt_cle.focus()

    placeholder = "XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"
    txt_cle.insert(0, placeholder)
    txt_cle.config(fg="#94A3B8")

    def on_focus_in(e):
        if txt_cle.get() == placeholder:
            txt_cle.delete(0, tk.END)
            txt_cle.config(fg="#0F172A")
    def on_focus_out(e):
        if not txt_cle.get().strip():
            txt_cle.insert(0, placeholder)
            txt_cle.config(fg="#94A3B8")
    is_formatting=False
    def on_key_release(e):
        nonlocal is_formatting
        if is_formatting: return
        cur = txt_cle.get()
        if cur == placeholder: return
        is_formatting=True
        fmt = format_cle_25(cur)
        if fmt!=cur:
            txt_cle.delete(0,tk.END)
            txt_cle.insert(0,fmt)
        is_formatting=False
    txt_cle.bind("<FocusIn>", on_focus_in)
    txt_cle.bind("<FocusOut>", on_focus_out)
    txt_cle.bind("<KeyRelease>", on_key_release)

    def activer():
        cle = txt_cle.get().strip()
        if not cle or cle == placeholder:
            messagebox.showwarning("Clé", "Entre une clé"); return
        ok, msg = licence.activer_licence(cle)
        if ok:
            messagebox.showinfo("Succès", msg)
            win.destroy()
        else:
            messagebox.showerror("Erreur", msg)

    tk.Button(win, text="✅ Activer Maintenant", bg="#10B981", fg="white", font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=14, cursor="hand2", command=activer).pack(fill="x", padx=20, pady=18)
    if not mode_blocage:
        tk.Button(win, text="Continuer en essai", bg="#334155", fg="white", bd=0, padx=15, pady=8, cursor="hand2", command=win.destroy).pack()
    else:
        tk.Button(win, text="Quitter", bg="#EF4444", fg="white", bd=0, padx=15, pady=8, cursor="hand2", command=win.destroy).pack()
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        win.mainloop()
    win.wait_window()

def verify_password(stored, password):
    try:
        salt, hashed = stored.split("$")
        return hashlib.sha256((salt + password).encode()).hexdigest() == hashed
    except: return False

def lancer_login():
    # Vérif licence UNE SEULE FOIS ici
    v, msg, jours, mid = licence.verifier_licence()

    if not v:
        fenetre_activation(mode_blocage=True, current_msg=msg, current_mid=mid)
        v, msg, jours, mid = licence.verifier_licence()
        if not v:
            return

    # --- Fenêtre login ---
    BG="#0F172A"; CARD="#FFFFFF"; TEXT_MAIN="#0F172A"
    fenetre = tk.Tk()
    fenetre.title("Connexion - Gestion Magasin")
    fenetre.geometry("980x580")
    fenetre.configure(bg=BG)
    fenetre.resizable(False, False)
    fenetre.update_idletasks()
    w, h = 980, 580
    x = (fenetre.winfo_screenwidth()//2) - (w//2)
    y = (fenetre.winfo_screenheight()//2) - (h//2)
    fenetre.geometry(f"{w}x{h}+{x}+{y}")

    left = tk.Frame(fenetre, bg="#0F172A", width=400)
    left.pack(side="left", fill="y"); left.pack_propagate(False)
    tk.Label(left, text="GESTION DE", font=("Segoe UI Black", 32), bg="#0F172A", fg="white").pack(pady=(60,0))
    tk.Label(left, text="MAGASIN", font=("Segoe UI Black", 32), bg="#0F172A", fg="#38BDF8").pack()

    couleur_lic = "#10B981" if jours > 5 else "#F59E0B" if jours > 0 else "#EF4444"
    lbl_status = tk.Label(left, text=msg, font=("Segoe UI", 8, "bold"), bg="#1E293B", fg=couleur_lic, wraplength=360)
    lbl_status.pack(pady=10, padx=15, ipady=8)

    # closure pour refresh
    def ouvrir_activation():
        fenetre_activation(parent=None, mode_blocage=False, current_msg=msg, current_mid=mid)
        nv, nmsg, njours, nmid = licence.verifier_licence()
        coul = "#10B981" if njours > 5 else "#F59E0B" if njours > 0 else "#EF4444"
        lbl_status.config(text=nmsg, fg=coul)
        lbl_id_bottom.config(text=f"ID: {nmid}")

    tk.Button(left, text="🔑 Activer Licence par ID PC", bg="#10B981", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=15, pady=10, cursor="hand2", command=ouvrir_activation).pack(pady=15)
    lbl_id_bottom = tk.Label(left, text=f"ID: {mid}", font=("Consolas", 8, "bold"), bg="#0F172A", fg="#38BDF8", wraplength=380, justify="center")
    lbl_id_bottom.pack(side="bottom", pady=10, padx=10)

    right = tk.Frame(fenetre, bg=CARD)
    right.pack(side="left", fill="both", expand=True)
    tk.Label(right, text="Connexion", font=("Segoe UI", 22, "bold"), bg=CARD, fg=TEXT_MAIN).pack(anchor="w", padx=40, pady=(30,5))

    def field(parent, label, is_pass=False):
        tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg="#475569").pack(anchor="w", padx=40, pady=(15,5))
        frame = tk.Frame(parent, bg=CARD); frame.pack(fill="x", padx=40)
        entry = tk.Entry(frame, font=("Segoe UI", 12), bg="#F8FAFC", fg=TEXT_MAIN, bd=0, show="•" if is_pass else "", highlightbackground="#E2E8F0", highlightthickness=1)
        entry.pack(side="left", fill="x", expand=True, ipady=12)
        if is_pass:
            def toggle():
                if entry.cget("show") == "": entry.config(show="•"); btn_eye.config(text="👁")
                else: entry.config(show=""); btn_eye.config(text="🙈")
            btn_eye = tk.Button(frame, text="👁", bg="#F8FAFC", bd=0, cursor="hand2", command=toggle)
            btn_eye.pack(side="right", fill="y")
        return entry

    txtUser = field(right, "Nom d'utilisateur")
    txtPass = field(right, "Mot de passe", True)
    lbl_error = tk.Label(right, text="", font=("Segoe UI", 9, "bold"), bg=CARD, fg="#E11D48")
    lbl_error.pack(anchor="w", padx=40, pady=10)

    def se_connecter(event=None):
        username = txtUser.get().strip()
        password = txtPass.get().strip()
        if not username or not password:
            lbl_error.config(text="⚠ Remplis tous les champs"); return
        if not os.path.exists(DB_PATH):
            try: import database
            except:
                lbl_error.config(text="Base introuvable"); return
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT id, nom_complet, username, password, role, actif FROM utilisateurs WHERE username=?", (username,))
        row = cur.fetchone(); conn.close()
        if not row:
            lbl_error.config(text="❌ Utilisateur introuvable"); return
        if row[5]==0:
            lbl_error.config(text="❌ Compte désactivé"); return
        if not verify_password(row[3], password):
            lbl_error.config(text="❌ Mot de passe incorrect"); return
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(SESSION_PATH, "w", encoding="utf-8") as f:
                f.write(f"{row[0]}\n{row[1]}\n{row[2]}\n{row[4]}")
        except Exception as e:
            lbl_error.config(text=f"Erreur session: {e}"); return
        lbl_error.config(text="✅ Connexion OK...", fg="#059669")
        fenetre.update()
        time.sleep(0.3)
        fenetre.destroy()
        try:
            main_exe = os.path.join(BASE_DIR, "main.exe")
            main_py = os.path.join(BASE_DIR, "main.py")
            if getattr(sys, 'frozen', False) and os.path.exists(main_exe):
                subprocess.Popen([main_exe], cwd=BASE_DIR)
            else:
                subprocess.Popen([sys.executable, main_py], cwd=BASE_DIR)
        except Exception as e:
            print(f"Erreur lancement main: {e}")

    tk.Button(right, text="Se connecter →", bg="#0F172A", fg="white", font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=14, cursor="hand2", command=se_connecter).pack(fill="x", padx=40, pady=15)
    fenetre.bind("<Return>", se_connecter)
    txtUser.focus()
    fenetre.mainloop()

if __name__ == "__main__":
    lancer_login()