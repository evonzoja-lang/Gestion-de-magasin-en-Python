import os, re, glob

PATTERN_TK = r"^\s*fenetre\s*=\s*tk\.Tk\(\)"
PATTERN_MAINLOOP = r"^\s*fenetre\.mainloop\(\)"

files = [f for f in glob.glob("*.py") if f not in ("login.py","licence.py","fixer.py","database.py","protection.py")]

for filepath in files:
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    if "tk.Tk()" not in content:
        continue
    if "def lancer_" in content:
        print(f"OK déjà corrigé: {filepath}")
        continue

    print(f"Correction de {filepath}...")

    # Enlève les trucs qui relancent le login
    content = re.sub(r"try:\s*\n\s*import protection.*?except:.*?\n", "", content, flags=re.DOTALL)
    content = re.sub(r"import protection", "", content)

    # Transforme fenetre = tk.Tk() en fonction
    content = content.replace("fenetre = tk.Tk()", " fenetre = tk.Toplevel(parent) if parent else tk.Tk()")
    content = content.replace("fenetre.state('zoomed')", " if not parent:\n fenetre.state('zoomed')")

    # Retire le mainloop final et remplace par condition
    content = re.sub(r"\nfenetre\.mainloop\(\)\s*$", "\n if not parent:\n fenetre.mainloop()", content, flags=re.MULTILINE)

    # Récupère le nom pour la fonction
    name = os.path.splitext(filepath)[0]

    # Trouve où commence le code Tk (après les imports / fonctions get_*)
    # On va tout encapsuler dans def lancer_XXX
    header_match = re.search(r"(.*?(?:DB_PATH.*?\n))", content, re.DOTALL)
    if header_match:
        header = header_match.group(1)
        body = content[len(header):]
        # Indente le body de 4 espaces
        body_indented = "\n".join(" " + line if line.strip() else line for line in body.splitlines())

        new_content = header + f"\ndef lancer_{name}(parent=None):\n" + body_indented + f"\n\nif __name__ == '__main__':\n lancer_{name}()\n"
    else:
        # fallback simple
        new_content = content + f"\n\nif __name__ == '__main__':\n lancer_{name}()\n"

    # Fix double indent sur les def internes déjà indentées
    new_content = new_content.replace("\n def ", "\n def ")
    new_content = new_content.replace("\n @", "\n @")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(new_content)

    print(f"-> {filepath} corrigé en lancer_{name}(parent)")

print("\nTOUS LES FICHIERS CORRIGES!")