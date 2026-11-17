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

# ================= NOUVELLES TABLES : DÉPENSES / DETTES / RESTITUTIONS / CAPITAL =================
# Ajoutées ici pour que `import database` (ou `python database.py`) les crée
# automatiquement, exactement comme les 10 anciennes tables ci-dessus.
# Que du CREATE TABLE / TRIGGER / VIEW ... IF NOT EXISTS : rien d'existant n'est touché.

# --- DÉPENSES : loyer, salaire, transport, électricité, emballage, réparation... ---
cur.execute("""
CREATE TABLE IF NOT EXISTS depenses(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_depense TEXT NOT NULL DEFAULT (date('now','localtime')),
    categorie TEXT NOT NULL,
    libelle TEXT,
    montant REAL NOT NULL DEFAULT 0,
    mode_paiement TEXT,
    utilisateur TEXT,
    observation TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

# --- DETTES ---
# type_dette = 'CLIENT'      : le client NOUS doit (vente à crédit non soldée)
# type_dette = 'FOURNISSEUR' : NOUS devons au fournisseur (achat à crédit non soldé)
cur.execute("""
CREATE TABLE IF NOT EXISTS dettes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_dette TEXT NOT NULL CHECK(type_dette IN ('CLIENT','FOURNISSEUR')),
    tiers TEXT NOT NULL,
    tiers_id INTEGER,
    vente_id INTEGER,
    achat_id INTEGER,
    libelle TEXT,
    montant_initial REAL NOT NULL DEFAULT 0,
    montant_restant REAL NOT NULL DEFAULT 0,
    date_dette TEXT NOT NULL DEFAULT (date('now','localtime')),
    date_echeance TEXT,
    statut TEXT NOT NULL DEFAULT 'EN_COURS' CHECK(statut IN ('EN_COURS','PARTIELLE','SOLDEE')),
    utilisateur TEXT,
    observation TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

# --- RESTITUTIONS / REMBOURSEMENTS DE DETTES ---
# Chaque ligne = un paiement (partiel ou total) sur une dette.
cur.execute("""
CREATE TABLE IF NOT EXISTS restitutions_dettes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dette_id INTEGER NOT NULL,
    date_paiement TEXT NOT NULL DEFAULT (date('now','localtime')),
    montant REAL NOT NULL DEFAULT 0,
    mode_paiement TEXT,
    utilisateur TEXT,
    observation TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(dette_id) REFERENCES dettes(id)
)
""")

# Trigger : à chaque restitution, on déduit du restant et on met à jour le statut.
# Il ne touche qu'aux tables dettes / restitutions_dettes, jamais aux anciennes tables.
cur.execute("DROP TRIGGER IF EXISTS trg_restitution_maj_dette")
cur.execute("""
CREATE TRIGGER trg_restitution_maj_dette
AFTER INSERT ON restitutions_dettes
BEGIN
    UPDATE dettes
    SET montant_restant = MAX(0, montant_restant - NEW.montant),
        statut = CASE
            WHEN MAX(0, montant_restant - NEW.montant) <= 0 THEN 'SOLDEE'
            WHEN MAX(0, montant_restant - NEW.montant) < montant_initial THEN 'PARTIELLE'
            ELSE 'EN_COURS'
        END
    WHERE id = NEW.dette_id;
END
""")

# --- CAPITAL ---
# type_mouvement = 'APPORT'  : tu mets de l'argent dans le magasin (capital augmente)
# type_mouvement = 'RETRAIT' : tu retires de l'argent du magasin (capital diminue)
cur.execute("""
CREATE TABLE IF NOT EXISTS capital(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_mouvement TEXT NOT NULL DEFAULT (date('now','localtime')),
    type_mouvement TEXT NOT NULL CHECK(type_mouvement IN ('APPORT','RETRAIT')),
    montant REAL NOT NULL DEFAULT 0,
    libelle TEXT,
    utilisateur TEXT,
    observation TEXT,
    source TEXT DEFAULT 'MANUEL',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

# --- VUES (lecture seule, ne stockent rien) ---
cur.execute("""
CREATE VIEW IF NOT EXISTS vue_capital AS SELECT total_apports, total_retraits, total_achats, total_retraits_manuels,
            (total_apports + total_achats - total_retraits_manuels) AS capital_actuel
            FROM (SELECT
            IFNULL(SUM(CASE WHEN type_mouvement='APPORT' AND IFNULL(observation,'') NOT LIKE '%Correction stock initial%' THEN montant ELSE 0 END), 0) AS total_apports,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' THEN montant ELSE 0 END), 0) AS total_retraits,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' AND IFNULL(source,'MANUEL')='ACHAT' THEN montant ELSE 0 END), 0) AS total_achats,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' AND IFNULL(source,'MANUEL')<>'ACHAT' THEN montant ELSE 0 END), 0) AS total_retraits_manuels
            FROM capital)
