import os, sys, hashlib, uuid, json, base64, subprocess, re
from datetime import datetime, timedelta

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()

def get_writable_dir():
    """Dossier où Windows autorise l'écriture (même installé dans Program Files)."""
    try:
        if os.name == 'nt':
            appdata = os.getenv('APPDATA') or os.getenv('LOCALAPPDATA')
            if appdata:
                path = os.path.join(appdata, "GestionMagasin")
                os.makedirs(path, exist_ok=True)
                return path
    except:
        pass
    return BASE_DIR

DATA_DIR = get_writable_dir()
# Les fichiers d'écriture vont dans DATA_DIR, pas dans Program Files
LICENCE_FILE = os.path.join(DATA_DIR, "licence.json")
ESSAI_FILE = os.path.join(DATA_DIR, "essai.json")
# Compatibilité : une licence activée avant la correction peut être dans BASE_DIR
OLD_LICENCE_FILE = os.path.join(BASE_DIR, "licence.json")
OLD_ESSAI_FILE = os.path.join(BASE_DIR, "essai.json")

SECRET = "GESTION_PRO_EVODE_2026_SECRET_KEY_!@#"  # IDENTIQUE AU GENERATEUR

# ---------- FORMAT CLÉ 25 CARACTÈRES : XXXXX-XXXXX-XXXXX-XXXXX-XXXXX ----------
# 25 caractères = 20 de données (100 bits) + 5 de contrôle (25 bits)
# Données (100 bits) : version(3) + MAC-spécifique(1) + jours-depuis-2026-01-01(14) + empreinte-MAC(64) + aléatoire(18)
# L'empreinte MAC = 64 premiers bits de SHA256(MAC + SECRET) : on ne stocke jamais la MAC en clair.
ALPHABET_CLE = "ABCDEFGHJKMNPQRSTUVWXYZ234567891"  # 32 symboles : 23 lettres (sans I,L,O) + chiffres 2-9 + 1  # sans I, L, O, 0, 1 (pas de confusion)
EPOQUE = datetime(2026, 1, 1)  # jour 0
_MASQUE = int.from_bytes(__import__("hashlib").sha256((SECRET + "MASQUE-CLE-25").encode()).digest()[:13], "big") >> 4  # 100 bits

def _int_vers_cle(n, longueur):
    return "".join(ALPHABET_CLE[(n >> (5 * (longueur - 1 - i))) & 31] for i in range(longueur))

def _cle_vers_int(txt):
    n = 0
    for c in txt:
        n = (n << 5) | ALPHABET_CLE.index(c)
    return n

def _empreinte_mac(mac):
    import hashlib as _hl
    h = _hl.sha256((_normaliser_machine(mac) + SECRET).encode()).digest()
    return int.from_bytes(h[:8], "big")  # 64 bits

def _controle(donnees_20):
    import hashlib as _hl
    h = _hl.sha256((donnees_20 + SECRET).encode()).digest()
    return int.from_bytes(h[:4], "big") >> 7  # 25 bits

def chiffrer_25(machine="ALL-PC", jours=365):
    """Nouveau format : génère XXXXX-XXXXX-XXXXX-XXXXX-XXXXX."""
    import random as _rd
    flag_mac = 0 if _normaliser_machine(machine) in ("ALLPC", "") else 1
    empreinte = _empreinte_mac(machine) if flag_mac else 0
    expire_offset = (datetime.now() + timedelta(days=jours) - EPOQUE).days
    donnees_int = (1 << 97) | (flag_mac << 96) | ((expire_offset & 0x3FFF) << 82) | ((empreinte & 0xFFFFFFFFFFFFFFFF) << 18) | _rd.getrandbits(18)
    donnees = _int_vers_cle(donnees_int ^ _MASQUE, 20)
    controle = _int_vers_cle(_controle(donnees), 5)
    brut = donnees + controle  # 25 caractères
    return "-".join(brut[i:i+5] for i in range(0, 25, 5))

