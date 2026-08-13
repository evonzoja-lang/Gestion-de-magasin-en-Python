import sqlite3
import hashlib
import os
import sys

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")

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
            print(f"✓ Colonne ajoutée: {table}.{column} ({definition})")
            conn.commit()
        except Exception as e:
            print(f"✗ Erreur ajout {table}.{column}: {e}")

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
print("Vérification migrations...")

add_column_if_not_exists("utilisateurs", "permissions", "TEXT DEFAULT 'all'")
add_column_if_not_exists("utilisateurs", "actif", "INTEGER DEFAULT 1")
add_column_if_not_exists("utilisateurs", "telephone", "TEXT")

add_column_if_not_exists("produits", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("achats", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("detail_achat", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("ventes", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("detail_vente", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("benefices", "unite", "TEXT DEFAULT 'pièce'")
add_column_if_not_exists("benefices", "quantite", "REAL DEFAULT 0")

# Compatibilité ancienne table detail_achats
try:
    cur.execute("SELECT unite FROM detail_achats LIMIT 1")
except:
    try:
        cur.execute("ALTER TABLE detail_achats ADD COLUMN unite TEXT DEFAULT 'pièce'")
    except: pass

# ================= COMPTES =================
cur.execute("SELECT COUNT(*) FROM utilisateurs")
if cur.fetchone()[0] == 0:
    admin_pass = hash_password("admin123")
    cur.execute("INSERT INTO utilisateurs (nom_complet, username, password, role) VALUES (?,?,?,?)",
                ("Administrateur", "admin", admin_pass, "Admin"))
    cur.execute("INSERT INTO utilisateurs (nom_complet, username, password, role) VALUES (?,?,?,?)",
                ("Vendeur Test", "vendeur", hash_password("1234"), "Vendeur"))
    conn.commit()
    print("✓ Comptes créés : admin/admin123 et vendeur/1234")

unites_defaut = ["pièce", "kg", "g", "litre", "m", "m²", "boîte", "carton", "sachet", "paquet", "bouteille", "rouleau", "sac", "barre", "rouleau"]
for u in unites_defaut:
    try:
        cur.execute("INSERT OR IGNORE INTO unites (nom) VALUES (?)", (u,))
    except: pass
conn.commit()

# ================= INDEX + OPTIMISATION INTÉGRÉE =================
print("\n📊 Création INDEX (optimisation 7j + produits vendus)...")
index_list = [
    "CREATE INDEX IF NOT EXISTS idx_produits_nom ON produits(nom)",
    "CREATE INDEX IF NOT EXISTS idx_produits_ref ON produits(reference)",
    "CREATE INDEX IF NOT EXISTS idx_produits_stock ON produits(stock)",
    "CREATE INDEX IF NOT EXISTS idx_produits_unite ON produits(unite)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_date ON ventes(date_vente)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_id_desc ON ventes(id DESC)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_numero ON ventes(numero_facture)",
    "CREATE INDEX IF NOT EXISTS idx_detail_vente_vente_id ON detail_vente(vente_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_vente_produit_id ON detail_vente(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_vente_unite ON detail_vente(unite)",
    "CREATE INDEX IF NOT EXISTS idx_achats_date ON achats(date_achat)",
    "CREATE INDEX IF NOT EXISTS idx_achats_id_desc ON achats(id DESC)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_achat_id ON detail_achat(achat_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_produit_id ON detail_achat(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_unite ON detail_achat(unite)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_prod ON benefices(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_vente_id ON benefices(vente_id)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_date_vente ON benefices(date_vente)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_date_calcul ON benefices(date_calcul)",
]
for sql in index_list:
    try:
        cur.execute(sql)
    except: pass
conn.commit()

try:
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute("PRAGMA synchronous=NORMAL;")
    cur.execute("PRAGMA cache_size=-64000;")
    cur.execute("ANALYZE;")
    conn.commit()
except: pass

if __name__ == "__main__":
    conn.close()
    print(f"\n✓ Base prête : {DB_PATH}")
    print("✓ Colonnes unite + stock REAL (kg, litre, pièce...)")
    print("✓ INDEX créés: ventes 7j, produits vendus/achetés, tendances")
    print("✓ Unités: pièce, kg, g, litre, m, boîte, carton, sachet, paquet, bouteille, sac, barre")
else:
    conn.commit()
