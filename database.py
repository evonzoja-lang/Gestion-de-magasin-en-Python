import sqlite3
import hashlib
import os, shutil
import sys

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

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = conn.cursor()

def hash_password(password: str):
    salt = os.urandom(16).hex()
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${hashed}"

def verify_password(stored: str, password: str):
    try:
        salt, hashed = stored.split("$")
        check = hashlib.sha256((salt + password).encode()).hexdigest()
        return check == hashed
    except:
        return False

def add_column_if_not_exists(table, column, definition):
    try:
        cur.execute(f"SELECT {column} FROM {table} LIMIT 1")
    except sqlite3.OperationalError:
        try:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            conn.commit()
        except: pass

# ================= TABLES =================
cur.execute("""
CREATE TABLE IF NOT EXISTS utilisateurs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom_complet TEXT NOT NULL,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Vendeur',
    telephone TEXT,
    actif INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS categories(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    description TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS fournisseurs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT,
    telephone TEXT,
    email TEXT,
    adresse TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS produits(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT UNIQUE,
    nom TEXT,
    categorie INTEGER,
    fournisseur INTEGER,
    prix_achat REAL,
    prix_vente REAL,
    stock REAL DEFAULT 0,
    stock_min REAL DEFAULT 5,
    unite TEXT DEFAULT 'pièce',
    FOREIGN KEY(categorie) REFERENCES categories(id),
    FOREIGN KEY(fournisseur) REFERENCES fournisseurs(id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS achats(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_achat TEXT,
    fournisseur INTEGER,
    montant REAL,
    unite TEXT DEFAULT 'pièce',
    FOREIGN KEY(fournisseur) REFERENCES fournisseurs(id)
)
""")

# Table principale
cur.execute("""
CREATE TABLE IF NOT EXISTS detail_achat(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    achat_id INTEGER,
    produit_id INTEGER,
    quantite REAL,
    prix REAL,
    total REAL,
    unite TEXT DEFAULT 'pièce',
    FOREIGN KEY(achat_id) REFERENCES achats(id),
    FOREIGN KEY(produit_id) REFERENCES produits(id)
)
""")

# Table compatibilité - DOIT EXISTER aussi
cur.execute("""
CREATE TABLE IF NOT EXISTS detail_achats(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    achat_id INTEGER,
    produit_id INTEGER,
    quantite REAL,
    prix REAL,
    total REAL,
    unite TEXT DEFAULT 'pièce',
    FOREIGN KEY(achat_id) REFERENCES achats(id),
    FOREIGN KEY(produit_id) REFERENCES produits(id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS ventes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero_facture TEXT UNIQUE,
    date_vente TEXT,
    client TEXT,
    montant REAL DEFAULT 0,
    remise REAL DEFAULT 0,
    montant_paye REAL DEFAULT 0,
    reste REAL DEFAULT 0,
    mode_paiement TEXT,
    utilisateur TEXT,
    observation TEXT,
    unite TEXT DEFAULT 'pièce'
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS detail_vente(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vente_id INTEGER,
    produit_id INTEGER,
    quantite REAL,
    prix_achat REAL,
    prix_vente REAL,
    benefice_unitaire REAL,
    benefice_total REAL,
    total REAL,
    unite TEXT DEFAULT 'pièce',
    FOREIGN KEY(vente_id) REFERENCES ventes(id),
    FOREIGN KEY(produit_id) REFERENCES produits(id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS benefices(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vente_id INTEGER,
    produit_id INTEGER,
    prix_achat REAL,
    prix_vente REAL,
    quantite REAL,
    benefice REAL,
    date_calcul TEXT,
    date_vente TEXT,
    unite TEXT DEFAULT 'pièce',
    FOREIGN KEY(vente_id) REFERENCES ventes(id),
    FOREIGN KEY(produit_id) REFERENCES produits(id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS unites(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT UNIQUE
)
""")

conn.commit()

# ================= MIGRATIONS =================
add_column_if_not_exists("utilisateurs", "permissions", "TEXT DEFAULT 'all'")
add_column_if_not_exists("utilisateurs", "actif", "INTEGER DEFAULT 1")
add_column_if_not_exists("utilisateurs", "telephone", "TEXT")
add_column_if_not_exists("produits", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("achats", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("detail_achat", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("detail_achats", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("ventes", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("detail_vente", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("benefices", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("benefices", "quantite", "REAL DEFAULT 0")

# === MIGRATION DES DONNEES detail_achats -> detail_achat si l'un est vide ===
try:
    cur.execute("SELECT COUNT(*) FROM detail_achat")
    cnt1 = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM detail_achats")
    cnt2 = cur.fetchone()[0]
    if cnt1 == 0 and cnt2 > 0:
        cur.execute("INSERT INTO detail_achat (achat_id, produit_id, quantite, prix, total, unite) SELECT achat_id, produit_id, quantite, prix, total, unite FROM detail_achats")
        conn.commit()
        print(f"✓ Migré {cnt2} lignes detail_achats -> detail_achat")
    elif cnt2 == 0 and cnt1 > 0:
        cur.execute("INSERT INTO detail_achats (achat_id, produit_id, quantite, prix, total, unite) SELECT achat_id, produit_id, quantite, prix, total, unite FROM detail_achat")
        conn.commit()
        print(f"✓ Migré {cnt1} lignes detail_achat -> detail_achats")
except: pass

# ================= COMPTES =================
cur.execute("SELECT COUNT(*) FROM utilisateurs")
if cur.fetchone()[0] == 0:
    cur.execute("INSERT INTO utilisateurs (nom_complet, username, password, role) VALUES (?,?,?,?)",
                ("Administrateur", "admin", hash_password("admin123"), "Admin"))
    cur.execute("INSERT INTO utilisateurs (nom_complet, username, password, role) VALUES (?,?,?,?)",
                ("Vendeur Test", "vendeur", hash_password("1234"), "Vendeur"))
    conn.commit()

unites_defaut = ["pièce", "kg", "g", "litre", "m", "m²", "boîte", "carton", "sachet", "paquet", "bouteille", "rouleau", "sac", "barre"]
for u in unites_defaut:
    try: cur.execute("INSERT OR IGNORE INTO unites (nom) VALUES (?)", (u,))
    except: pass
conn.commit()

# INDEX
index_list = [
    "CREATE INDEX IF NOT EXISTS idx_produits_nom ON produits(nom)",
    "CREATE INDEX IF NOT EXISTS idx_produits_ref ON produits(reference)",
    "CREATE INDEX IF NOT EXISTS idx_produits_stock ON produits(stock)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_date ON ventes(date_vente)",
    "CREATE INDEX IF NOT EXISTS idx_achats_date ON achats(date_achat)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_achat_id ON detail_achat(achat_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achats_achat_id ON detail_achats(achat_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_produit_id ON detail_achat(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achats_produit_id ON detail_achats(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_prod ON benefices(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_date_vente ON benefices(date_vente)",
]
for sql in index_list:
    try: cur.execute(sql)
    except: pass
conn.commit()

try:
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute("PRAGMA synchronous=NORMAL;")
    cur.execute("ANALYZE;")
    conn.commit()
except: pass

if __name__ == "__main__":
    conn.close()
    print(f"✓ Base prête : {DB_PATH}")
else:
    conn.commit()