def dechiffrer_25(cle):
    """Décode une clé 25 caractères. Retourne dict ou None."""
    txt = re.sub(r'[\s\-]', '', str(cle)).upper()
    if len(txt) != 25 or any(c not in ALPHABET_CLE for c in txt):
        return None
    donnees, controle = txt[:20], txt[20:]
    if _int_vers_cle(_controle(donnees), 5) != controle:
        return None  # clé modifiée / fausse
    n = _cle_vers_int(donnees) ^ _MASQUE
    version = (n >> 97) & 0b111
    if version != 1:
        return None
    flag_mac = (n >> 96) & 1
    expire_offset = (n >> 82) & 0x3FFF
    empreinte = (n >> 18) & 0xFFFFFFFFFFFFFFFF
    return {"machine": "MAC" if flag_mac else "ALL-PC", "empreinte_mac": empreinte,
            "expire": (EPOQUE + timedelta(days=expire_offset)).strftime("%Y-%m-%d")}


def _normaliser_machine(m):
    """ALL-PC, ALLPC, all-pc, ALL PC -> ALLPC. MAC -> sans : - espace, en majuscules."""
    if m is None:
        return ""
    return re.sub(r'[:\-\s]', '', str(m)).upper().strip()

# ---------- DÉTECTION DE LA VRAIE MAC PHYSIQUE ----------
# Problème de l'ancienne version : getmac renvoie la PREMIÈRE carte de la liste,
# qui est souvent une carte virtuelle (VMware, VirtualBox, VPN, Bluetooth, Wi-Fi Direct).
# Ici on énumère TOUTES les cartes, on jette les virtuelles, et on prend la 1re PHYSIQUE :
# Ethernet d'abord, puis Wi-Fi. Le résultat est stable même si tu changes de réseau.

_MOTS_VIRTUELS = ("VIRTUAL", "VMWARE", "VIRTUALBOX", "HYPERV", "HYPER-V", "VPN", "TAP-", "TUN",
                  "BLUETOOTH", "WI-FI DIRECT", "WIFI DIRECT", "WAN MINI", "LOOPBACK", "PANGP",
                  "ZEROTIER", "TAP-WINDOWS", "NDIS", "MICROSOFT KERNEL", "TEAMING")

def _est_virtuelle(nom):
    n = (nom or "").upper()
    return any(m in n for m in _MOTS_VIRTUELS)

def _priorite_carte(nom):
    """0 = Ethernet (la plus stable), 1 = Wi-Fi, 2 = autre carte physique."""
    n = (nom or "").upper()
    if "ETHERNET" in n or " LAN" in n or "GBE" in n or "REALTEK" in n or "INTEL" in n and "WIRELESS" not in n and "WI-FI" not in n:
        return 0
    if "WI-FI" in n or "WIFI" in n or "WIRELESS" in n or "WLAN" in n or "802.11" in n:
        return 1
    return 2

def _normaliser_mac_brute(mac):
    """'AA-BB-CC...' ou 'AABBCC...' -> 'AA:BB:CC...' ou None si invalide."""
    if not mac:
        return None
    m = re.sub(r'[^0-9A-Fa-f]', '', str(mac)).upper()
    if len(m) != 12 or m == "000000000000":
        return None
    # MAC localement administrée / multicast (1er octet impair) = souvent virtuelle -> on l'évite
    # On la garde quand même en dernier recours, elle sera triée après.
    return ":".join(m[i:i+2] for i in range(0, 12, 2))

_MAC_CACHE = None

def _run_hidden(cmd, timeout=10):
    """Lance une commande Windows SANS afficher de fenêtre console / PowerShell.
    C'est ça qui faisait clignoter la fenêtre noire : check_output() sans ces
    options ouvre une console visible à chaque appel (PowerShell, wmic, getmac...)."""
    if os.name != 'nt':
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=timeout)
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=timeout,
                                       startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)
    except AttributeError:
        # Python très ancien : pas de CREATE_NO_WINDOW, on retombe sur STARTUPINFO seul
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=timeout)

