# generateur_licence.py — À GARDER UNIQUEMENT SUR TON PC ADMIN, JAMAIS DANS LE SETUP
# Ne l'ajoute PAS à build.py, ne le mets PAS dans dist_final / setup.iss
# Lance-le :  python generateur_licence.py
# Il génère une clé que le client colle dans login.py -> Activer Licence
import tkinter as tk
from tkinter import messagebox
import json, base64, os, sys, re
from datetime import datetime, timedelta

# DOIT ÊTRE IDENTIQUE à licence.py, sinon la clé sera "Clé invalide ou corrompue"
SECRET = "GESTION_PRO_EVODE_2026_SECRET_KEY_!@#"

ALPHABET_CLE = "ABCDEFGHJKMNPQRSTUVWXYZ234567891"  # 32 symboles : 23 lettres (sans I,L,O) + chiffres 2-9 + 1
EPOQUE = datetime(2026, 1, 1)  # jour 0
_MASQUE = int.from_bytes(__import__("hashlib").sha256((SECRET + "MASQUE-CLE-25").encode()).digest()[:13], "big") >> 4  # 100 bits

def _int_vers_cle(n, longueur):
    return "".join(ALPHABET_CLE[(n >> (5 * (longueur - 1 - i))) & 31] for i in range(longueur))

def _cle_vers_int(txt):
    n = 0
    for c in txt:
        n = (n << 5) | ALPHABET_CLE.index(c)
    return n

def _normaliser(m):
    """N° de série ou MAC -> sans : - espace, en majuscules (identique à licence.py)."""
    return re.sub(r'[:\-\s]', '', str(m)).upper().strip()

def _empreinte_mac(mac):
    import hashlib as _hl
    return int.from_bytes(_hl.sha256((_normaliser(mac) + SECRET).encode()).digest()[:8], "big")

def _controle(donnees_20):
    import hashlib as _hl
    return int.from_bytes(_hl.sha256((donnees_20 + SECRET).encode()).digest()[:4], "big") >> 7

def chiffrer(machine="ALL-PC", jours=365):
    """Format 25 caractères : XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"""
    import random as _rd
    flag_mac = 0 if _normaliser(machine) in ("ALLPC", "") else 1
    empreinte = _empreinte_mac(machine) if flag_mac else 0
    expire_offset = (datetime.now() + timedelta(days=jours) - EPOQUE).days
    donnees_int = (1 << 97) | (flag_mac << 96) | ((expire_offset & 0x3FFF) << 82) | ((empreinte & 0xFFFFFFFFFFFFFFFF) << 18) | _rd.getrandbits(18)
    donnees = _int_vers_cle(donnees_int ^ _MASQUE, 20)
    return "-".join((_int_vers_cle(_controle(donnees), 5) and (donnees + _int_vers_cle(_controle(donnees), 5)))[i:i+5] for i in range(0, 25, 5))

def dechiffrer(cle: str):
    """Vérifie que la clé 25 car. sera bien lue par licence.py."""
    import re as _re
    txt = _re.sub(r'[\s\-]', '', str(cle)).upper()
    if len(txt) != 25 or any(c not in ALPHABET_CLE for c in txt):
        return None
    if _int_vers_cle(_controle(txt[:20]), 5) != txt[20:]:
        return None
    n = _cle_vers_int(txt[:20]) ^ _MASQUE
    if (n >> 97) & 0b111 != 1:
        return None
    return {"machine": "MAC" if (n >> 96) & 1 else "ALL-PC",
            "expire": (EPOQUE + timedelta(days=(n >> 82) & 0x3FFF)).strftime("%Y-%m-%d")}

# Palette (même que login.py)
VIVID = {
    "blue": "#2563EB", "blue_dark": "#1D4ED8",
    "emerald": "#10B981", "emerald_dark": "#059669",
    "amber": "#F59E0B", "amber_dark": "#D97706",
    "rose": "#F43F5E", "rose_dark": "#E11D48",
    "dark": "#1E1B4B", "card": "#FFFFFF",
    "border": "#CBD5E1", "bg_app": "#EEF2FF",
}

win = tk.Tk()
win.title("Générateur de Clé - Gestion Magasin PRO (ADMIN)")
win.geometry("640x760")
win.configure(bg=VIVID["dark"])
win.resizable(True, True)  # agrandissable : si ton écran est petit, tu peux étirer pour voir les boutons
win.update_idletasks()
w, h = 640, 760
win.geometry(f"{w}x{h}+{(win.winfo_screenwidth()//2)-(w//2)}+{(win.winfo_screenheight()//2)-(h//2)}")

tk.Frame(win, bg=VIVID["emerald"], height=6).pack(fill="x")
tk.Label(win, text="🔑  GÉNÉRATEUR DE CLÉ", font=("Segoe UI Black", 17), bg=VIVID["dark"], fg=VIVID["emerald"]).pack(pady=(18, 2))
tk.Label(win, text="Uniquement sur ton PC Admin — ne jamais donner ce fichier au client.",
         font=("Segoe UI", 9), bg=VIVID["dark"], fg="#94A3B8").pack(pady=(0, 14))

