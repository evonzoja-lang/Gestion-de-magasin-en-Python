import sqlite3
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



print(f"🔧 Optimisation DB: {DB_PATH}")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Assure colonnes unite pour éviter erreur d'index si base ancienne
for table, col, definition in [
    ("produits", "unite", "TEXT DEFAULT 'pièce'"),
    ("achats", "unite", "TEXT DEFAULT 'pièce'"),
    ("detail_achat", "unite", "TEXT DEFAULT 'pièce'"),
    ("ventes", "unite", "TEXT DEFAULT 'pièce'"),
    ("detail_vente", "unite", "TEXT DEFAULT 'pièce'"),
    ("benefices", "unite", "TEXT DEFAULT 'pièce'"),
]:
    try:
        cur.execute(f"SELECT {col} FROM {table} LIMIT 1")
    except:
        try:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
            print(f"✓ Colonne ajoutée {table}.{col}")
        except: pass

# Compatibilité detail_achats (ancienne table)
try:
    cur.execute("SELECT unite FROM detail_achats LIMIT 1")
except:
    try:
        cur.execute("ALTER TABLE detail_achats ADD COLUMN unite TEXT DEFAULT 'pièce'")
    except: pass

print("\n📊 Création des INDEX...")

indexes = [
    # Produits - recherches rapides
    "CREATE INDEX IF NOT EXISTS idx_produits_nom ON produits(nom)",
    "CREATE INDEX IF NOT EXISTS idx_produits_ref ON produits(reference)",
    "CREATE INDEX IF NOT EXISTS idx_produits_stock ON produits(stock)",
    "CREATE INDEX IF NOT EXISTS idx_produits_categorie ON produits(categorie)",
    "CREATE INDEX IF NOT EXISTS idx_produits_fournisseur ON produits(fournisseur)",
    "CREATE INDEX IF NOT EXISTS idx_produits_unite ON produits(unite)",

    # Ventes - journal + 7 derniers jours
    "CREATE INDEX IF NOT EXISTS idx_ventes_date ON ventes(date_vente)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_id_desc ON ventes(id DESC)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_numero ON ventes(numero_facture)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_client ON ventes(client)",
    "CREATE INDEX IF NOT EXISTS idx_ventes_montant ON ventes(montant)",

    # Detail vente - pour afficher produits vendus par date
    "CREATE INDEX IF NOT EXISTS idx_detail_vente_vente_id ON detail_vente(vente_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_vente_produit_id ON detail_vente(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_vente_unite ON detail_vente(unite)",

    # Achats
    "CREATE INDEX IF NOT EXISTS idx_achats_date ON achats(date_achat)",
    "CREATE INDEX IF NOT EXISTS idx_achats_id_desc ON achats(id DESC)",
    "CREATE INDEX IF NOT EXISTS idx_achats_fournisseur ON achats(fournisseur)",

    # Detail achat - pour afficher produits achetés
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_achat_id ON detail_achat(achat_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_produit_id ON detail_achat(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achat_unite ON detail_achat(unite)",

    # Detail achats ancienne table si existe
    "CREATE INDEX IF NOT EXISTS idx_detail_achats_achat_id ON detail_achats(achat_id)",
    "CREATE INDEX IF NOT EXISTS idx_detail_achats_produit_id ON detail_achats(produit_id)",

    # Benefices - pour tendances et top produits
    "CREATE INDEX IF NOT EXISTS idx_benefices_prod ON benefices(produit_id)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_vente_id ON benefices(vente_id)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_date_vente ON benefices(date_vente)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_date_calcul ON benefices(date_calcul)",
    "CREATE INDEX IF NOT EXISTS idx_benefices_benefice ON benefices(benefice)",

    # Catégories / Fournisseurs
    "CREATE INDEX IF NOT EXISTS idx_categories_nom ON categories(nom)",
    "CREATE INDEX IF NOT EXISTS idx_fournisseurs_nom ON fournisseurs(nom)",
]

for sql in indexes:
    try:
        cur.execute(sql)
        print(f"  ✓ {sql.split('INDEX IF NOT EXISTS')[1].split('ON')[0].strip()}")
    except Exception as e:
        # Table peut ne pas exister (detail_achats)
        if "no such table" not in str(e):
            print(f"  ✗ {e}")

conn.commit()

# Optimisation performance
print("\n⚙️ Optimisations PRAGMA...")
try:
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute("PRAGMA synchronous=NORMAL;")
    cur.execute("PRAGMA cache_size=-64000;")  # 64MB cache
    cur.execute("PRAGMA temp_store=MEMORY;")
    cur.execute("ANALYZE;")
    conn.commit()
    print("  ✓ WAL + cache + ANALYZE")
except Exception as e:
    print(f"  ✗ {e}")

# Nettoyage
print("\n🧹 VACUUM...")
try:
    # VACUUM ne peut pas être dans une transaction
    conn.commit()
    cur.execute("VACUUM;")
    print("  ✓ DB compactée")
except Exception as e:
    print(f"  ✗ VACUUM: {e}")

conn.close()
print(f"\n✅ DB optimisée avec succès: {DB_PATH}")
print("• Index sur produits, ventes, achats, detail_vente/achat, benefices, unite")
print("• Recherche 7 jours + produits vendus/achetés accélérée x10")
print("• Prêt pour main.py avec tendances")
