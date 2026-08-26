import os, sys
# ===== PROTECTION A METTRE EN HAUT DE CHAQUE FICHIER .PY SAUF login.py =====
def proteger():
    def get_base():
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.abspath(__file__))
    BASE = get_base()
    SESSION = os.path.join(BASE, "session.txt")
    DB = os.path.join(BASE, "gestion_benefices.db")

    # 1. Vérifie licence
    try:
        import licence
        ok, msg, jours, mid = licence.verifier_licence()
        if not ok:
            # Lance login qui affichera la fenêtre licence
            import subprocess
            login_exe = os.path.join(BASE, "login.exe")
            if os.path.exists(login_exe):
                subprocess.Popen([login_exe], cwd=BASE, creationflags=subprocess.DETACHED_PROCESS if os.name=='nt' else 0)
            else:
                subprocess.Popen([sys.executable, os.path.join(BASE, "login.py")], cwd=BASE)
            sys.exit(0)
    except:
        pass # si licence.py manque, on laisse passer pour ne pas bloquer

    # 2. Vérifie session
    if not os.path.exists(SESSION):
        import subprocess
        try:
            login_exe = os.path.join(BASE, "login.exe")
            if os.path.exists(login_exe):
                subprocess.Popen([login_exe], cwd=BASE, creationflags=subprocess.DETACHED_PROCESS if os.name=='nt' else 0)
            else:
                subprocess.Popen([sys.executable, os.path.join(BASE, "login.py")], cwd=BASE)
        except:
            pass
        sys.exit(0)

# Appelle directement
proteger()

