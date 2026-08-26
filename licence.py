import os, sys, json, hashlib, platform, subprocess
from datetime import datetime, timedelta

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_writable_dir():
    try:
        if os.name == 'nt':
            appdata = os.getenv('APPDATA')
            if appdata:
                path = os.path.join(appdata, "GestionMagasin")
                os.makedirs(path, exist_ok=True)
                return path
    except: pass
    return get_base_dir()

BASE_DIR = get_base_dir()
DATA_DIR = get_writable_dir()
ESSAI_FILE = os.path.join(DATA_DIR, "essai.json")
LICENCE_FILE = os.path.join(DATA_DIR, "licence.json")

SECRET = "GESTION_PRO_EVODE_2026_SECRET_KEY_!@#"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

def get_machine_id():
    try:
        out = subprocess.check_output('wmic csproduct get uuid', shell=True, text=True, stderr=subprocess.DEVNULL)
        uuid = [l.strip() for l in out.splitlines() if l.strip() and "UUID" not in l][0]
        raw = f"{uuid}-{platform.node()}"
    except:
        raw = f"{platform.node()}-{platform.processor()}"
    h = hashlib.sha256(raw.encode()).hexdigest().upper()
    return f"{h[:4]}-{h[4:8]}-{h[8:12]}-{h[12:16]}"

def encode_base32(num, length):
    res = ""
    for _ in range(length):
        res = ALPHABET[num % 32] + res
        num //= 32
    return res

def decode_base32(s):
    num = 0
    for c in s:
        num = num * 32 + ALPHABET.index(c)
    return num

def verifier_cle_avec_expiration(machine_id, cle):
    try:
        clean = cle.replace("-", "").upper()
        if len(clean)!= 25: return False, 0
        exp_code = clean[:3]
        days = decode_base32(exp_code)
        base_date = datetime(2024, 1, 1)
        expire_date = base_date + timedelta(days=days)
        if expire_date < datetime.now():
            return False, -1 # expirée

        for mid in [machine_id, "ALL-PC"]:
            payload = f"{mid}|{days}|{SECRET}"
            h = hashlib.sha256(payload.encode()).hexdigest()
            num1 = int(h[:13], 16)
            num2 = int(h[13:26], 16)
            sig = encode_base32(num1, 12) + encode_base32(num2, 10)
            if clean == exp_code + sig:
                jours_restants = (expire_date - datetime.now()).days
                return True, jours_restants
        return False, 0
    except:
        return False, 0

def verifier_licence():
    machine_id = get_machine_id()
    try:
        if os.path.exists(LICENCE_FILE):
            with open(LICENCE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                cle = data.get("cle", "")
                ok, jours = verifier_cle_avec_expiration(machine_id, cle)
                if ok:
                    msg = f"✅ Licence active - {jours} jours restants" if jours < 8000 else "✅ Licence permanente"
                    return True, msg, jours, machine_id
    except: pass

    try:
        if not os.path.exists(ESSAI_FILE):
            data = {"machine_id": machine_id, "date_debut": datetime.now().isoformat()}
            with open(ESSAI_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return True, "🎁 Essai gratuit - 7 jours restants", 7, machine_id
        else:
            with open(ESSAI_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                debut = datetime.fromisoformat(data["date_debut"])
                jours_restants = 7 - (datetime.now() - debut).days
                if jours_restants > 0:
                    return True, f"🎁 Essai gratuit - {jours_restants} jour(s) restant(s)", jours_restants, machine_id
                else:
                    return False, "❌ Période d'essai expirée - Veuillez activer", 0, machine_id
    except:
        return True, "🎁 Essai gratuit", 7, machine_id

def activer_licence(cle):
    try:
        machine_id = get_machine_id()
        ok, jours = verifier_cle_avec_expiration(machine_id, cle)
        if not ok:
            if jours == -1:
                return False, "❌ Clé expirée"
            return False, f"❌ Clé incorrecte pour ce PC.\nID PC: {machine_id}\nCette clé est pour un autre PC."
        data = {"machine_id": machine_id, "cle": cle, "date_activation": datetime.now().isoformat()}
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(LICENCE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True, f"✅ Licence activée! {jours} jours restants" if jours < 8000 else "✅ Licence permanente activée!"
    except Exception as e:
        return False, f"❌ Erreur: {e}"