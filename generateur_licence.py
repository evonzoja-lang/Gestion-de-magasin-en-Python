import hashlib, platform, subprocess
from datetime import datetime, timedelta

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

def generer_cle_25(machine, expire_str):
    machine = machine.upper().strip()
    expire = datetime.strptime(expire_str, "%Y-%m-%d")
    base_date = datetime(2024, 1, 1)
    days = (expire - base_date).days
    if days < 0: days = 0
    if days > 32767: days = 32767
    exp_code = encode_base32(days, 3)
    payload = f"{machine}|{days}|{SECRET}"
    h = hashlib.sha256(payload.encode()).hexdigest()
    num1 = int(h[:13], 16)
    num2 = int(h[13:26], 16)
    sig = encode_base32(num1, 12) + encode_base32(num2, 10)
    full = exp_code + sig
    return "-".join([full[i:i+5] for i in range(0, 25, 5)])

def generer_licence():
    print("="*65)
    print(" GENERATEUR - GESTION PRO EVODE")
    print(f" ID de ce PC (test): {get_machine_id()}")
    print("="*65)
    client = input("\nNom du client: ").strip() or "Client"
    machine = input(" ID client (ex: F47D-7E9E-2221-E2D7) ou VIDE pour ALL-PC: ").strip().upper() or "ALL-PC"
    try: mois = int(input(" Durée en mois [12]: ").strip() or "12")
    except: mois = 12
    expire_str = (datetime.now() + timedelta(days=mois*30)).strftime("%Y-%m-%d")
    cle = generer_cle_25(machine, expire_str)
    print("\n" + "="*65)
    print(f" Client: {client}\n Machine: {machine}\n Expire: {expire_str}")
    print(f"\n🔑 CLE: {cle}")
    print("="*65)
    with open(f"licence_{client.replace(' ','_')}.txt","w",encoding="utf-8") as f:
        f.write(f"Client: {client}\nID: {machine}\nExpire: {expire_str}\nCLE: {cle}\n")
    print("Fichier sauvegardé.")

if __name__ == "__main__":
    while True:
        generer_licence()
        if input("\nAutre? (o/n): ").lower()!= 'o': break