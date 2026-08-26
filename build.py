import PyInstaller.__main__
import os, shutil, sys, time

# Liste exacte de tes fichiers
files = [
    
    "login.py",
    "ventes.py",
    "achats.py",
    "benefices.py",
    "backup.py",
    "backup_manager.py",
    "categories.py",
    "database.py",
    "detail_achats.py",
    "detail_ventes.py",
    "fix_db.py",
    "fourniseur.py",
    "licence.py",
    "main.py",
    "produits.py",
    "protection.py",
    "rapports.py",
    "utilisateurs.py"
    ]

# Icône
ICON_NAME = "login.ico"
ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ICON_NAME)
HAS_ICON = os.path.exists(ICON_PATH)

# Nettoyage complet
for d in ["build", "dist", "dist_final"]:
    if os.path.exists(d):
        shutil.rmtree(d)
        print(f"Supprime {d}")

os.makedirs("dist_final", exist_ok=True)

if HAS_ICON:
    print(f"\nIcône trouvee: {ICON_PATH}")
    if os.path.exists("icon.png"):
        print("icon.png trouve pour Tkinter")
else:
    print(f"\n{ICON_NAME} introuvable - compilation sans icône")

print("\n=== COMPILATION DE CHAQUE .PY EN .EXE (ONEFILE) ===\n")

for py_file in files:
    if not os.path.exists(py_file):
        print(f"{py_file} introuvable, ignore")
        continue
    
    exe_name = py_file.replace(".py", "")
    print(f"\n[{files.index(py_file)+1}/{len(files)}] Compilation {py_file} -> {exe_name}.exe {'[ICON]' if HAS_ICON else ''}")
    
    spec = f"{exe_name}.spec"
    if os.path.exists(spec):
        os.remove(spec)
    
    args = [
        py_file,
        '--onefile',
        '--windowed',
        f'--name={exe_name}',
        '--hidden-import=sqlite3',
        '--hidden-import=PIL',
        '--hidden-import=PIL.Image',
        '--clean',
        '--noconfirm',
        '--log-level=WARN'
    ]

    if HAS_ICON:
        args.append(f'--icon={ICON_PATH}')
    
    if py_file in ["login.py", "main.py"] and HAS_ICON:
        args.append(f'--add-data={ICON_PATH};.')
        if os.path.exists("icon.png"):
            args.append(f'--add-data=icon.png;.')
    
    try:
        PyInstaller.__main__.run(args)
        src = os.path.join("dist", f"{exe_name}.exe")
        dst = os.path.join("dist_final", f"{exe_name}.exe")
        if os.path.exists(src):
            shutil.copy2(src, dst)
            size_mb = os.path.getsize(dst) / (1024*1024)
            print(f"  OK {exe_name}.exe cree ({size_mb:.1f} MB)")
        else:
            print(f"  ERREUR: {src} non trouve")
    except Exception as e:
        print(f"  Erreur compilation {py_file}: {e}")
    
    if os.path.exists("build"):
        shutil.rmtree("build")
    time.sleep(1)

if os.path.exists("gestion_benefices.db"):
    shutil.copy2("gestion_benefices.db", os.path.join("dist_final", "gestion_benefices.db"))
    print(f"\nDB copiee")

if HAS_ICON:
    shutil.copy2(ICON_PATH, os.path.join("dist_final", ICON_NAME))
    print(f"{ICON_NAME} copie dans dist_final")
if os.path.exists("icon.png"):
    shutil.copy2("icon.png", os.path.join("dist_final", "icon.png"))
    print(f"icon.png copie dans dist_final")

for d in ["build", "dist"]:
    if os.path.exists(d):
        shutil.rmtree(d)

for f in files:
    spec = f.replace(".py", ".spec")
    if os.path.exists(spec):
        os.remove(spec)

print("\n" + "="*50)
print("TERMINE !")
print("="*50)
print(f"\nDossier final: {os.path.abspath('dist_final')}")
for item in sorted(os.listdir("dist_final")):
    path = os.path.join("dist_final", item)
    if os.path.isfile(path):
        size = os.path.getsize(path) / (1024*1024)
        print(f"  - {item} ({size:.1f} MB)")
print("\n>>> Lance dist_final/login.exe pour demarrer <<<")