def label(txt):
    tk.Label(win, text=txt, font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w", padx=24, pady=(8, 2))

def entry(font=("Segoe UI", 11)):
    e = tk.Entry(win, font=font, bg="#EEF2FF", fg="#1E1B4B", bd=0, highlightbackground="#CBD5E1", highlightthickness=1)
    e.pack(fill="x", padx=24, ipady=6)
    return e

label("Nom du client : (pour ton suivi, pas encodé dans la clé)")
txt_client = entry()
txt_client.insert(0, "Client")

label("PC autorisé :")
# Choix : ALL-PC (tous les PC) ou N° de série précis
var_machine = tk.StringVar(value="ALL-PC")
choix = tk.Frame(win, bg=VIVID["dark"])
choix.pack(fill="x", padx=24)
tk.Radiobutton(choix, text="Tous les PC (ALL-PC) — recommandé", variable=var_machine, value="ALL-PC",
               bg=VIVID["dark"], fg="white", selectcolor=VIVID["dark"], activebackground=VIVID["dark"],
               activeforeground="white", font=("Segoe UI", 10)).pack(anchor="w")
tk.Radiobutton(choix, text="Un seul PC (N° de série ci-dessous)", variable=var_machine, value="MAC",
               bg=VIVID["dark"], fg="white", selectcolor=VIVID["dark"], activebackground=VIVID["dark"],
               activeforeground="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))
txt_serial = entry(font=("Consolas", 11))
txt_serial.insert(0, "Ex : PF3X9ABC1234")
tk.Label(win, text="Le client trouve son N° de série dans le login : « ID de ce PC (N° de série) ».",
         font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w", padx=24, pady=(3, 0))

label("Durée :")
duree_frame = tk.Frame(win, bg=VIVID["dark"])
duree_frame.pack(fill="x", padx=24)
var_duree = tk.StringVar(value="365")
for txt, val in [("30 jours", "30"), ("90 jours", "90"), ("180 jours", "180"), ("1 an", "365"), ("Permanente", "3650")]:
    tk.Radiobutton(duree_frame, text=txt, variable=var_duree, value=val,
                   bg=VIVID["dark"], fg="white", selectcolor=VIVID["dark"],
                   activebackground=VIVID["dark"], activeforeground="white",
                   font=("Segoe UI", 10)).pack(side="left", padx=(0, 12))

label("Clé générée — 25 caractères :")
txt_cle = tk.Text(win, height=2, font=("Consolas", 13, "bold"), bg="#EEF2FF", fg="#1E1B4B", bd=0,
                  highlightbackground="#CBD5E1", highlightthickness=1, wrap="word")
txt_cle.pack(fill="x", padx=24, ipady=4)

lbl_info = tk.Label(win, text="", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg=VIVID["emerald"])
lbl_info.pack(pady=(6, 0))

def generer():
    client = txt_client.get().strip() or "Client"
    if var_machine.get() == "MAC":
        machine = txt_serial.get().strip().upper()
        # N° de série (ex : PF3X9ABC1234) ou MAC (AA:BB:CC:DD:EE:FF) pour une ancienne clé
        if len(_normaliser(machine)) < 4 or not re.fullmatch(r'[A-Z0-9]+', _normaliser(machine)):
            messagebox.showwarning("N° de série", "N° de série invalide.\nColle le N° de série affiché dans le login\n(ou une MAC au format AA:BB:CC:DD:EE:FF pour une ancienne clé).")
            return
    else:
        machine = "ALL-PC"
    try:
        jours = int(var_duree.get())
    except Exception:
        jours = 365
    expire = (datetime.now() + timedelta(days=jours)).strftime("%Y-%m-%d")
    data = {
        "client": client,
        "machine": machine,
        "expire": expire,
        "created": datetime.now().strftime("%Y-%m-%d"),
    }
    cle = chiffrer(machine, jours)  # format 25 caractères
    # Auto-vérification : la clé doit être lisible par licence.py
    verif = dechiffrer(cle)
    if not verif or verif.get("expire") != expire:
        messagebox.showerror("Erreur", "La clé générée n'est pas lisible par licence.py.\nVérifie que SECRET est identique dans les 2 fichiers.")
        return
    txt_cle.delete("1.0", "end")
    txt_cle.insert("1.0", cle)
    lbl_info.config(text=f"✅ Clé pour {client} — {machine} — expire le {expire} ({jours} jours)")

def copier():
    cle = txt_cle.get("1.0", "end").strip()
    if not cle:
        messagebox.showwarning("Clé", "Génère d'abord une clé.")
        return
    win.clipboard_clear()
    win.clipboard_append(cle)
    messagebox.showinfo("Copié", "Clé copiée.\nEnvoie-la au client (WhatsApp / email).")

btn_gen = tk.Button(win, text="✨  Générer la clé", bg=VIVID["emerald"], fg="white",
                    font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=12, cursor="hand2", command=generer)
btn_gen.pack(fill="x", padx=24, pady=(10, 0))
btn_copy = tk.Button(win, text="📋  Copier la clé", bg=VIVID["blue"], fg="white",
                     font=("Segoe UI", 11, "bold"), bd=0, padx=20, pady=12, cursor="hand2", command=copier)
btn_copy.pack(fill="x", padx=24, pady=(6, 0))

win.update_idletasks()
win.geometry(f"{max(640, win.winfo_reqwidth())}x{max(760, win.winfo_reqheight())}")
win.mainloop()