""")

cur.execute("""
CREATE VIEW IF NOT EXISTS vue_dettes_ouvertes AS
SELECT d.*,
    IFNULL((SELECT SUM(montant) FROM restitutions_dettes r WHERE r.dette_id = d.id), 0) AS total_restitue
FROM dettes d
WHERE d.statut != 'SOLDEE'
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

# Capital : colonne source (MANUEL / ACHAT) pour distinguer un achat d'un retrait manuel.
# Un achat est un RETRAIT (l'argent sort), mais on veut l'afficher séparément.
add_column_if_not_exists("capital", "source", "TEXT DEFAULT 'MANUEL'")
# Vue capital : on la recrée avec total_achats + total_retraits_manuels
# (total_retraits reste = TOUS les retraits, achats compris, pour ne rien casser).
cur.execute("DROP VIEW IF EXISTS vue_capital")
cur.execute("""
CREATE VIEW vue_capital AS SELECT total_apports, total_retraits, total_achats, total_retraits_manuels,
            (total_apports + total_achats - total_retraits_manuels) AS capital_actuel
            FROM (SELECT
            IFNULL(SUM(CASE WHEN type_mouvement='APPORT' AND IFNULL(observation,'') NOT LIKE '%Correction stock initial%' THEN montant ELSE 0 END), 0) AS total_apports,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' THEN montant ELSE 0 END), 0) AS total_retraits,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' AND IFNULL(source,'MANUEL')='ACHAT' THEN montant ELSE 0 END), 0) AS total_achats,
            IFNULL(SUM(CASE WHEN type_mouvement='RETRAIT' AND IFNULL(source,'MANUEL')<>'ACHAT' THEN montant ELSE 0 END), 0) AS total_retraits_manuels
            FROM capital)
""")
conn.commit()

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
    # --- Index des nouvelles tables ---
    "CREATE INDEX IF NOT EXISTS idx_depenses_date ON depenses(date_depense)",
    "CREATE INDEX IF NOT EXISTS idx_depenses_categorie ON depenses(categorie)",
    "CREATE INDEX IF NOT EXISTS idx_dettes_type ON dettes(type_dette)",
    "CREATE INDEX IF NOT EXISTS idx_dettes_tiers ON dettes(tiers)",
    "CREATE INDEX IF NOT EXISTS idx_dettes_statut ON dettes(statut)",
    "CREATE INDEX IF NOT EXISTS idx_dettes_vente ON dettes(vente_id)",
    "CREATE INDEX IF NOT EXISTS idx_dettes_achat ON dettes(achat_id)",
    "CREATE INDEX IF NOT EXISTS idx_restitutions_dette ON restitutions_dettes(dette_id)",
    "CREATE INDEX IF NOT EXISTS idx_restitutions_date ON restitutions_dettes(date_paiement)",
    "CREATE INDEX IF NOT EXISTS idx_capital_date ON capital(date_mouvement)",
    "CREATE INDEX IF NOT EXISTS idx_capital_type ON capital(type_mouvement)",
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
    print("✓ Nouvelles tables: depenses, dettes, restitutions_dettes, capital (+ vues vue_capital, vue_dettes_ouvertes)")
else:
    conn.commit()

# ================= FONCTIONS PRATIQUES (utilisées par maj_base.py) =================
# Elles ne s'exécutent pas à l'import : elles servent seulement si un autre
# module les appelle (ex: database.init_db(), database.ajouter_depense()...).
SQL_FILE = os.path.join(BASE_DIR, "migration_depenses_dettes_capital.sql")

def init_db(db_path=None):
    """(Re)crée les 4 nouvelles tables dans la base indiquée. Ne touche à rien d'autre.
    Utilisé par maj_base.py. Si le fichier est importé normalement, les tables
    sont déjà créées plus haut, cet appel ne fait donc rien de plus."""
    db_path = db_path or DB_PATH
    if os.path.exists(SQL_FILE):
        sql = open(SQL_FILE, encoding="utf-8").read()
    else:
        return db_path  # pas de .sql à côté : les tables ont déjà été créées à l'import
    _c = sqlite3.connect(db_path)
    try:
        _c.executescript(sql)
        _c.commit()
    finally:
        _c.close()
    return db_path

