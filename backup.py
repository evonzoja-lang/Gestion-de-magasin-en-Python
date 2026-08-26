import os, shutil, sys, sqlite3, time
from datetime import datetime
from pathlib import Path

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

try:
    db_exe = os.path.join(BASE_DIR, "gestion_benefices.db")
    if not os.path.exists(DB_PATH) and os.path.exists(db_exe):
        shutil.copy2(db_exe, DB_PATH)
except: pass

BACKUP_DIR = os.path.join(DATA_DIR, "backups")
MAX_BACKUPS = 15  # Garde les 15 derniers backups

def ensure_backup_dir():
    os.makedirs(BACKUP_DIR, exist_ok=True)

def backup_name():
    return f"gestion_benefices_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.db"

def faire_backup(auto=False):
    """Backup sécurisé avec sqlite backup API"""
    try:
        ensure_backup_dir()
        if not os.path.exists(DB_PATH):
            print("DB introuvable, pas de backup")
            return False, "DB introuvable"

        dest = os.path.join(BACKUP_DIR, backup_name())
        
        # Méthode 100% sûre même si DB en cours d'utilisation (WAL)
        src_conn = sqlite3.connect(DB_PATH)
        dst_conn = sqlite3.connect(dest)
        src_conn.backup(dst_conn)
        dst_conn.close()
        src_conn.close()

        # Nettoyage anciens backups
        nettoyer_anciens()

        msg = f"{'Auto' if auto else 'Manuel'} backup OK: {os.path.basename(dest)}"
        print(msg)
        return True, dest
    except Exception as e:
        print(f"Erreur backup: {e}")
        import traceback; traceback.print_exc()
        return False, str(e)

def nettoyer_anciens():
    try:
        files = sorted(Path(BACKUP_DIR).glob("gestion_benefices_*.db"), key=lambda x: x.stat().st_mtime, reverse=True)
        for f in files[MAX_BACKUPS:]:
            f.unlink()
            print(f"Ancien backup supprimé: {f.name}")
    except Exception as e:
        print(f"Erreur nettoyage: {e}")

def liste_backups():
    ensure_backup_dir()
    files = sorted(Path(BACKUP_DIR).glob("gestion_benefices_*.db"), key=lambda x: x.stat().st_mtime, reverse=True)
    return [{"path": str(f), "name": f.name, "date": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d/%m/%Y %H:%M"), "size": f.stat().st_size} for f in files]

def restaurer_backup(backup_path):
    try:
        if not os.path.exists(backup_path):
            return False, "Fichier backup introuvable"
        # Backup de sécurité avant restauration
        faire_backup(auto=False)
        shutil.copy2(backup_path, DB_PATH)
        return True, "Restauration OK, redémarre l'app"
    except Exception as e:
        return False, str(e)

def backup_au_demarrage():
    """Appelé au lancement de main.py"""
    ensure_backup_dir()
    # Si pas de backup aujourd'hui, on en fait un
    today = datetime.now().strftime("%Y-%m-%d")
    files_today = list(Path(BACKUP_DIR).glob(f"gestion_benefices_{today}_*.db"))
    if not files_today:
        print("Backup quotidien...")
        return faire_backup(auto=True)
    else:
        print(f"Backup du jour déjà fait: {len(files_today)}")
        return True, "Déjà fait aujourd'hui"