def get_mac_candidates():
    """Retourne [(mac, nom_carte, source)] triées : physique d'abord, Ethernet avant Wi-Fi."""
    candidats = []  # (priorité, est_locale, mac, nom, source)
    def ajouter(mac, nom, source):
        m = _normaliser_mac_brute(mac)
        if not m or _est_virtuelle(nom):
            return
        if any(c[2] == m for c in candidats):
            return
        premier_octet = int(m.split(":")[0], 16)
        est_locale = 1 if (premier_octet & 0x02) else 0  # bit U/L : 1 = locale (virtuelle probable)
        candidats.append((_priorite_carte(nom), est_locale, m, nom or "", source))

    if os.name == 'nt':
        # 1) PowerShell Get-NetAdapter : le plus fiable (nom + MAC + statut)
        try:
            ps = ('Get-NetAdapter | Where-Object { $_.MacAddress } | '
                  'Select-Object Name, MacAddress, Status, InterfaceDescription | '
                  'ConvertTo-Csv -NoTypeInformation')
            out = _run_hidden(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps]).decode(errors="ignore")
            for ligne in out.splitlines()[1:]:
                parts = [x.strip('" ') for x in ligne.split('","')]
                if len(parts) >= 2:
                    ajouter(parts[1].replace("-", ":"), parts[0] + " " + (parts[3] if len(parts) > 3 else ""), "PowerShell")
        except Exception:
            pass
        # 2) wmic : cartes physiques uniquement
        try:
            out = _run_hidden(["wmic", "nic", "where", "PhysicalAdapter=TRUE", "get",
                           "MACAddress,Name,NetConnectionID", "/format:csv"]).decode(errors="ignore")
            for ligne in out.splitlines():
                if "MACAddress" in ligne or not ligne.strip():
                    continue
                parts = [x.strip() for x in ligne.split(",")]
                # format CSV wmic : Node,MACAddress,Name,NetConnectionID
                if len(parts) >= 3:
                    ajouter(parts[1], parts[2] + " " + (parts[3] if len(parts) > 3 else ""), "wmic")
        except Exception:
            pass
        # 3) getmac /v : en secours (on filtre les virtuelles par le nom de transport)
        try:
            out = _run_hidden(["getmac", "/fo", "csv", "/v"]).decode(errors="ignore")
            for ligne in out.splitlines()[1:]:
                parts = [x.strip('" ') for x in ligne.split('","')]
                if len(parts) >= 3:
                    ajouter(parts[1], parts[0] + " " + parts[2], "getmac")
        except Exception:
            pass
        # 4) ipconfig /all : parse "Carte ... : " + "Adresse physique"
        try:
            out = _run_hidden(["ipconfig", "/all"]).decode(errors="ignore")
            nom_carte = ""
            for ligne in out.splitlines():
                if "Adresse physique" in ligne or "Physical Address" in ligne:
                    mac = ligne.split(":", 1)[-1].strip()
                    ajouter(mac, nom_carte, "ipconfig")
                elif ligne and not ligne.startswith(" ") and not ligne.startswith("\t"):
                    nom_carte = ligne.strip()
        except Exception:
            pass
    candidats.sort(key=lambda c: (c[0], c[1], c[3]))
    return [(c[2], c[3], c[4]) for c in candidats]

def get_mac_address():
    """La vraie MAC physique : 1re carte Ethernet physique, sinon 1re Wi-Fi physique.
    Résultat mis en cache : on ne lance PowerShell qu'UNE fois par lancement de l'app,
    pas à chaque fenêtre (login, activation, refresh...)."""
    global _MAC_CACHE
    if _MAC_CACHE:
        return _MAC_CACHE
    try:
        candidats = get_mac_candidates()
        if candidats:
            _MAC_CACHE = candidats[0][0]
            return _MAC_CACHE
    except Exception:
        pass
    # Dernier recours : uuid.getnode() (peut être aléatoire si aucune carte)
    try:
        mac_int = uuid.getnode()
        mac_hex = f"{mac_int:012X}"
        _MAC_CACHE = ":".join(mac_hex[i:i+2] for i in range(0, 12, 2)).upper()
        return _MAC_CACHE
    except Exception:
        return "00:00:00:00:00:00"

