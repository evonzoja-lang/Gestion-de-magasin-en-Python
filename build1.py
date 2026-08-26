import PyInstaller.__main__
import os, shutil, sys, time

files_individuels = [
    "login.py",
    "categories.py",
    "fournisseurs.py",
    "produits.py",
    "achats.py",
    "detail_achats.py",
    "ventes.py",
    "detail_ventes.py",
    "benefices.py",
    "rapports.py",
    "utilisateurs.py",
    "backup.py",
    "backup_manager.py",
    "licence.py",
    "protection.py",
    "database.py",
    "fix_db.py"
]

ICON_NAME = "login.ico"
ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ICON_NAME)
HAS_ICON = os.path.exists(ICON_PATH)

TK_FIX = [
    '--hidden-import=tkinter',
    '--hidden-import=tkinter.ttk',
    '--hidden-import=tkinter.messagebox',
    '--hidden-import=tkinter.filedialog',
]

# FIX POUR L'ERREUR detail_ventes: No module named 'detail_ventes'
MODULES_FIX = [f'--hidden-import={m.replace(".py","")}' for m in files_individuels]

for d in ["build", "dist", "dist_final", "dist_main"]:
    if os.path.exists(d):
        shutil.rmtree(d)
        print(f"Supprime {d}")

os.makedirs("dist_final", exist_ok=True)

print("\n=== COMPILATION MAIN.EXE (ONEDIR - avec tous les modules) ===\n")

args_main = [
    "main.py",
    '--onedir',
    '--windowed',
    '--name=main',
    '--hidden-import=sqlite3',
    '--hidden-import=PIL',
    '--hidden-import=PIL.Image',
    '--hidden-import=PIL.ImageTk',
    '--hidden-import=qrcode',
    '--hidden-import=openpyxl',
    '--hidden-import=reportlab',
    '--clean',
    '--noconfirm',
] + TK_FIX + MODULES_FIX

if HAS_ICON:
    args_main.append(f'--icon={ICON_PATH}')

if os.path.exists("gestion_benefices.db"):
    args_main.append('--add-data=gestion_benefices.db;.')
if HAS_ICON:
    args_main.append(f'--add-data={ICON_PATH};.')
if os.path.exists("icon.png"):
    args_main.append('--add-data=icon.png;.')

PyInstaller.__main__.run(args_main)

src_main = os.path.join("dist", "main")
dst_main = os.path.join("dist_final", "main")
if os.path.exists(src_main):
    shutil.copytree(src_main, dst_main)
    print(f"OK dossier main copié")

if os.path.exists("build"):
    shutil.rmtree("build")
if os.path.exists("dist"):
    shutil.rmtree("dist")

print("\n=== COMPILATION DES MODULES INDIVIDUELS (ONEFILE) AVEC FIX TTK ===\n")

for py_file in files_individuels:
    if not os.path.exists(py_file):
        print(f"{py_file} introuvable, ignore")
        continue

    exe_name = py_file.replace(".py", "")
    print(f"Compilation {py_file} -> {exe_name}.exe")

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
        '--hidden-import=PIL.ImageTk',
        '--clean',
        '--noconfirm',
        '--log-level=WARN'
    ] + TK_FIX

    if HAS_ICON:
        args.append(f'--icon={ICON_PATH}')

    try:
        PyInstaller.__main__.run(args)
        src = os.path.join("dist", f"{exe_name}.exe")
        dst = os.path.join("dist_final", f"{exe_name}.exe")
        if os.path.exists(src):
            shutil.copy2(src, dst)
            print(f" OK {exe_name}.exe")
    except Exception as e:
        print(f" Erreur {py_file}: {e}")

    if os.path.exists("build"):
        shutil.rmtree("build")
    if os.path.exists("dist"):
        shutil.rmtree("dist")
    time.sleep(0.5)

if os.path.exists("gestion_benefices.db"):
    shutil.copy2("gestion_benefices.db", os.path.join("dist_final", "gestion_benefices.db"))
if HAS_ICON:
    shutil.copy2(ICON_PATH, os.path.join("dist_final", ICON_NAME))
if os.path.exists("icon.png"):
    shutil.copy2("icon.png", os.path.join("dist_final", "icon.png"))

for d in ["build", "dist", "dist_main"]:
    if os.path.exists(d):
        shutil.rmtree(d)
for f in files_individuels + ["main.py"]:
    spec = f.replace(".py", ".spec")
    if os.path.exists(spec):
        os.remove(spec)

print("\n" + "="*50)
print("TERMINE! FIX detail_ventes + TTK APPLIQUE A TOUS")
print("="*50)
print(f"\nDossier final: {os.path.abspath('dist_final')}")