def ajouter_depense(db_path=None, date_depense=None, categorie="", libelle="", montant=0,
                    mode_paiement="", utilisateur="", observation=""):
    from datetime import date as _d
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    _cur.execute("""INSERT INTO depenses(date_depense, categorie, libelle, montant, mode_paiement, utilisateur, observation)
                   VALUES(?,?,?,?,?,?,?)""",
                (date_depense or _d.today().isoformat(), categorie, libelle, float(montant or 0),
                 mode_paiement, utilisateur, observation))
    _c.commit(); rid = _cur.lastrowid; _c.close(); return rid

def total_depenses(db_path=None, debut=None, fin=None):
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    q = "SELECT IFNULL(SUM(montant),0) FROM depenses WHERE 1=1"; p = []
    if debut: q += " AND date_depense >= ?"; p.append(debut)
    if fin: q += " AND date_depense <= ?"; p.append(fin)
    _cur.execute(q, p); v = _cur.fetchone()[0]; _c.close(); return v or 0

def ajouter_dette(db_path=None, type_dette="CLIENT", tiers="", montant=0, date_dette=None,
                  date_echeance=None, libelle="", vente_id=None, achat_id=None,
                  utilisateur="", observation=""):
    from datetime import date as _d
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    _cur.execute("""INSERT INTO dettes(type_dette, tiers, libelle, montant_initial, montant_restant,
                                      date_dette, date_echeance, vente_id, achat_id, utilisateur, observation)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (type_dette, tiers, libelle, float(montant or 0), float(montant or 0),
                 date_dette or _d.today().isoformat(), date_echeance, vente_id, achat_id, utilisateur, observation))
    _c.commit(); rid = _cur.lastrowid; _c.close(); return rid

def enregistrer_restitution(db_path=None, dette_id=None, montant=0, date_paiement=None,
                            mode_paiement="", utilisateur="", observation=""):
    """Le trigger met à jour montant_restant + statut tout seul. Retourne (restant, statut)."""
    from datetime import date as _d
    if not dette_id:
        raise ValueError("dette_id requis")
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    _cur.execute("""INSERT INTO restitutions_dettes(dette_id, date_paiement, montant, mode_paiement, utilisateur, observation)
                   VALUES(?,?,?,?,?,?)""",
                (dette_id, date_paiement or _d.today().isoformat(), float(montant or 0),
                 mode_paiement, utilisateur, observation))
    _c.commit()
    _cur.execute("SELECT montant_restant, statut FROM dettes WHERE id=?", (dette_id,))
    row = _cur.fetchone(); _c.close()
    return (row[0], row[1]) if row else (0, "SOLDEE")

def total_dettes_restantes(db_path=None, type_dette=None):
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    q = "SELECT IFNULL(SUM(montant_restant),0) FROM dettes WHERE statut != 'SOLDEE'"; p = []
    if type_dette: q += " AND type_dette = ?"; p.append(type_dette)
    _cur.execute(q, p); v = _cur.fetchone()[0]; _c.close(); return v or 0

def ajouter_mouvement_capital(db_path=None, type_mouvement="APPORT", montant=0, date_mouvement=None,
                              libelle="", utilisateur="", observation="", source="MANUEL"):
    from datetime import date as _d
    if type_mouvement not in ("APPORT", "RETRAIT"):
        raise ValueError("type_mouvement doit être APPORT ou RETRAIT")
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    _cur.execute("""INSERT INTO capital(date_mouvement, type_mouvement, montant, libelle, utilisateur, observation, source)
                   VALUES(?,?,?,?,?,?,?)""",
                (date_mouvement or _d.today().isoformat(), type_mouvement, float(montant or 0),
                 libelle, utilisateur, observation, source))
    _c.commit(); rid = _cur.lastrowid; _c.close(); return rid

def solde_capital(db_path=None):
    _c = sqlite3.connect(db_path or DB_PATH); _cur = _c.cursor()
    _cur.execute("SELECT total_apports, total_retraits, capital_actuel FROM vue_capital")
    row = _cur.fetchone(); _c.close()
    return {"apports": row[0] or 0, "retraits": row[1] or 0, "capital_actuel": row[2] or 0}