# ---------- DÉTECTION DU NUMÉRO DE SÉRIE DE LA MACHINE ----------
# Le N° de série est gravé en usine dans le BIOS : il ne change jamais,
# même si on change la carte réseau ou si le Wi-Fi / Ethernet bascule.
# La MAC, elle, change avec la carte réseau. C'est pour ça qu'on lie
# désormais la licence au N° de série, avec la MAC en secours : certains
# PC assemblés ou VM n'ont pas de N° de série valable.
_SERIAL_CACHE = None
_SERIALES_INVALIDES = {"", "NONE", "NOTAPPLICABLE", "TOBEFILLEDBYOEM", "TOBEFILLED",
                       "DEFAULTSTRING", "SYSTEMSERIALNUMBER", "SERIALNUMBER", "NA", "N/A",
                       "UNKNOWN", "OEM", "00000000", "0000000000", "1234567890"}

def _serial_valide(s):
    """Vrai si s ressemble à un vrai N° de série (pas un placeholder constructeur)."""
    if not s:
        return False
    t = re.sub(r'[\s\-\.]', '', str(s)).upper()  # points aussi : "O.E.M." -> "OEM"
    return len(t) >= 4 and t not in _SERIALES_INVALIDES

def _extraire_serial(texte):
    """1re ligne valable d'une sortie wmic / PowerShell / dmidecode."""
    for ligne in str(texte or "").splitlines():
        t = ligne.strip()
        if not t:
            continue
        bas = t.lower()
        if "serial" in bas and ("node" in bas or bas in ("serialnumber", "serial number")):
            continue  # en-tête wmic / PowerShell
        if "," in t:  # CSV wmic : Node,SerialNumber
            parties = [x.strip() for x in t.split(",")]
            t = parties[-1] if len(parties) > 1 else parties[0]
        if _serial_valide(t):
            return t
    return None

def get_serial_number():
    """N° de série BIOS / carte mère. None si la machine n'en a pas de valable."""
    global _SERIAL_CACHE
    if _SERIAL_CACHE is not None:  # "" = déjà cherché, rien trouvé
        return _SERIAL_CACHE or None
    serial = None
    if os.name == 'nt':
        for cmd in (["wmic", "bios", "get", "serialnumber", "/format:csv"],
                    ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command",
                     "(Get-CimInstance Win32_BIOS).SerialNumber"],
                    ["wmic", "baseboard", "get", "serialnumber", "/format:csv"]):
            try:
                serial = _extraire_serial(_run_hidden(cmd).decode(errors="ignore"))
            except Exception:
                pass
            if serial:
                break
    elif sys.platform == "darwin":
        try:
            out = subprocess.check_output(["system_profiler", "SPHardwareDataType"],
                                        stderr=subprocess.DEVNULL, timeout=10).decode(errors="ignore")
            for ligne in out.splitlines():
                if "Serial Number" in ligne:
                    serial = _extraire_serial(ligne.split(":", 1)[-1])
                    break
        except Exception:
            pass
    else:  # Linux
        for chemin in ("/sys/class/dmi/id/product_serial", "/sys/class/dmi/id/board_serial"):
            try:
                with open(chemin, encoding="utf-8", errors="ignore") as f:
                    serial = _extraire_serial(f.read())
                if serial:
                    break
            except Exception:
                pass
        if not serial:
            try:
                out = subprocess.check_output(["dmidecode", "-s", "system-serial-number"],
                                            stderr=subprocess.DEVNULL, timeout=10).decode(errors="ignore")
                serial = _extraire_serial(out)
            except Exception:
                pass
    _SERIAL_CACHE = serial or ""
    return serial

