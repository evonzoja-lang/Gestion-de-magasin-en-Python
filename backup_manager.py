import tkinter as tk
from tkinter import messagebox
import os, shutil, sys, subprocess

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

import backup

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

def lancer_backup_manager(parent=None):

 try:
     db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
     if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
         shutil.copy2(db_exe, DB_PATH)
 except: pass


 root = tk.Tk()
 root.title("Gestion Sauvegardes - GESTION PRO")
 root.geometry("750x500")
 root.configure(bg="#F8FAFC")
 root.state('zoomed')

 tk.Label(root, text="💾 SAUVEGARDES AUTOMATIQUES", font=("Segoe UI Black", 16), bg="#F8FAFC").pack(pady=15)

 frame_top = tk.Frame(root, bg="#F8FAFC")
 frame_top.pack(fill="x", padx=20, pady=10)

 def refresh():
     for w in frame_list.winfo_children(): w.destroy()
     backups = backup.liste_backups()
     if not backups:
         tk.Label(frame_list, text="Aucun backup trouvé", bg="white").pack(pady=20)
         return
     for b in backups:
         fr = tk.Frame(frame_list, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
         fr.pack(fill="x", pady=3, padx=10)
         tk.Label(fr, text=f"📅 {b['date']}  |  {b['name']}  |  {b['size']//1024} Ko", font=("Consolas", 10), bg="white", anchor="w").pack(side="left", padx=10, pady=8, fill="x", expand=True)
         def restore(path=b['path']):
             if messagebox.askyesno("Restaurer", f"Restaurer ce backup?\n{os.path.basename(path)}\n\nL'app va redémarrer."):
                 ok, msg = backup.restaurer_backup(path)
                 if ok:
                     messagebox.showinfo("OK", msg)
                     root.destroy()
                 else:
                     messagebox.showerror("Erreur", msg)
         tk.Button(fr, text="↩ Restaurer", bg="#2563EB", fg="white", bd=0, padx=12, pady=4, cursor="hand2", command=restore).pack(side="right", padx=5)
         tk.Button(fr, text="📂 Ouvrir dossier", bg="#64748B", fg="white", bd=0, padx=10, pady=4, cursor="hand2", command=lambda p=b['path']: os.startfile(os.path.dirname(p)) if os.name=='nt' else subprocess.Popen(["xdg-open", os.path.dirname(p)])).pack(side="right", padx=5)

 def do_backup():
     ok, path = backup.faire_backup(auto=False)
     if ok:
         messagebox.showinfo("Backup", f"Backup créé:\n{os.path.basename(path)}")
         refresh()
     else:
         messagebox.showerror("Erreur", str(path))

 tk.Button(frame_top, text="💾 Faire un backup maintenant", bg="#059669", fg="white", font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=10, cursor="hand2", command=do_backup).pack(side="left")
 tk.Button(frame_top, text="↻ Actualiser", bg="#0F172A", fg="white", bd=0, padx=15, pady=10, cursor="hand2", command=refresh).pack(side="left", padx=10)
 tk.Label(frame_top, text=f"Dossier: {backup.BACKUP_DIR}", font=("Segoe UI", 8), bg="#F8FAFC", fg="#64748B").pack(side="right", padx=10)

 frame_list = tk.Frame(root, bg="white")
 frame_list.pack(fill="both", expand=True, padx=20, pady=10)

 refresh()
 root.mainloop()

if __name__ == '__main__':
 lancer_backup_manager()
