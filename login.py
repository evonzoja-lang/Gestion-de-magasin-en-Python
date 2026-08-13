import tkinter as tk
from tkinter import messagebox
import sqlite3, hashlib, subprocess, sys, os
import licence

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")
SESSION_PATH = os.path.join(BASE_DIR, "session.txt")

valide, msg_licence, jours_restants, mac_address = licence.verifier_licence()

def fenetre_activation(parent=None, mode_blocage=False):
    win = tk.Toplevel() if parent else tk.Tk()
    win.title("Activation Licence - GESTION PRO")
    win.geometry("600x520")
    win.configure(bg="#0F172A")
    win.resizable(False, False)
    win.grab_set()
    win.update_idletasks()
    w, h = 600, 520
    x = (win.winfo_screenwidth()//2) - (w//2)
    y = (win.winfo_screenheight()//2) - (h//2)
    win.geometry(f"{w}x{h}+{x}+{y}")

    tk.Label(win, text="🔑 ACTIVATION LICENCE" if not mode_blocage else "🔒 LICENCE REQUISE",
             font=("Segoe UI Black", 18), bg="#0F172A", fg="#10B981" if not mode_blocage else "#EF4444").pack(pady=(25,10))
    tk.Label(win, text=msg_licence, font=("Segoe UI", 10), bg="#0F172A", fg="#CBD5E1", justify="center", wraplength=550).pack(pady=5, padx=20)

    tk.Label(win, text="Adresse MAC de ce PC:", font=("Segoe UI", 9, "bold"), bg="#0F172A", fg="#94A3B8").pack(pady=(15,5))
    frame_id = tk.Frame(win, bg="#1E293B")
    frame_id.pack(padx=20, fill="x")
    txt_id = tk.Entry(frame_id, font=("Consolas", 12, "bold"), bg="#1E293B", fg="#38BDF8", bd=0, justify="center")
    txt_id.pack(fill="x", ipady=10, padx=10)
    txt_id.insert(0, mac_address)
    txt_id.config(state="readonly")

    def copier_id():
        win.clipboard_clear()
        win.clipboard_append(mac_address)
        messagebox.showinfo("Copié", f"MAC copiée:\n{mac_address}")

    tk.Button(win, text="📋 Copier Adresse MAC", bg="#1E293B", fg="white", bd=0, padx=15, pady=6, cursor="hand2", command=copier_id).pack(pady=8)

    tk.Label(win, text="Colle ta clé de licence:", font=("Segoe UI", 9, "bold"), bg="#0F172A", fg="white").pack(anchor="w", padx=20, pady=(10,5))
    txt_cle = tk.Text(win, height=4, font=("Consolas", 9), bg="#F8FAFC", wrap="word")
    txt_cle.pack(fill="x", padx=20)
    txt_cle.focus()

    def activer():
        cle = txt_cle.get("1.0", "end").strip()
        if not cle:
            messagebox.showwarning("Clé", "Entre une clé")
            return
        ok, msg = licence.activer_licence(cle)
        if ok:
            messagebox.showinfo("Succès", msg + "\n\nRedémarrage...")
            try:
                win.destroy()
            except: pass
            # On ne détruit parent ici que si on est en mode blocage ou après vérif
            if parent:
                try:
                    if parent.winfo_exists():
                        parent.destroy()
                except: pass
            try:
                login_exe = os.path.join(BASE_DIR, "login.exe")
                if os.path.exists(login_exe):
                    subprocess.Popen([login_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS if os.name=='nt' else 0)
                else:
                    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")], cwd=BASE_DIR)
            except:
                pass
            sys.exit(0)
        else:
            messagebox.showerror("Erreur", msg)

    tk.Button(win, text="✅ Activer Maintenant", bg="#10B981", fg="white", font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=12, cursor="hand2", command=activer).pack(fill="x", padx=20, pady=15)

    if not mode_blocage:
        tk.Button(win, text="Continuer en essai", bg="#334155", fg="white", font=("Segoe UI", 9), bd=0, padx=15, pady=8, cursor="hand2", command=win.destroy).pack()
    else:
        tk.Button(win, text="Quitter", bg="#EF4444", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=15, pady=8, cursor="hand2", command=lambda: sys.exit(0)).pack()
        win.protocol("WM_DELETE_WINDOW", lambda: sys.exit(0))
        win.mainloop()
        sys.exit(0)

    win.wait_window()

if not valide:
    fenetre_activation(mode_blocage=True)

def verify_password(stored, password):
    try:
        salt, hashed = stored.split("$")
        check = hashlib.sha256((salt + password).encode()).hexdigest()
        return check == hashed
    except:
        return False

BG = "#0F172A"
CARD = "#FFFFFF"
TEXT_MAIN = "#0F172A"

fenetre = tk.Tk()
fenetre.title("Connexion - Gestion Magasin [MAC]")
fenetre.geometry("980x580")
fenetre.configure(bg=BG)
fenetre.resizable(False, False)
fenetre.update_idletasks()
w, h = 980, 580
x = (fenetre.winfo_screenwidth()//2) - (w//2)
y = (fenetre.winfo_screenheight()//2) - (h//2)
fenetre.geometry(f"{w}x{h}+{x}+{y}")

def on_close():
    try: fenetre.destroy()
    except: pass
    sys.exit(0)
fenetre.protocol("WM_DELETE_WINDOW", on_close)

left = tk.Frame(fenetre, bg="#0F172A", width=400)
left.pack(side="left", fill="y")
left.pack_propagate(False)
tk.Label(left, text="GESTION DE", font=("Segoe UI Black", 32), bg="#0F172A", fg="white").pack(pady=(60,0))
tk.Label(left, text="MAGASIN", font=("Segoe UI Black", 32), bg="#0F172A", fg="#38BDF8").pack()
tk.Label(left, text="Gérez votre stock, ventes et\nbénéfices en toute simplicité", font=("Segoe UI", 11), bg="#0F172A", fg="#64748B", justify="center").pack(pady=15)

couleur_lic = "#10B981" if jours_restants > 5 else "#F59E0B" if jours_restants > 0 else "#EF4444"
lbl_status = tk.Label(left, text=msg_licence, font=("Segoe UI", 8, "bold"), bg="#1E293B", fg=couleur_lic, justify="center", wraplength=360)
lbl_status.pack(pady=10, padx=15, ipady=8)

# FIX ICI : fonction sécurisée
def ouvrir_activation():
    global valide, msg_licence, jours_restants, mac_address, lbl_status, lbl_mac_bottom
    fenetre_activation(parent=fenetre, mode_blocage=False)
    # Après fermeture, rafraichit seulement si fenetre existe encore
    try:
        if not fenetre.winfo_exists():
            return
        valide, msg_licence, jours_restants, mac_address = licence.verifier_licence()
        if lbl_status.winfo_exists():
            couleur = "#10B981" if jours_restants > 5 else "#F59E0B" if jours_restants > 0 else "#EF4444"
            lbl_status.config(text=msg_licence, fg=couleur)
        if lbl_mac_bottom.winfo_exists():
            lbl_mac_bottom.config(text=f"MAC: {mac_address}")
    except tk.TclError:
        pass
    except Exception as e:
        print(f"Erreur refresh licence: {e}")

btn_lic = tk.Button(left, text="🔑 Activer Licence MAC", bg="#10B981", fg="white", font=("Segoe UI", 9, "bold"), bd=0, padx=15, pady=10, cursor="hand2", command=ouvrir_activation)
btn_lic.pack(pady=15)

lbl_mac_bottom = tk.Label(left, text=f"MAC: {mac_address}", font=("Consolas", 8, "bold"), bg="#0F172A", fg="#38BDF8")
lbl_mac_bottom.pack(side="bottom", pady=10)

right = tk.Frame(fenetre, bg=CARD)
right.pack(side="left", fill="both", expand=True)
tk.Label(right, text="Connexion", font=("Segoe UI", 22, "bold"), bg=CARD, fg=TEXT_MAIN).pack(anchor="w", padx=40, pady=(30,5))
tk.Label(right, text="Entrez vos identifiants", font=("Segoe UI", 10), bg=CARD, fg="#64748B").pack(anchor="w", padx=40, pady=(0,20))

def field(parent, label, is_pass=False):
    tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg=CARD, fg="#475569").pack(anchor="w", padx=40, pady=(15,5))
    frame = tk.Frame(parent, bg=CARD)
    frame.pack(fill="x", padx=40)
    entry = tk.Entry(frame, font=("Segoe UI", 12), bg="#F8FAFC", fg=TEXT_MAIN, bd=0, show="•" if is_pass else "", highlightbackground="#E2E8F0", highlightthickness=1, relief="flat")
    entry.pack(side="left", fill="x", expand=True, ipady=12)
    if is_pass:
        def toggle():
            if entry.cget("show") == "":
                entry.config(show="•"); btn_eye.config(text="👁")
            else:
                entry.config(show=""); btn_eye.config(text="🙈")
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
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, nom_complet, username, password, role, actif FROM utilisateurs WHERE username=?", (username,))
    row = cur.fetchone(); conn.close()
    if not row:
        lbl_error.config(text="❌ Utilisateur introuvable"); return
    if row[5]==0:
        lbl_error.config(text="❌ Compte désactivé"); return
    if not verify_password(row[3], password):
        lbl_error.config(text="❌ Mot de passe incorrect"); return
    with open(SESSION_PATH, "w", encoding="utf-8") as f:
        f.write(f"{row[0]}\n{row[1]}\n{row[2]}\n{row[4]}")
    try: fenetre.destroy()
    except: pass
    try:
        if getattr(sys, 'frozen', False):
            main_exe = os.path.join(BASE_DIR, "main.exe")
            if os.path.exists(main_exe):
                subprocess.Popen([main_exe], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS if os.name=='nt' else 0)
            else:
                subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "main.py")], cwd=BASE_DIR)
        else:
            subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "main.py")], cwd=BASE_DIR)
    except Exception as e:
        messagebox.showerror("Erreur", f"Impossible de lancer main:\n{e}")
    sys.exit(0)

btn_login = tk.Button(right, text="Se connecter →", bg="#0F172A", fg="white", font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=14, cursor="hand2", command=se_connecter)
btn_login.pack(fill="x", padx=40, pady=15)
fenetre.bind("<Return>", se_connecter)
txtUser.focus()
fenetre.mainloop()