def get_machine_id():
    """Identifiant de la machine : N° de série si disponible, sinon adresse MAC.
    C'est lui qui est lié à la licence et à l'essai."""
    return get_serial_number() or get_mac_address()

def _empreinte_correspond(empreinte):
    """True si l'empreinte correspond à cette machine : on accepte le N° de série
    (nouvelles clés) ET la MAC (anciennes clés générées avec la MAC)."""
    for identifiant in {get_machine_id(), get_mac_address()}:
        if _empreinte_mac(identifiant) == empreinte:
            return True
    return False

def chiffrer(data: str) -> str:
    b = base64.b64encode(data.encode()).decode()
    return base64.b64encode((b + SECRET[:10]).encode()).decode()

def dechiffrer(cle: str):
    # 1) Nouveau format 25 caractères
    r25 = dechiffrer_25(cle)
    if r25 is not None:
        return r25
    # 2) Ancien format base64 (clés déjà distribuées) — compatibilité
    try:
        cle = "".join(str(cle).split())
        # Rajoute le padding base64 manquant si besoin
        cle += "=" * (-len(cle) % 4)
        step1 = base64.b64decode(cle.encode()).decode()
        if not step1.endswith(SECRET[:10]):
            return None
        b64_part = step1[:-10]
        b64_part += "=" * (-len(b64_part) % 4)
        json_str = base64.b64decode(b64_part.encode()).decode()
        return json.loads(json_str)
    except Exception:
        return None

def _lire_json_compatible(neuf, ancien):
    """Lit le fichier neuf, sinon l'ancien (migration douce)."""
    for p in (neuf, ancien):
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return json.load(f), p
            except Exception:
                continue
    return None, None

