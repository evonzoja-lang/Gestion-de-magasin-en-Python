import os, sys, hashlib, uuid, json, base64
from datetime import datetime, timedelta

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
LICENCE_FILE = os.path.join(BASE_DIR, "licence.json")
ESSAI_FILE = os.path.join(BASE_DIR, "essai.json")

SECRET = "GESTION_PRO_EVODE_2026_SECRET_KEY_!@#"  # IDENTIQUE AU GENERATEUR

def get_mac_address():
    """Récupère MAC physique stable XX:XX:XX:XX:XX:XX"""
    try:
        mac_int = uuid.getnode()
        mac_hex = f"{mac_int:012X}"
        mac = ":".join(mac_hex[i:i+2] for i in range(0, 12, 2))
        return mac.upper()
    except:
        return "00:00:00:00:00:00"

def chiffrer(data: str) -> str:
    """Chiffrement utilisé par le générateur"""
    b = base64.b64encode(data.encode()).decode()
    return base64.b64encode((b + SECRET[:10]).encode()).decode()

def dechiffrer(cle: str):
    """Déchiffre une clé licence"""
    try:
        # Inverse du chiffrer
        step1 = base64.b64decode(cle.encode()).decode()
        # Enlève les 10 derniers caractères (SECRET[:10])
        if not step1.endswith(SECRET[:10]):
            return None
        b64_part = step1[:-10]
        json_str = base64.b64decode(b64_part.encode()).decode()
        data = json.loads(json_str)
        return data
    except Exception as e:
        return None

def activer_licence(cle: str):
    """Active avec une clé générée par generateur"""
    cle = cle.strip()
    data = dechiffrer(cle)
    if not data:
        return False, "❌ Clé invalide ou corrompue.\nVérifie que tu as copié toute la clé."

    # Vérifie expiration
    try:
        expire = datetime.strptime(data["expire"], "%Y-%m-%d")
    except:
        return False, "❌ Format date expiration invalide dans la clé."

    # Vérifie MAC si spécifiée
    mac_actuelle = get_mac_address()
    mac_clean_actuelle = mac_actuelle.replace(":", "").upper()
    
    machine_licence = data.get("machine", "ALL-PC").upper().replace(":", "").replace("-", "").strip()
    
    if machine_licence != "ALL-PC" and machine_licence != "":
        # Compare MAC
        if machine_licence != mac_clean_actuelle:
            # Essaie format avec :
            mac_formatted = ":".join([machine_licence[i:i+2] for i in range(0, 12, 2)]) if len(machine_licence)==12 else machine_licence
            return False, f"❌ Licence non valide pour ce PC.\n\nLicence prévue pour:\n{mac_formatted}\n\nCe PC a MAC:\n{mac_actuelle}\n\nContacte l'admin."

    # Vérifie si déjà expirée
    if expire < datetime.now():
        return False, f"❌ Licence déjà expirée le {data['expire']}"

    # Sauvegarde
    try:
        save_data = {
            "client": data.get("client", "Client"),
            "mac": mac_actuelle,
            "machine": data.get("machine", "ALL-PC"),
            "expire": data["expire"],
            "created": data.get("created", ""),
            "cle": cle,
            "date_activation": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        with open(LICENCE_FILE, "w", encoding="utf-8") as f:
            json.dump(save_data, f, indent=2)
        jours = (expire - datetime.now()).days
        return True, f"✅ Licence activée!\n\nClient: {data.get('client')}\nExpire: {data['expire']} ({jours} jours)\nMAC: {mac_actuelle}"
    except Exception as e:
        return False, f"Erreur sauvegarde: {e}"

def verifier_licence():
    """
    Retourne: valide, message, jours_restants, mac_address
    """
    mac_actuelle = get_mac_address()

    # 1. Licence payante existe ?
    if os.path.exists(LICENCE_FILE):
        try:
            with open(LICENCE_FILE, "r", encoding="utf-8") as f:
                lic = json.load(f)
            # Vérifie MAC si licence liée
            machine_lic = lic.get("machine", "ALL-PC").upper().replace(":", "").replace("-", "")
            if machine_lic != "ALL-PC" and machine_lic != "":
                if machine_lic != mac_actuelle.replace(":", "").upper():
                    return False, f"🔴 Licence liée à un autre PC.\nLicence: {lic.get('machine')}\nCe PC MAC: {mac_actuelle}", 0, mac_actuelle
            
            expire = datetime.strptime(lic["expire"], "%Y-%m-%d")
            jours_restants = (expire - datetime.now()).days
            
            if jours_restants < 0:
                return False, f"🔴 Licence expirée le {lic['expire']}\nClient: {lic.get('client')}\nMAC: {mac_actuelle}", 0, mac_actuelle
            
            if jours_restants <= 5:
                return True, f"🟠 Licence expire dans {jours_restants}j ({lic['expire']}) | {lic.get('client')} | MAC: {mac_actuelle}", jours_restants, mac_actuelle
            
            return True, f"🟢 Licence valide jusqu'au {lic['expire']} | {lic.get('client')} | MAC: {mac_actuelle}", jours_restants, mac_actuelle
        except Exception as e:
            return False, f"🔴 Fichier licence corrompu\nMAC: {mac_actuelle}\n{e}", 0, mac_actuelle

    # 2. Pas de licence = essai 7 jours lié à MAC
    if not os.path.exists(ESSAI_FILE):
        try:
            data = {"debut": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "mac": mac_actuelle}
            with open(ESSAI_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return True, f"🟢 Essai 7 jours - MAC: {mac_actuelle}", 7, mac_actuelle
        except:
            return True, f"🟢 Essai 7 jours - MAC: {mac_actuelle}", 7, mac_actuelle
    else:
        try:
            with open(ESSAI_FILE, "r", encoding="utf-8") as f:
                essai = json.load(f)
            # Bloque si changement de carte réseau
            if essai.get("mac") and essai.get("mac") != mac_actuelle:
                return False, f"🔴 Changement PC détecté.\nEssai lié à MAC: {essai.get('mac')}\nActuel: {mac_actuelle}\nContacte admin.", 0, mac_actuelle
            
            debut = datetime.strptime(essai["debut"], "%Y-%m-%d %H:%M:%S")
            jours_ecoules = (datetime.now() - debut).days
            jours_restants = 7 - jours_ecoules
            
            if jours_restants <= 0:
                return False, f"🔴 Essai terminé (7j).\nMAC: {mac_actuelle}\nActive ta licence.", 0, mac_actuelle
            
            return True, f"🟡 Essai: {jours_restants}j restants - MAC: {mac_actuelle}", jours_restants, mac_actuelle
        except:
            return True, f"🟢 Essai 7 jours - MAC: {mac_actuelle}", 7, mac_actuelle