def activer_licence(cle: str):
    cle = "".join(str(cle).split())
    data = dechiffrer(cle)
    if not data:
        return False, "❌ Clé invalide ou corrompue.\nVérifie que tu as copié toute la clé (sans espace)."

    try:
        expire = datetime.strptime(data["expire"], "%Y-%m-%d")
    except Exception:
        return False, "❌ Format date expiration invalide dans la clé."

    id_machine = get_machine_id()  # N° de série, sinon MAC
    mac_actuelle = get_mac_address()
    id_clean = _normaliser_machine(id_machine)
    mac_clean_actuelle = _normaliser_machine(mac_actuelle)
    # Nouveau format 25 car. : on compare l'empreinte, pas l'identifiant en clair.
    # On accepte l'empreinte du N° de série (nouvelles clés) et celle de la MAC (anciennes clés).
    if "empreinte_mac" in data:
        if data.get("machine") == "MAC" and not _empreinte_correspond(data["empreinte_mac"]):
            return False, f"❌ Licence non valide pour ce PC.\n\nID de ce PC :\n{id_machine}\n\nContacte l'admin."
        machine_licence = "ALL-PC" if data.get("machine") != "MAC" else id_machine
    else:
        machine_licence = _normaliser_machine(data.get("machine", "ALL-PC"))
        if machine_licence not in ("ALLPC", ""):
            if machine_licence != id_clean and machine_licence != mac_clean_actuelle:
                id_formatted = ":".join([machine_licence[i:i+2] for i in range(0, 12, 2)]) if len(machine_licence) == 12 else data.get("machine")
                return False, f"❌ Licence non valide pour ce PC.\n\nLicence prévue pour :\n{id_formatted}\n\nID de ce PC :\n{id_machine}\n\nContacte l'admin."

    if expire < datetime.now():
        return False, f"❌ Licence déjà expirée le {data['expire']}"

    try:
        save_data = {
            "client": data.get("client", "Client"),
            "mac": id_machine,  # champ gardé pour compat : contient désormais l'ID machine (N° de série)
            "serial": get_serial_number() or "",
            "machine": machine_licence if "empreinte_mac" in data else data.get("machine", "ALL-PC"),
            "expire": data["expire"],
            "created": data.get("created", ""),
            "cle": cle,
            "date_activation": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(LICENCE_FILE, "w", encoding="utf-8") as f:
            json.dump(save_data, f, indent=2)
        jours = (expire - datetime.now()).days
        return True, f"✅ Licence activée!\n\nClient: {data.get('client')}\nExpire: {data['expire']} ({jours} jours)\nID de ce PC : {id_machine}"
    except PermissionError:
        return False, f"❌ Permission refusée.\nDossier: {DATA_DIR}\nLance l'app en administrateur une fois."
    except Exception as e:
        return False, f"Erreur sauvegarde: {e}"

def verifier_licence():
    id_machine = get_machine_id()  # N° de série, sinon MAC
    mac_actuelle = get_mac_address()
    id_clean = _normaliser_machine(id_machine)
    mac_clean = _normaliser_machine(mac_actuelle)

    # 1. Licence payante ?
    lic, _ = _lire_json_compatible(LICENCE_FILE, OLD_LICENCE_FILE)
    if lic is not None:
        try:
            # CORRECTION BUG N°1 (ici aussi) : ALL-PC normalisé = ALLPC
            machine_lic = _normaliser_machine(lic.get("machine", "ALL-PC"))
            if machine_lic not in ("ALLPC", ""):
                if machine_lic != id_clean and machine_lic != mac_clean:
                    return False, f"🔴 Licence liée à un autre PC.\nLicence: {lic.get('machine')}\nID de ce PC : {id_machine}", 0, id_machine
            expire = datetime.strptime(lic["expire"], "%Y-%m-%d")
            jours_restants = (expire - datetime.now()).days
            if jours_restants < 0:
                return False, f"🔴 Licence expirée le {lic['expire']}\nClient: {lic.get('client')}\nID de ce PC : {id_machine}", 0, id_machine
            if jours_restants <= 5:
                return True, f"🟠 Licence expire dans {jours_restants}j ({lic['expire']}) | {lic.get('client')} | ID de ce PC : {id_machine}", jours_restants, id_machine
            return True, f"🟢 Licence valide jusqu'au {lic['expire']} | {lic.get('client')} | ID de ce PC : {id_machine}", jours_restants, id_machine
        except Exception as e:
            return False, f"🔴 Fichier licence corrompu\nID de ce PC : {id_machine}\n{e}", 0, id_machine

    # 2. Essai 7 jours lié à MAC
    essai, _ = _lire_json_compatible(ESSAI_FILE, OLD_ESSAI_FILE)
    if essai is None:
        try:
            data = {"debut": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "mac": id_machine, "serial": get_serial_number() or ""}
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(ESSAI_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return True, f"🟢 Essai 7 jours - ID de ce PC : {id_machine}", 7, id_machine
        except Exception:
            return True, f"🟢 Essai 7 jours - ID de ce PC : {id_machine}", 7, id_machine
    try:
        if essai.get("mac") and _normaliser_machine(essai.get("mac")) != id_clean and _normaliser_machine(essai.get("mac")) != mac_clean:
            return False, f"🔴 Changement PC détecté.\nEssai lié à ID : {essai.get('mac')}\nActuel : {id_machine}\nContacte admin.", 0, id_machine
        debut = datetime.strptime(essai["debut"], "%Y-%m-%d %H:%M:%S")
        jours_restants = 7 - (datetime.now() - debut).days
        if jours_restants <= 0:
            return False, f"🔴 Essai terminé (7j).\nID de ce PC : {id_machine}\nActive ta licence.", 0, id_machine
        return True, f"🟡 Essai: {jours_restants}j restants - ID de ce PC : {id_machine}", jours_restants, id_machine
    except Exception:
        return True, f"🟢 Essai 7 jours - ID de ce PC : {id_machine}", 7, id_machine
