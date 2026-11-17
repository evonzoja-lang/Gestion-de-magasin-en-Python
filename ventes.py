import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sys, os, sqlite3, tempfile, subprocess
from datetime import datetime, timedelta

try:
    import protection
    protection.proteger()
except:
    pass

try:
    import qrcode
    from PIL import Image, ImageTk, ImageDraw, ImageFont
    QR_OK = True
except:
    QR_OK = False

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")

# ==========================================
# PALETTE OFFICIELLE ADMINLTE COULEURS VIVES
# ==========================================
VIVID = {
    "blue": "#0284C7",        # AdminLTE Primary / Cyan vif
    "blue_dark": "#0369A1",
    "emerald": "#16A34A",     # AdminLTE Success / Émeraude
    "emerald_dark": "#15803D",
    "amber": "#EA580C",       # AdminLTE Warning / Orange
    "amber_dark": "#C2410C",
    "rose": "#DC2626",        # AdminLTE Danger / Rouge
    "rose_dark": "#B91C1C",
    "cyan": "#0891B2",
    "cyan_dark": "#0E7490",
    "violet": "#7C3AED",      # AdminLTE Indigo / Violet
    "violet_dark": "#6D28D9",
    "dark": "#0F172A",        # Header ardoise foncé
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "bg_app": "#F1F5F9"
}

def darken_color(hex_color, factor=0.82):
    try:
        hc = hex_color.lstrip('#')
        r, g, b = tuple(int(hc[i:i+2], 16) for i in (0, 2, 4))
        r = max(0, min(255, int(r * factor)))
        g = max(0, min(255, int(g * factor)))
        b = max(0, min(255, int(b * factor)))
        return f"#{r:02x}{g:02x}{b:02x}"
    except:
        return hex_color

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Dessine un polygone à coins arrondis par interpolation de Bézier"""
    r = radius
    max_r = min(abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    r = max(2, min(r, max_r))
    points = [
        x1 + r, y1,
        x1 + r, y1,
        x2 - r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1 + r,
        x1, y1
    ]
    return canvas.create_polygon(points, **kwargs, smooth=True)

def fmt_full(n):
    """Formatage financier propre avec séparateur d'espace (sans aucun exposant)"""
    try:
        v = float(n or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ")
    except:
        return "0"

def format_montant_tel_quel(n):
    """Affiche le nombre tel quel en toutes lettres numériques (jamais d'exposant comme 1e+06)"""
    try:
        v = float(n or 0)
        if v == int(v):
            return str(int(v))
        return f"{v:.2f}".rstrip('0').rstrip('.')
    except:
        return str(n)

# ========================================================
# GÉNÉRATEURS PDF / EXCEL — HISTORIQUE DES VENTES
# 100 % bibliothèque standard : aucun module à installer,
# ils fonctionnent aussi dans l'exe compilé.
# ========================================================
def _pdf_texte_ventes(s):
    """Échappe les caractères spéciaux PDF et encode en latin-1 (WinAnsi)."""
    s = str(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return s.encode("latin-1", "replace").decode("latin-1")

def _assembler_pdf(contenus, W, H):
    """Assemble les pages (flux de contenu) en un fichier PDF valide."""
    objets = []
    objets.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(len(contenus)))
    objets.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(contenus)} >>".encode("latin-1"))
    objets.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objets.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    for i, contenu in enumerate(contenus):
        objets.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>".encode("latin-1"))
        data = contenu.encode("latin-1", "replace")
        objets.append(f"<< /Length {len(data)} >>\nstream\n".encode("latin-1") + data + b"\nendstream")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for num, obj in enumerate(objets, start=1):
        offsets.append(len(out))
        out += f"{num} 0 obj\n".encode("latin-1") + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objets) + 1}\n".encode("latin-1")
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode("latin-1")
    out += (f"trailer\n<< /Size {len(objets) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF").encode("latin-1")
    return bytes(out)

def generer_pdf_ventes(chemin, lignes, periode, total_montant, total_paye, total_reste, nb_ventes):
    """Écrit le PDF de l'historique des ventes.
    lignes : (id, facture, date, client, montant, paye, reste) déjà formatés en texte.
    """
    W, H = 842, 595  # A4 paysage
    marge = 36
    lignes_par_page = 28
    pages = [lignes[i:i + lignes_par_page] for i in range(0, max(1, len(lignes)), lignes_par_page)] or [[]]
    contenus = []
    for idx_page, page in enumerate(pages):
        ops = []

        def txt(x, y, s, taille=9, gras=False, align="left"):
            s2 = _pdf_texte_ventes(s)
            if align == "right":
                x = x - len(str(s)) * taille * 0.55
            ops.append(f"0 g BT /{'F2' if gras else 'F1'} {taille} Tf {x:.1f} {y:.1f} Td ({s2}) Tj ET")

        def ligne_h(x1, x2, y):
            ops.append(f"{x1:.1f} {y:.1f} m {x2:.1f} {y:.1f} l S")

        def rect(x, y, w, h, gris):
            ops.append(f"{gris} g {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f")

        y = H - 44
        txt(marge, y, "HISTORIQUE DES VENTES", 15, True)
        y -= 16
        txt(marge, y, f"Période : {periode}", 10)
        y -= 14
        txt(marge, y, f"Total montant : {total_montant} FBu   •   Total payé : {total_paye} FBu   •   Total reste : {total_reste} FBu   •   {nb_ventes} vente(s)", 10)
        y -= 10
        ligne_h(marge, W - marge, y)
        y -= 16
        txt(36, y, "ID", 9, True)
        txt(80, y, "N° Facture", 9, True)
        txt(185, y, "Date", 9, True)
        txt(270, y, "Client", 9, True)
        txt(580, y, "Montant", 9, True, "right")
        txt(670, y, "Payé", 9, True, "right")
        txt(760, y, "Reste", 9, True, "right")
        y -= 6
        ligne_h(marge, W - marge, y)
        for k, r in enumerate(page):
            y -= 16
            # Toutes les lignes restent en noir sur fond blanc (pas de fond gris).
            id_, facture, date, client, mont, paye, reste = r
            txt(36, y, str(id_), 9)
            txt(80, y, str(facture)[:18], 9)
            txt(185, y, str(date)[:10], 9)
            txt(270, y, str(client)[:34], 9)
            txt(580, y, str(mont), 9, align="right")
            txt(670, y, str(paye), 9, align="right")
            txt(760, y, str(reste), 9, align="right")
        txt(marge, 26, f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')} — Gestion de Magasin Pro", 8)
        txt(W - marge, 26, f"Page {idx_page + 1} / {len(pages)}", 8, align="right")
        contenus.append("\n".join(ops))
    with open(chemin, "wb") as f:
        f.write(_assembler_pdf(contenus, W, H))

def _xlsx_texte_ventes(s):
    import xml.sax.saxutils as _xu
    return _xu.escape(str(s))

def _xlsx_nombre_ventes(texte):
    """'26 900 000' -> 26900000 pour Excel."""
    try:
        v = float(str(texte).replace(" ", "").replace("\u00a0", "").replace(",", "."))
        return int(v) if v == int(v) else v
    except Exception:
        return 0

def _xlsx_cellule_ventes(col, ligne, valeur, style=0, est_nombre=False):
    ref = f"{col}{ligne}"
    if est_nombre:
        return f'<c r="{ref}" s="{style}"><v>{valeur}</v></c>'
    return (f'<c r="{ref}" s="{style}" t="inlineStr">'
            f"<is><t>{_xlsx_texte_ventes(valeur)}</t></is></c>")

def generer_excel_ventes(chemin, lignes, periode, total_montant, total_paye, total_reste, nb_ventes):
    """Écrit le fichier Excel (.xlsx) de l'historique des ventes (vrai format OOXML)."""
    import zipfile
    cols = "ABCDEFG"
    lignes_xml = []

    def ranger(n, cellules):
        lignes_xml.append(f'<row r="{n}">' + "".join(cellules) + "</row>")

    ranger(1, [_xlsx_cellule_ventes("A", 1, "HISTORIQUE DES VENTES", style=1)])
    ranger(2, [_xlsx_cellule_ventes("A", 2, f"Période : {periode}", style=0)])
    ranger(3, [_xlsx_cellule_ventes("A", 3, f"Total montant : {total_montant} FBu   •   Total payé : {total_paye} FBu   •   Total reste : {total_reste} FBu   •   {nb_ventes} vente(s)", style=0)])
    ranger(4, [])
    headers = ["ID", "N° Facture", "Date", "Client", "Montant", "Payé", "Reste"]
    ranger(5, [_xlsx_cellule_ventes(c, 5, h, style=2) for c, h in zip(cols, headers)])
    n = 6
    for r in lignes:
        id_, facture, date, client, mont, paye, reste = r
        ranger(n, [
            _xlsx_cellule_ventes("A", n, str(id_)),
            _xlsx_cellule_ventes("B", n, str(facture)),
            _xlsx_cellule_ventes("C", n, str(date)[:10]),
            _xlsx_cellule_ventes("D", n, str(client)),
            _xlsx_cellule_ventes("E", n, _xlsx_nombre_ventes(mont), est_nombre=True),
            _xlsx_cellule_ventes("F", n, _xlsx_nombre_ventes(paye), est_nombre=True),
            _xlsx_cellule_ventes("G", n, _xlsx_nombre_ventes(reste), est_nombre=True),
        ])
        n += 1
    ranger(n, [])
    ranger(n + 1, [_xlsx_cellule_ventes("A", n + 1, "TOTAL", style=1),
                   _xlsx_cellule_ventes("E", n + 1, _xlsx_nombre_ventes(total_montant), style=1, est_nombre=True),
                   _xlsx_cellule_ventes("F", n + 1, _xlsx_nombre_ventes(total_paye), style=1, est_nombre=True),
                   _xlsx_cellule_ventes("G", n + 1, _xlsx_nombre_ventes(total_reste), style=1, est_nombre=True)])

    content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>")
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>")
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Historique Ventes" sheetId="1" r:id="rId1"/></sheets></workbook>')
    wb_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>")
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        # Toutes les polices en noir, aucun fond coloré : tout l'export est noir sur blanc.
        '<fonts count="2"><font><color rgb="FF000000"/><sz val="11"/><name val="Calibri"/></font>'
        '<font><color rgb="FF000000"/><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="2"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="3">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="1" fillId="1" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
        "</cellXfs>"
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        "</styleSheet>")
    feuille = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
        '<sheetViews><sheetView workbookViewId="0" showGridLines="0"/></sheetViews>'
        '<cols><col min="1" max="1" width="8" customWidth="1"/>'
        '<col min="2" max="2" width="16" customWidth="1"/>'
        '<col min="3" max="3" width="13" customWidth="1"/>'
        '<col min="4" max="4" width="32" customWidth="1"/>'
        '<col min="5" max="5" width="15" customWidth="1"/>'
        '<col min="6" max="6" width="15" customWidth="1"/>'
        '<col min="7" max="7" width="15" customWidth="1"/></cols>'
        "<sheetData>" + "".join(lignes_xml) + "</sheetData>"
        '<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/>'
        '<pageSetup orientation="landscape" paperSize="9" fitToWidth="1" fitToHeight="0"/>'
        "</worksheet>")
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/worksheets/sheet1.xml", feuille)
        z.writestr("xl/styles.xml", styles)

# ==========================================
# COMPOSANT : CARTE SMALL-BOX ADMINLTE
# ==========================================
class AdminLteSmallBox(tk.Frame):
    """Véritable Small-Box AdminLTE à fond plein vif avec icône en filigrane et footer."""
    def __init__(self, parent, title, value="0", subtitle="", icon="💰",
                 bg_color=VIVID["blue"], footer_text="Statistiques Caisse", **kwargs):
        super().__init__(parent, bg=bg_color, highlightbackground=VIVID["border"], highlightthickness=0, **kwargs)
        self.bg_color = bg_color
        footer_bg = darken_color(bg_color, 0.80)

        body = tk.Frame(self, bg=bg_color)
        body.pack(fill="both", expand=True, padx=14, pady=(10, 6))

        top_row = tk.Frame(body, bg=bg_color)
        top_row.pack(fill="x")

        self.lbl_val = tk.Label(top_row, text=value, font=("Segoe UI", 17, "bold"), bg=bg_color, fg="#FFFFFF")
        self.lbl_val.pack(side="left", anchor="w")

        tk.Label(top_row, text=icon, font=("Segoe UI", 24), bg=bg_color, fg="#FFFFFF").pack(side="right", anchor="e")

        tk.Label(body, text=title.upper(), font=("Segoe UI", 8, "bold"), bg=bg_color, fg="#F1F5F9").pack(anchor="w", pady=(2, 0))
        self.lbl_sub = tk.Label(body, text=subtitle, font=("Segoe UI", 8), bg=bg_color, fg="#E2E8F0")
        self.lbl_sub.pack(anchor="w")

        footer = tk.Frame(self, bg=footer_bg, height=22)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self.lbl_footer = tk.Label(footer, text=footer_text + "  ›", font=("Segoe UI", 7, "bold"), bg=footer_bg, fg="#FFFFFF")
        self.lbl_footer.pack(expand=True)

    def set_val(self, val, sub=""):
        self.lbl_val.config(text=str(val))
        if sub:
            self.lbl_sub.config(text=str(sub))

# ==========================================
# BOUTON MODERNE ARRONDI
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, icon="", bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"],
                 text_color="white", width=130, height=36, radius=10, font=("Segoe UI", 9, "bold"), bg_parent=VIVID["card"]):
        super().__init__(parent, width=width, height=height, bg=bg_parent, highlightthickness=0, bd=0, cursor="hand2")
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.radius = radius
        self.font = font
        self.full_text = f"{icon}  {text}".strip() if icon else text
        self.w = width
        self.h = height

        self.poly = draw_rounded_rect(self, 1, 1, width - 1, height - 1, radius=self.radius, fill=self.bg_color, outline="")
        self.txt = self.create_text(width // 2, height // 2, text=self.full_text, fill=self.text_color, font=self.font)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", lambda e: self.command() if self.command else None)

    def _on_enter(self, e):
        self.itemconfig(self.poly, fill=self.hover_color)

    def _on_leave(self, e):
        self.itemconfig(self.poly, fill=self.bg_color)

# ==========================================
# COMPOSANT PRINCIPAL : CAISSE DE VENTES
# ==========================================
class PageVentes(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=VIVID["bg_app"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        # Connexion SQLite dédiée, propre et indépendante
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cur = self.conn.cursor()

        self.panier = []
        self.produits_dict = {}
        self.produits_liste_complete = []
        self.historique_complet = []
        self.vente_en_modification = None

        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.charger_produits()
        self.charger_historique()
        self.nouveau_numero()

    # ============================================================
    # CORRECTION 1 : MIGRATION AUTO DU SCHEMA (erreur "no such column: paye")
    # L'ancien verifier_schema() ne testait que "unite".
    # On ajoute maintenant TOUTES les colonnes utilisées par le code,
    # sans jamais effacer les données existantes.
    # ============================================================
    def _colonnes(self, table):
        try:
            self.cur.execute(f"PRAGMA table_info({table})")
            return [r[1] for r in self.cur.fetchall()]
        except:
            return []

    def _assurer_colonnes(self, table, colonnes):
        # colonnes = [(nom, type_sql, defaut_sql)]
        exist = self._colonnes(table)
        for nom, typ, defaut in colonnes:
            if nom not in exist:
                try:
                    self.cur.execute(f"ALTER TABLE {table} ADD COLUMN {nom} {typ} DEFAULT {defaut}")
                except Exception as e:
                    print(f"Migration {table}.{nom} impossible: {e}")
        try:
            self.conn.commit()
        except:
            pass

    def verifier_schema(self):
        self._assurer_colonnes("produits", [
            ("unite", "TEXT", "'pièce'"),
            ("prix_achat", "REAL", "0"),
            ("prix_vente", "REAL", "0"),
            ("stock", "REAL", "0"),
        ])
        # Table ventes : c'est elle qui causait le crash (paye, remise...)
        self._assurer_colonnes("ventes", [
            ("numero_facture", "TEXT", "''"),
            ("date_vente", "TEXT", "''"),
            ("client", "TEXT", "'Client Comptoir'"),
            ("montant", "REAL", "0"),
            ("remise", "REAL", "0"),
            ("paye", "REAL", "0"),
            ("montant_paye", "REAL", "0"),
            ("reste", "REAL", "0"),
            ("mode_paiement", "TEXT", "'Cash'"),
            ("utilisateur", "TEXT", "'Admin'"),
            ("observation", "TEXT", "''"),
            ("unite", "TEXT", "'pièce'"),
        ])
        self._assurer_colonnes("detail_vente", [
            ("vente_id", "INTEGER", "0"),
            ("produit_id", "INTEGER", "0"),
            ("quantite", "REAL", "0"),
            ("prix_achat", "REAL", "0"),
            ("prix_vente", "REAL", "0"),
            ("total", "REAL", "0"),
            ("benefice_unitaire", "REAL", "0"),
            ("benefice_total", "REAL", "0"),
            ("unite", "TEXT", "'pièce'"),
        ])
        self._assurer_colonnes("benefices", [
            ("vente_id", "INTEGER", "0"),
            ("produit_id", "INTEGER", "0"),
            ("prix_achat", "REAL", "0"),
            ("prix_vente", "REAL", "0"),
            ("quantite", "REAL", "0"),
            ("benefice", "REAL", "0"),
            ("date_calcul", "TEXT", "''"),
            ("unite", "TEXT", "'pièce'"),
        ])
        # Si paye était vide pour les anciennes ventes, on le remplit = montant - reste
        try:
            self.cur.execute("UPDATE ventes SET paye = montant - COALESCE(reste, 0) WHERE (paye IS NULL OR paye = 0) AND COALESCE(reste, 0) > 0")
            self.conn.commit()
        except:
            pass
        # Table dettes : c'est ici que le reste impayé s'enregistre AUTOMATIQUEMENT
        # à la validation d'une vente à crédit (même schéma que dettes.py).
        try:
            self.cur.execute("""CREATE TABLE IF NOT EXISTS dettes(
                id INTEGER PRIMARY KEY AUTOINCREMENT, type_dette TEXT NOT NULL CHECK(type_dette IN ('CLIENT','FOURNISSEUR')),
                tiers TEXT NOT NULL, tiers_id INTEGER, vente_id INTEGER, achat_id INTEGER, libelle TEXT,
                montant_initial REAL NOT NULL DEFAULT 0, montant_restant REAL NOT NULL DEFAULT 0,
                date_dette TEXT NOT NULL DEFAULT (date('now','localtime')), date_echeance TEXT,
                statut TEXT NOT NULL DEFAULT 'EN_COURS' CHECK(statut IN ('EN_COURS','PARTIELLE','SOLDEE')),
                utilisateur TEXT, observation TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            self.conn.commit()
        except Exception as e:
            print("Création table dettes impossible:", e)
        # Synchro des deux colonnes "payé" : ventes.py écrit "paye", le trigger
        # Dettes met à jour "montant_paye". Les deux doivent dire la même chose,
        # sinon l'historique afficherait un payé périmé après un remboursement.
        try:
            self.cur.execute("UPDATE ventes SET montant_paye = COALESCE(paye, 0) WHERE montant_paye IS NULL OR montant_paye = 0")
            self.cur.execute("UPDATE ventes SET paye = COALESCE(montant_paye, 0) WHERE paye IS NULL OR (paye = 0 AND montant_paye > 0)")
            self.conn.commit()
        except:
            pass

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except:
            pass

        style.configure(
            "AdminLTE.Treeview",
            background="#FFFFFF",
            foreground=VIVID["dark"],
            rowheight=32,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9),
            borderwidth=0
        )
        style.configure(
            "AdminLTE.Treeview.Heading",
            background=VIVID["dark"],
            foreground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(6, 8)
        )
        style.map(
            "AdminLTE.Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", VIVID["blue"])]
        )

    def detruire(self):
        try:
            self.conn.close()
        except:
            pass
        self.destroy()

    def action_retour(self):
        if self.on_retour:
            self.on_retour()

    def nouveau_numero(self):
        num = f"FACT-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.txtNumero.config(state="normal")
        self.txtNumero.delete(0, tk.END)
        self.txtNumero.insert(0, num)
        self.txtNumero.config(state="readonly")

    def creer_interface(self):
        # 1. EN-TÊTE SUPÉRIEUR SLATE AVEC BOUTON RETOUR
        header = tk.Frame(self, bg=VIVID["dark"], height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        left_zone = tk.Frame(header, bg=VIVID["dark"])
        left_zone.pack(side="left", fill="y", padx=16)

        # Bouton Retour interactif
        if self.on_retour:
            btn_box = tk.Canvas(left_zone, width=175, height=36, bg=VIVID["dark"], bd=0, highlightthickness=0, cursor="hand2")
            btn_box.pack(side="left", pady=14)
            poly = draw_rounded_rect(btn_box, 1, 1, 174, 35, radius=10, fill="#1E293B", outline="#334155")
            text_icon = btn_box.create_text(22, 18, text="←", fill="#38BDF8", font=("Segoe UI", 12, "bold"))
            text_lbl = btn_box.create_text(85, 18, text="Tableau de bord", fill="#F8FAFC", font=("Segoe UI", 9, "bold"))
            badge_rect = draw_rounded_rect(btn_box, 136, 6, 166, 30, radius=5, fill="#0F172A", outline="#475569")
            text_badge = btn_box.create_text(151, 18, text="Échap", fill="#94A3B8", font=("Segoe UI", 7, "bold"))

            def _on_enter(e):
                btn_box.itemconfig(poly, fill=VIVID["blue"], outline="#38BDF8")
                btn_box.itemconfig(text_icon, fill="#FFFFFF")
                btn_box.itemconfig(text_lbl, fill="#FFFFFF")

            def _on_leave(e):
                btn_box.itemconfig(poly, fill="#1E293B", outline="#334155")
                btn_box.itemconfig(text_icon, fill="#38BDF8")
                btn_box.itemconfig(text_lbl, fill="#F8FAFC")

            btn_box.bind("<Enter>", _on_enter)
            btn_box.bind("<Leave>", _on_leave)
            btn_box.bind("<Button-1>", lambda e: self.action_retour())

            sep = tk.Frame(left_zone, bg="#334155", width=1, height=26)
            sep.pack(side="left", padx=14, pady=19)

        titre_box = tk.Frame(left_zone, bg=VIVID["dark"])
        titre_box.pack(side="left", fill="y", pady=11)
        tk.Label(titre_box, text="💰 CAISSE ENREGISTREUSE & FACTURATION", font=("Segoe UI", 13, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(titre_box, text="Saisie rapide des ventes, encaissement, tickets 58mm & gestion de stock", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        right_zone = tk.Frame(header, bg=VIVID["dark"])
        right_zone.pack(side="right", padx=16)

        self.lbl_mode = tk.Label(right_zone, text="MODE: NOUVELLE VENTE", font=("Segoe UI", 9, "bold"), bg="#1E293B", fg="#38BDF8", padx=12, pady=6)
        self.lbl_mode.pack(side="right")

        # 2. CARTES STATISTIQUES EN LIGNE ADMINLTE
        kpi_bar = tk.Frame(self, bg=VIVID["bg_app"])
        kpi_bar.pack(fill="x", padx=16, pady=(10, 4))
        for i in range(4):
            kpi_bar.columnconfigure(i, weight=1, uniform="kpi")

        self.box_ca_jour = AdminLteSmallBox(kpi_bar, "CA Du Jour", "0 FBu", "0 ventes aujourd'hui", icon="💵", bg_color=VIVID["blue"], footer_text="Recettes Journalières")
        self.box_ca_jour.grid(row=0, column=0, padx=4, sticky="nsew")

        self.box_panier = AdminLteSmallBox(kpi_bar, "Total Panier Actuel", "0 FBu", "0 article(s)", icon="🛒", bg_color=VIVID["emerald"], footer_text="Montant en Cours")
        self.box_panier.grid(row=0, column=1, padx=4, sticky="nsew")

        self.box_creances = AdminLteSmallBox(kpi_bar, "Reste à Recouvrer", "0 FBu", "Créances clients", icon="⏳", bg_color=VIVID["amber"], footer_text="Suivi des Crédits")
        self.box_creances.grid(row=0, column=2, padx=4, sticky="nsew")

        self.box_ventes_tot = AdminLteSmallBox(kpi_bar, "Total Factures", "0", "Historique enregistré", icon="📋", bg_color=VIVID["violet"], footer_text="Registre Global")
        self.box_ventes_tot.grid(row=0, column=3, padx=4, sticky="nsew")

        # 3. CORPS DIVISÉ EN DEUX COLONNES
        body = tk.Frame(self, bg=VIVID["bg_app"])
        body.pack(fill="both", expand=True, padx=16, pady=6)
        body.columnconfigure(0, weight=6)
        body.columnconfigure(1, weight=4)
        body.rowconfigure(0, weight=1)

        # COLONNE GAUCHE : SAISIE & PANIER
        col_gauche = tk.Frame(body, bg=VIVID["bg_app"])
        col_gauche.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        # A. Fiche Client & Facture
        cadre_fact = tk.Frame(col_gauche, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        cadre_fact.pack(fill="x", pady=(0, 6))
        inner_fact = tk.Frame(cadre_fact, bg=VIVID["card"], padx=12, pady=8)
        inner_fact.pack(fill="x")

        tk.Label(inner_fact, text="N° Facture :", font=("Segoe UI", 9, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=0, sticky="w", padx=4)
        self.txtNumero = tk.Entry(inner_fact, width=18, font=("Consolas", 10, "bold"), bg="#F8FAFC", bd=0, highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtNumero.grid(row=0, column=1, padx=4, ipady=4)

        tk.Label(inner_fact, text="Date :", font=("Segoe UI", 9, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=2, sticky="w", padx=(12, 4))
        self.txtDate = tk.Entry(inner_fact, width=12, font=("Segoe UI", 9), bg="#F8FAFC", bd=0, highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtDate.grid(row=0, column=3, padx=4, ipady=4)
        self.txtDate.insert(0, datetime.now().strftime("%d-%m-%Y"))

        tk.Label(inner_fact, text="Client :", font=("Segoe UI", 9, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=4, sticky="w", padx=(12, 4))
        self.txtClient = tk.Entry(inner_fact, width=22, font=("Segoe UI", 9), bg="#F8FAFC", bd=0, highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtClient.grid(row=0, column=5, padx=4, ipady=4)
        self.txtClient.insert(0, "Client Comptoir")

        # B. Ligne d'ajout de produit
        cadre_prod = tk.Frame(col_gauche, bg="#EFF6FF", highlightbackground="#BFDBFE", highlightthickness=1)
        cadre_prod.pack(fill="x", pady=(0, 6))
        inner_prod = tk.Frame(cadre_prod, bg="#EFF6FF", padx=10, pady=8)
        inner_prod.pack(fill="x")

        tk.Label(inner_prod, text="Recherche :", font=("Segoe UI", 9, "bold"), bg="#EFF6FF", fg=VIVID["blue_dark"]).grid(row=0, column=0, sticky="w", padx=2)
        self.txtRechercheProd = tk.Entry(inner_prod, width=12, font=("Segoe UI", 9), bg="white", bd=0, highlightbackground="#BFDBFE", highlightthickness=1)
        self.txtRechercheProd.grid(row=0, column=1, padx=4, ipady=3)
        self.txtRechercheProd.bind("<KeyRelease>", self.filtrer_produits)

        tk.Label(inner_prod, text="Article :", font=("Segoe UI", 9, "bold"), bg="#EFF6FF", fg=VIVID["blue_dark"]).grid(row=0, column=2, sticky="w", padx=(6, 2))
        self.comboProduit = ttk.Combobox(inner_prod, width=24, state="readonly")
        self.comboProduit.grid(row=0, column=3, padx=4)
        self.comboProduit.bind("<<ComboboxSelected>>", self.on_produit_select)

        tk.Label(inner_prod, text="Stock :", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg="#64748B").grid(row=0, column=4, sticky="w", padx=(6, 2))
        self.txtStock = tk.Entry(inner_prod, width=7, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", bd=0, justify="center", state="readonly")
        self.txtStock.grid(row=0, column=5, padx=2, ipady=3)

        tk.Label(inner_prod, text="Prix U. :", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg="#64748B").grid(row=0, column=6, sticky="w", padx=(6, 2))
        self.txtPrixVente = tk.Entry(inner_prod, width=9, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", bd=0, justify="right", state="readonly")
        self.txtPrixVente.grid(row=0, column=7, padx=2, ipady=3)

        tk.Label(inner_prod, text="Qté :", font=("Segoe UI", 9, "bold"), bg="#EFF6FF", fg=VIVID["blue_dark"]).grid(row=0, column=8, sticky="w", padx=(6, 2))
        self.txtQte = tk.Entry(inner_prod, width=6, font=("Segoe UI", 9, "bold"), bg="white", bd=0, justify="center", highlightbackground="#93C5FD", highlightthickness=1)
        self.txtQte.grid(row=0, column=9, padx=2, ipady=3)
        self.txtQte.insert(0, "1")
        self.txtQte.bind("<Return>", lambda e: self.ajouter_panier())

        RoundedButton(inner_prod, "Ajouter", command=self.ajouter_panier, icon="＋", bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"],
                      width=95, height=30, radius=6, bg_parent="#EFF6FF").grid(row=0, column=10, padx=(8, 2))

        # C. Tableau du Panier
        cadre_panier = tk.Frame(col_gauche, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        cadre_panier.pack(fill="both", expand=True, pady=(0, 6))

        cols_p = ("id", "nom", "qte", "unite", "pv", "total")
        self.table_panier = ttk.Treeview(cadre_panier, columns=cols_p, show="headings", style="AdminLTE.Treeview")

        self.table_panier.heading("id", text="ID")
        self.table_panier.heading("nom", text="Désignation Produit")
        self.table_panier.heading("qte", text="Qté")
        self.table_panier.heading("unite", text="Unité")
        self.table_panier.heading("pv", text="Prix Vente")
        self.table_panier.heading("total", text="Total Ligne")

        self.table_panier.column("id", width=40, anchor="center")
        self.table_panier.column("nom", width=220, anchor="w")
        self.table_panier.column("qte", width=65, anchor="center")
        self.table_panier.column("unite", width=65, anchor="center")
        self.table_panier.column("pv", width=95, anchor="e")
        self.table_panier.column("total", width=110, anchor="e")

        sc_p = ttk.Scrollbar(cadre_panier, orient="vertical", command=self.table_panier.yview)
        self.table_panier.configure(yscrollcommand=sc_p.set)
        self.table_panier.pack(side="left", fill="both", expand=True)
        sc_p.pack(side="right", fill="y")

        # D. Bandeau inférieur de validation & encaissement
        barre_pay = tk.Frame(col_gauche, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        barre_pay.pack(fill="x")
        inner_pay = tk.Frame(barre_pay, bg=VIVID["card"], padx=10, pady=8)
        inner_pay.pack(fill="x")

        tk.Label(inner_pay, text="Total :", font=("Segoe UI", 10, "bold"), bg=VIVID["card"]).grid(row=0, column=0, padx=4)
        self.lblTotalFacture = tk.Label(inner_pay, text="0 FBu", font=("Segoe UI", 13, "bold"), fg=VIVID["emerald_dark"], bg=VIVID["card"])
        self.lblTotalFacture.grid(row=0, column=1, padx=(0, 10))

        tk.Label(inner_pay, text="Remise :", font=("Segoe UI", 8, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=2, padx=2)
        self.txtRemise = tk.Entry(inner_pay, width=8, font=("Segoe UI", 9), bg="#F8FAFC", bd=0, justify="right", highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtRemise.grid(row=0, column=3, padx=4, ipady=3)
        self.txtRemise.insert(0, "0")
        self.txtRemise.bind("<KeyRelease>", self.calcul_reste)

        tk.Label(inner_pay, text="Payé :", font=("Segoe UI", 8, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=4, padx=2)
        self.txtPaye = tk.Entry(inner_pay, width=9, font=("Segoe UI", 9, "bold"), bg="#F8FAFC", bd=0, justify="right", highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtPaye.grid(row=0, column=5, padx=4, ipady=3)
        self.txtPaye.insert(0, "0")
        self.txtPaye.bind("<KeyRelease>", self.calcul_reste)

        tk.Label(inner_pay, text="Reste :", font=("Segoe UI", 8, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=6, padx=2)
        self.lblReste = tk.Label(inner_pay, text="0 FBu", font=("Segoe UI", 10, "bold"), fg=VIVID["rose"], bg=VIVID["card"])
        self.lblReste.grid(row=0, column=7, padx=(0, 10))

        tk.Label(inner_pay, text="Mode :", font=("Segoe UI", 8, "bold"), bg=VIVID["card"], fg="#64748B").grid(row=0, column=8, padx=2)
        self.comboPaiement = ttk.Combobox(inner_pay, width=12, values=["Cash", "Mobile Money", "Banque", "Crédit"], state="readonly")
        self.comboPaiement.grid(row=0, column=9, padx=4)
        self.comboPaiement.set("Cash")

        RoundedButton(inner_pay, "Valider", command=self.valider_vente, icon="✓", bg_color=VIVID["emerald"], hover_color=VIVID["emerald_dark"],
                      width=95, height=32, radius=8).grid(row=0, column=10, padx=4)

        RoundedButton(inner_pay, "Annuler", command=self.annuler_panier, icon="↺", bg_color="#64748B", hover_color="#475569",
                      width=90, height=32, radius=8).grid(row=0, column=11, padx=4)

        # Observation optionnelle
        obs_frame = tk.Frame(col_gauche, bg=VIVID["bg_app"])
        obs_frame.pack(fill="x", pady=(4, 0))
        tk.Label(obs_frame, text="Note / Observation facture :", font=("Segoe UI", 8), bg=VIVID["bg_app"], fg="#64748B").pack(side="left")
        self.txtObservation = tk.Entry(obs_frame, font=("Segoe UI", 8), bg="white", bd=0, highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtObservation.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=2)

        # COLONNE DROITE : HISTORIQUE DES FACTURES & IMPRESSION
        col_droite = tk.Frame(body, bg=VIVID["bg_app"])
        col_droite.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        cadre_hist = tk.Frame(col_droite, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        cadre_hist.pack(fill="both", expand=True)

        hist_top = tk.Frame(cadre_hist, bg=VIVID["card"], padx=10, pady=8)
        hist_top.pack(fill="x")
        tk.Label(hist_top, text="📋 HISTORIQUE DES VENTES", font=("Segoe UI", 10, "bold"), bg=VIVID["card"], fg=VIVID["dark"]).pack(side="left")

        # Exports de TOUT l'historique affiché (toutes les opérations,
        # pas seulement la vente sélectionnée comme le ticket).
        RoundedButton(hist_top, "Exporter PDF", command=self.exporter_historique_pdf, icon="📄",
                      bg_color=VIVID["rose"], hover_color=VIVID["rose_dark"],
                      width=125, height=28, bg_parent=VIVID["card"]).pack(side="left", padx=(10, 2))
        RoundedButton(hist_top, "Exporter Excel", command=self.exporter_historique_excel, icon="📊",
                      bg_color=VIVID["emerald"], hover_color=VIVID["emerald_dark"],
                      width=135, height=28, bg_parent=VIVID["card"]).pack(side="left", padx=2)

        self.txtRechercheHist = tk.Entry(hist_top, width=15, font=("Segoe UI", 8), bg="#F8FAFC", bd=0, highlightbackground=VIVID["border"], highlightthickness=1)
        self.txtRechercheHist.pack(side="right", ipady=3)
        self.txtRechercheHist.bind("<KeyRelease>", self.filtrer_historique)
        tk.Label(hist_top, text="🔍", font=("Segoe UI", 8), bg=VIVID["card"]).pack(side="right", padx=2)

        # Table Historique : Montant / Payé / Reste — les VRAIES valeurs
        # (Payé = montant_paye mis à jour par le trigger Dettes, sinon paye).
        cols_h = ("id", "num", "date", "client", "montant", "paye", "reste")
        self.table_hist = ttk.Treeview(cadre_hist, columns=cols_h, show="headings", style="AdminLTE.Treeview")
        self.table_hist.heading("id", text="ID")
        self.table_hist.heading("num", text="Facture")
        self.table_hist.heading("date", text="Date")
        self.table_hist.heading("client", text="Client")
        self.table_hist.heading("montant", text="Montant")
        self.table_hist.heading("paye", text="Payé")
        self.table_hist.heading("reste", text="Reste")

        self.table_hist.column("id", width=35, anchor="center")
        self.table_hist.column("num", width=95, anchor="center")
        self.table_hist.column("date", width=80, anchor="center")
        self.table_hist.column("client", width=110, anchor="w")
        self.table_hist.column("montant", width=85, anchor="e")
        self.table_hist.column("paye", width=85, anchor="e")
        self.table_hist.column("reste", width=75, anchor="e")

        sc_h = ttk.Scrollbar(cadre_hist, orient="vertical", command=self.table_hist.yview)
        self.table_hist.configure(yscrollcommand=sc_h.set)
        self.table_hist.pack(side="left", fill="both", expand=True)
        sc_h.pack(side="right", fill="y")
        self.table_hist.bind("<Double-1>", lambda e: self.charger_vente_pour_modif())

        # Barre d'actions d'impression & gestion historique
        hist_actions = tk.Frame(col_droite, bg=VIVID["card"], highlightbackground=VIVID["border"], highlightthickness=1)
        hist_actions.pack(fill="x", pady=(6, 0))
        inner_act = tk.Frame(hist_actions, bg=VIVID["card"], padx=8, pady=8)
        inner_act.pack(fill="x")

        RoundedButton(inner_act, "Ticket QR 58mm", command=self.imprimer_ticket_qr_direct, icon="🖨",
                      bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"], width=130, height=32, radius=6).pack(side="left", padx=3)

        RoundedButton(inner_act, "Modifier", command=self.charger_vente_pour_modif, icon="✏",
                      bg_color=VIVID["violet"], hover_color=VIVID["violet_dark"], width=95, height=32, radius=6).pack(side="left", padx=3)

        RoundedButton(inner_act, "Supprimer", command=self.supprimer_vente_historique, icon="🗑",
                      bg_color=VIVID["rose"], hover_color=VIVID["rose_dark"], width=95, height=32, radius=6).pack(side="right", padx=3)

    # ==========================================
    # LOGIQUE MÉTIER & CALCULS SANS EXPOSANTS
    # ==========================================
    def charger_produits(self):
        try:
            self.cur.execute("SELECT id, nom, prix_achat, prix_vente, stock, IFNULL(unite,'pièce') FROM produits ORDER BY nom")
            self.produits_dict.clear()
            self.produits_liste_complete.clear()

            for id_, nom, pa, pv, stock, unite in self.cur.fetchall():
                self.produits_dict[nom] = (id_, float(pa or 0), float(pv or 0), float(stock or 0), unite)
                self.produits_liste_complete.append(nom)

            self.comboProduit['values'] = self.produits_liste_complete
        except Exception as e:
            messagebox.showerror("Erreur Produits", str(e))

    def filtrer_produits(self, event=None):
        texte = self.txtRechercheProd.get().strip().lower()
        if not texte:
            self.comboProduit['values'] = self.produits_liste_complete
        else:
            filtrés = [p for p in self.produits_liste_complete if texte in p.lower()]
            self.comboProduit['values'] = filtrés
            if filtrés:
                self.comboProduit.set(filtrés[0])
                self.on_produit_select()

    def on_produit_select(self, event=None):
        nom = self.comboProduit.get()
        if nom in self.produits_dict:
            id_, pa, pv, stock, unite = self.produits_dict[nom]

            self.txtStock.config(state="normal")
            self.txtStock.delete(0, tk.END)
            self.txtStock.insert(0, f"{format_montant_tel_quel(stock)} {unite}")
            self.txtStock.config(state="readonly")

            self.txtPrixVente.config(state="normal")
            self.txtPrixVente.delete(0, tk.END)
            self.txtPrixVente.insert(0, format_montant_tel_quel(pv))
            self.txtPrixVente.config(state="readonly")

            self.txtQte.focus_set()
            self.txtQte.selection_range(0, tk.END)

    def ajouter_panier(self):
        nom = self.comboProduit.get()
        if nom not in self.produits_dict:
            messagebox.showwarning("Choix requis", "Veuillez sélectionner un article dans la liste.")
            return

        id_, pa, pv, stock, unite = self.produits_dict[nom]
        try:
            qte = float(self.txtQte.get().replace(",", "."))
            if qte <= 0:
                raise ValueError()
        except:
            messagebox.showwarning("Quantité", "Veuillez entrer une quantité valide supérieure à 0.")
            return

        # Vérification du stock
        qte_deja_panier = sum(item["qte"] for item in self.panier if item["id"] == id_)
        if (qte_deja_panier + qte) > stock and not self.vente_en_modification:
            if not messagebox.askyesno("Stock Faible", f"Attention : Le stock disponible est de {format_montant_tel_quel(stock)} {unite}.\nVoulez-vous continuer quand même ?"):
                return

        total_ligne = pv * qte
        ben_u = pv - pa
        ben_t = ben_u * qte

        # Vérifie si le produit existe déjà dans le panier
        for item in self.panier:
            if item["id"] == id_:
                item["qte"] += qte
                item["total"] = item["pv"] * item["qte"]
                item["ben_t"] = item["ben_u"] * item["qte"]
                self.actualiser_panier()
                return

        self.panier.append({
            "id": id_,
            "nom": nom,
            "qte": qte,
            "unite": unite,
            "pa": pa,
            "pv": pv,
            "total": total_ligne,
            "ben_u": ben_u,
            "ben_t": ben_t
        })
        self.actualiser_panier()

    def actualiser_panier(self):
        self.table_panier.delete(*self.table_panier.get_children())
        total_gen = 0.0
        total_articles = 0.0

        for item in self.panier:
            self.table_panier.insert("", tk.END, values=(
                item["id"],
                item["nom"],
                format_montant_tel_quel(item["qte"]),
                item["unite"],
                fmt_full(item["pv"]),
                fmt_full(item["total"])
            ))
            total_gen += item["total"]
            total_articles += item["qte"]

        self.lblTotalFacture.config(text=f"{fmt_full(total_gen)} FBu")
        self.box_panier.set_val(f"{fmt_full(total_gen)} FBu", f"{format_montant_tel_quel(total_articles)} article(s)")
        self.calcul_reste()

    def calcul_reste(self, event=None):
        try:
            total = sum(item["total"] for item in self.panier)
            remise = float(self.txtRemise.get().replace(" ", "").replace(",", ".") or 0)
            paye = float(self.txtPaye.get().replace(" ", "").replace(",", ".") or 0)
            net_a_payer = max(0.0, total - remise)
            reste = net_a_payer - paye
            if reste < 0:
                self.lblReste.config(text=f"Trop perçu: {fmt_full(abs(reste))} FBu", fg=VIVID["emerald_dark"])
            else:
                self.lblReste.config(text=f"{fmt_full(reste)} FBu", fg=VIVID["rose"] if reste > 0 else VIVID["emerald_dark"])
        except:
            pass

    def annuler_panier(self):
        self.panier.clear()
        self.vente_en_modification = None
        self.lbl_mode.config(text="MODE: NOUVELLE VENTE", bg="#1E293B", fg="#38BDF8")
        self.nouveau_numero()
        self.txtClient.delete(0, tk.END)
        self.txtClient.insert(0, "Client Comptoir")
        self.txtRemise.delete(0, tk.END)
        self.txtRemise.insert(0, "0")
        self.txtPaye.delete(0, tk.END)
        self.txtPaye.insert(0, "0")
        self.txtObservation.delete(0, tk.END)
        self.comboPaiement.set("Cash")
        self.actualiser_panier()

    def valider_vente(self):
        if not self.panier:
            messagebox.showwarning("Panier vide", "Veuillez ajouter au moins un produit dans le panier.")
            return

        try:
            num = self.txtNumero.get().strip()
            date_v = self.txtDate.get().strip()
            client = self.txtClient.get().strip() or "Client Comptoir"
            total = sum(item["total"] for item in self.panier)
            remise = float(self.txtRemise.get().replace(" ", "").replace(",", ".") or 0)
            net = max(0.0, total - remise)
            paye = float(self.txtPaye.get().replace(" ", "").replace(",", ".") or net)
            reste = max(0.0, net - paye)
            mode = self.comboPaiement.get()
            obs = self.txtObservation.get().strip()
            unite_glob = self.panier[0]["unite"] if self.panier else "pièce"

            if self.vente_en_modification:
                # Une vente dont la dette a déjà été (partiellement) remboursée ne se
                # réécrit plus : sinon on écraserait l'historique des remboursements.
                # Elle se règle via la page Dettes (restitutions), pas en la rééditant.
                self.cur.execute("""SELECT COUNT(*) FROM restitutions_dettes r
                    JOIN dettes d ON d.id = r.dette_id WHERE d.vente_id = ?""", (self.vente_en_modification,))
                if self.cur.fetchone()[0] > 0:
                    messagebox.showwarning("Vente déjà remboursée",
                        "Cette vente a déjà des remboursements enregistrés.\n"
                        "On ne la réécrit pas pour ne pas écraser l'historique.\n"
                        "Passe par la page Dettes pour enregistrer la suite du remboursement.")
                    return
                # Dette sans remboursement : on la supprime, elle sera recréée
                # automatiquement depuis le nouveau reste ci-dessous.
                self.cur.execute("DELETE FROM dettes WHERE vente_id=?", (self.vente_en_modification,))
                # Restituer l'ancien stock avant mise à jour
                self.cur.execute("SELECT produit_id, quantite FROM detail_vente WHERE vente_id=?", (self.vente_en_modification,))
                for pid, qte in self.cur.fetchall():
                    self.cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (float(qte), pid))
                self.cur.execute("DELETE FROM detail_vente WHERE vente_id=?", (self.vente_en_modification,))
                self.cur.execute("DELETE FROM benefices WHERE vente_id=?", (self.vente_en_modification,))
                self.cur.execute("DELETE FROM ventes WHERE id=?", (self.vente_en_modification,))

            # Insertion de la vente (on écrit paye ET montant_paye, les deux colonnes
            # "payé", pour rester cohérent avec le trigger Dettes qui met à jour montant_paye)
            self.cur.execute("""
                INSERT INTO ventes (numero_facture, date_vente, client, montant, remise, paye, montant_paye, reste, mode_paiement, utilisateur, observation, unite)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (num, date_v, client, net, remise, paye, paye, reste, mode, "Admin", obs, unite_glob))

            vente_id = self.cur.lastrowid

            for item in self.panier:
                self.cur.execute("""
                    INSERT INTO detail_vente (vente_id, produit_id, quantite, prix_achat, prix_vente, total, benefice_unitaire, benefice_total, unite)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (vente_id, item["id"], item["qte"], item["pa"], item["pv"], item["total"], item["ben_u"], item["ben_t"], item["unite"]))

                # Décrémenter le stock
                self.cur.execute("UPDATE produits SET stock = stock - ? WHERE id = ?", (item["qte"], item["id"]))

                # Enregistrer le bénéfice
                self.cur.execute("""
                    INSERT INTO benefices (vente_id, produit_id, prix_achat, prix_vente, quantite, benefice, date_calcul, unite)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (vente_id, item["id"], item["pa"], item["pv"], item["qte"], item["ben_t"], date_v, item["unite"]))

            # RESTE IMPAYÉ -> DETTE AUTOMATIQUE.
            # Si le client ne rembourse pas tout, le montant restant s'enregistre
            # tout seul dans les dettes (CLIENT, liée à cette vente). C'est cette dette
            # que la page Dettes proposera en remboursement ; chaque restitution
            # mettra ensuite à jour la vente (reste / payé) via le trigger.
            dette_creee = False
            if reste > 0:
                self.cur.execute("SELECT COUNT(*) FROM dettes WHERE vente_id=? AND type_dette='CLIENT'", (vente_id,))
                if self.cur.fetchone()[0] == 0:
                    self.cur.execute("""INSERT INTO dettes(type_dette, tiers, libelle, montant_initial, montant_restant,
                        date_dette, vente_id, utilisateur) VALUES('CLIENT', ?, ?, ?, ?, ?, ?, ?)""",
                        (client, f"Vente à crédit #{vente_id} — Facture {num}", float(reste), float(reste),
                         date_v, vente_id, "Admin"))
                    dette_creee = True

            self.conn.commit()
            msg_dette = f"\nDette enregistrée : {fmt_full(reste)} FBu à recouvrer" if dette_creee else ""
            messagebox.showinfo("Vente Validée", f"Facture {num} enregistrée avec succès !\nMontant Net : {fmt_full(net)} FBu\nPayé : {fmt_full(paye)} FBu — Reste : {fmt_full(reste)} FBu{msg_dette}")

            # Option d'impression automatique du ticket thermique
            if messagebox.askyesno("Impression Ticket", "Voulez-vous imprimer le ticket de caisse 58mm avec QR Code ?"):
                self.print_direct_58mm(vente_id)

            self.annuler_panier()
            self.charger_produits()
            self.charger_historique()

        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur Validation", str(e))

    def charger_historique(self):
        try:
            self.table_hist.delete(*self.table_hist.get_children())
            # PAS de LIMIT : l'historique et l'export doivent couvrir TOUTES les ventes.
            self.cur.execute("SELECT id, numero_facture, date_vente, client, montant, COALESCE(montant_paye, paye, 0), reste FROM ventes ORDER BY id DESC")
            self.historique_complet = self.cur.fetchall()
            self.afficher_historique(self.historique_complet)

            # Statistiques du jour
            today_str = datetime.now().strftime("%d-%m-%Y")
            self.cur.execute("""
                SELECT IFNULL(SUM(montant), 0), COUNT(*)
                FROM ventes WHERE date_vente LIKE ? OR date_vente LIKE ?
            """, (f"{today_str}%", f"{datetime.now().strftime('%Y-%m-%d')}%"))
            row_j = self.cur.fetchone()
            ca_j, nb_j = row_j[0] or 0.0, row_j[1] or 0
            self.box_ca_jour.set_val(f"{fmt_full(ca_j)} FBu", f"{nb_j} vente(s) aujourd'hui")

            # Total créances
            self.cur.execute("SELECT IFNULL(SUM(reste), 0) FROM ventes WHERE reste > 0")
            creances = self.cur.fetchone()[0] or 0.0
            self.box_creances.set_val(f"{fmt_full(creances)} FBu", "Factures non soldées")

            self.box_ventes_tot.set_val(str(len(self.historique_complet)), "Historique récent")

        except Exception as e:
            print("charger_historique:", e)

    def afficher_historique(self, data):
        # Ce qui est affiché à l'écran : c'est exactement ce que l'export doit contenir.
        self.historique_affiche = list(data)
        self.table_hist.delete(*self.table_hist.get_children())
        for row in data:
            id_, num, dt, cli, mont, paye, reste = row
            self.table_hist.insert("", tk.END, values=(
                id_, num, str(dt)[:10], cli, fmt_full(mont), fmt_full(paye), fmt_full(reste)
            ))

    def filtrer_historique(self, event=None):
        texte = self.txtRechercheHist.get().strip().lower()
        if not texte:
            self.afficher_historique(self.historique_complet)
        else:
            res = [r for r in self.historique_complet if texte in str(r[1]).lower() or texte in str(r[3]).lower()]
            self.afficher_historique(res)

    def _donnees_export_historique(self):
        """Lignes de l'historique AFFICHÉ (après recherche) + totaux.
        C'est exactement ce que le tableau montre : toutes les opérations,
        pas seulement la vente sélectionnée."""
        lignes_source = getattr(self, "historique_affiche", None)
        if lignes_source is None:
            lignes_source = getattr(self, "historique_complet", [])
        recherche = self.txtRechercheHist.get().strip()
        lignes = [(str(r[0]), str(r[1] or ""), str(r[2])[:10], str(r[3] or ""),
                   fmt_full(r[4]), fmt_full(r[5]), fmt_full(r[6])) for r in lignes_source]
        total_montant = sum(float(r[4] or 0) for r in lignes_source)
        total_paye = sum(float(r[5] or 0) for r in lignes_source)
        total_reste = sum(float(r[6] or 0) for r in lignes_source)
        periode = "Tout l'historique"
        if recherche:
            periode += f"  •  Recherche : {recherche}"
        return lignes, periode, total_montant, total_paye, total_reste

    def exporter_historique_pdf(self):
        """Exporte en PDF TOUT l'historique affiché (toutes les opérations)."""
        lignes, periode, total_montant, total_paye, total_reste = self._donnees_export_historique()
        if not lignes:
            messagebox.showwarning("Export PDF", "Aucune vente à exporter dans l'historique affiché.")
            return
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer le PDF de l'historique des ventes",
            defaultextension=".pdf",
            filetypes=[("Fichiers PDF", "*.pdf")],
            initialfile="historique_ventes.pdf")
        if not chemin:
            return
        try:
            generer_pdf_ventes(chemin, lignes, periode,
                               fmt_full(total_montant), fmt_full(total_paye), fmt_full(total_reste), len(lignes))
            messagebox.showinfo("Export PDF", f"PDF exporté avec succès :\n{os.path.basename(chemin)}\n{len(lignes)} vente(s) exportée(s).")
        except Exception as e:
            messagebox.showerror("Export PDF", f"Impossible de créer le PDF :\n{e}")

    def exporter_historique_excel(self):
        """Exporte en Excel (.xlsx) TOUT l'historique affiché (toutes les opérations)."""
        lignes, periode, total_montant, total_paye, total_reste = self._donnees_export_historique()
        if not lignes:
            messagebox.showwarning("Export Excel", "Aucune vente à exporter dans l'historique affiché.")
            return
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer le fichier Excel de l'historique des ventes",
            defaultextension=".xlsx",
            filetypes=[("Fichiers Excel", "*.xlsx")],
            initialfile="historique_ventes.xlsx")
        if not chemin:
            return
        try:
            generer_excel_ventes(chemin, lignes, periode,
                                 fmt_full(total_montant), fmt_full(total_paye), fmt_full(total_reste), len(lignes))
            messagebox.showinfo("Export Excel", f"Fichier Excel exporté avec succès :\n{os.path.basename(chemin)}\n{len(lignes)} vente(s) exportée(s).")
        except Exception as e:
            messagebox.showerror("Export Excel", f"Impossible de créer le fichier Excel :\n{e}")

    def charger_vente_pour_modif(self):
        if not self.table_hist.selection():
            messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner une vente dans l'historique.")
            return

        vente_id = self.table_hist.item(self.table_hist.selection()[0])["values"][0]
        # Lecture tolérante : on ne suppose plus que toutes les colonnes existent
        cols = self._colonnes("ventes")
        wanted = ["numero_facture", "date_vente", "client", "remise", "paye", "montant_paye", "mode_paiement", "observation"]
        dispo = [c for c in wanted if c in cols]
        self.cur.execute(f"SELECT {','.join(dispo)} FROM ventes WHERE id=?", (vente_id,))
        row = self.cur.fetchone()
        if not row:
            return
        d = dict(zip(dispo, row))
        num = d.get("numero_facture", "")
        date_v = d.get("date_vente", "")
        cli = d.get("client", "")
        remise = d.get("remise", 0)
        # Le payé affiché doit tenir compte des remboursements déjà enregistrés
        # dans Dettes (qui mettent à jour montant_paye, pas paye).
        paye = d.get("montant_paye") if d.get("montant_paye") is not None else d.get("paye", 0)
        mode = d.get("mode_paiement", "Cash")
        obs = d.get("observation", "")

        self.panier.clear()
        self.vente_en_modification = vente_id
        self.lbl_mode.config(text=f"MODE: MODIFICATION #{vente_id}", bg=VIVID["rose_dark"], fg="white")

        self.txtNumero.config(state="normal")
        self.txtNumero.delete(0, tk.END)
        self.txtNumero.insert(0, num)
        self.txtNumero.config(state="readonly")

        self.txtDate.delete(0, tk.END); self.txtDate.insert(0, date_v)
        self.txtClient.delete(0, tk.END); self.txtClient.insert(0, cli)
        self.txtRemise.delete(0, tk.END); self.txtRemise.insert(0, format_montant_tel_quel(remise))
        self.txtPaye.delete(0, tk.END); self.txtPaye.insert(0, format_montant_tel_quel(paye))
        self.comboPaiement.set(mode)
        self.txtObservation.delete(0, tk.END); self.txtObservation.insert(0, obs or "")

        self.cur.execute("SELECT produit_id, quantite, prix_achat, prix_vente, total, benefice_total, unite FROM detail_vente WHERE vente_id=?", (vente_id,))
        for pid, qte, pa, pv, tot, ben, unite in self.cur.fetchall():
            self.cur.execute("SELECT nom FROM produits WHERE id=?", (pid,))
            r = self.cur.fetchone()
            nom = r[0] if r else f"#{pid}"
            self.panier.append({
                "id": pid, "nom": nom, "qte": float(qte), "unite": unite,
                "pa": float(pa), "pv": float(pv), "total": float(tot),
                "ben_u": float(pv - pa), "ben_t": float(ben)
            })

        self.actualiser_panier()

    def supprimer_vente_historique(self):
        if not self.table_hist.selection():
            messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner une vente.")
            return

        vente_id = self.table_hist.item(self.table_hist.selection()[0])["values"][0]
        if not messagebox.askyesno("Confirmation", f"Supprimer définitivement la vente #{vente_id} ?\nLe stock sera automatiquement restitué."):
            return

        try:
            # Une vente dont la dette a déjà été remboursée (même en partie) ne se
            # supprime pas : sinon la dette pointerait vers une vente inexistante.
            self.cur.execute("""SELECT COUNT(*) FROM restitutions_dettes r
                JOIN dettes d ON d.id = r.dette_id WHERE d.vente_id = ?""", (vente_id,))
            if self.cur.fetchone()[0] > 0:
                messagebox.showwarning("Suppression bloquée",
                    "Cette vente a déjà des remboursements enregistrés.\n"
                    "Supprime d'abord ses restitutions dans la page Dettes, ou laisse la vente en place.")
                return
            self.cur.execute("DELETE FROM dettes WHERE vente_id=?", (vente_id,))
            self.cur.execute("SELECT produit_id, quantite FROM detail_vente WHERE vente_id=?", (vente_id,))
            for pid, qte in self.cur.fetchall():
                self.cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (float(qte), pid))

            self.cur.execute("DELETE FROM detail_vente WHERE vente_id=?", (vente_id,))
            self.cur.execute("DELETE FROM benefices WHERE vente_id=?", (vente_id,))
            self.cur.execute("DELETE FROM ventes WHERE id=?", (vente_id,))
            self.conn.commit()

            messagebox.showinfo("Succès", "Vente supprimée et stock restitué.")
            self.charger_produits()
            self.charger_historique()
            if self.vente_en_modification == vente_id:
                self.annuler_panier()
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur", str(e))

    # ==========================================
    # IMPRESSION TICKET 58MM + QR CODE
    # ==========================================
    def generer_image_ticket(self, vente_id_param):
        self.cur.execute("SELECT numero_facture, date_vente, client, montant, remise, paye, reste FROM ventes WHERE id=?", (vente_id_param,))
        num, date_v, client, montant, remise, paye, reste = self.cur.fetchone()

        self.cur.execute("SELECT p.nom, dv.quantite, dv.prix_vente, dv.total, dv.unite FROM detail_vente dv JOIN produits p ON dv.produit_id=p.id WHERE dv.vente_id=?", (vente_id_param,))
        details = self.cur.fetchall()

        qr_data = f"FACT:{num}|TOTAL:{int(montant)}|DATE:{date_v}|CLI:{client}"
        qr_img = None
        if QR_OK:
            try:
                qr = qrcode.QRCode(box_size=3, border=1)
                qr.add_data(qr_data)
                qr.make(fit=True)
                qr_img = qr.make_image(fill_color="black", back_color="white")
                # CORRECTION 2 : qrcode renvoie un objet PilImage, pas une PIL Image.
                # On le convertit en vraie PIL Image RGB, sinon paste() plante avec :
                # "cannot determine region size ; use 4-item box"
                if hasattr(qr_img, "get_image"):
                    qr_img = qr_img.get_image()
                qr_img = qr_img.convert("RGB")
            except Exception as e:
                print("QR ignoré:", e)
                qr_img = None

        w_ticket = 384
        h_ticket = 460 + len(details) * 28 + (120 if qr_img else 0)
        img = Image.new("RGB", (w_ticket, h_ticket), "white")
        draw = ImageDraw.Draw(img)

        try:
            font_b = ImageFont.truetype("arialbd.ttf", 15)
            font_n = ImageFont.truetype("arial.ttf", 12)
            font_s = ImageFont.truetype("arial.ttf", 10)
        except:
            font_b = font_n = font_s = ImageFont.load_default()

        y = 12
        draw.text((w_ticket//2, y), "MAGASIN PRO", fill="black", font=font_b, anchor="mt"); y += 22
        draw.text((w_ticket//2, y), "TICKET DE CAISSE", fill="black", font=font_n, anchor="mt"); y += 18
        draw.line([(10, y), (w_ticket-10, y)], fill="black", width=1); y += 8

        draw.text((12, y), f"Facture : {num}", fill="black", font=font_s); y += 15
        draw.text((12, y), f"Date    : {date_v}", fill="black", font=font_s); y += 15
        draw.text((12, y), f"Client  : {client}", fill="black", font=font_s); y += 18
        draw.line([(10, y), (w_ticket-10, y)], fill="black", width=1); y += 6

        draw.text((12, y), "Article", fill="black", font=font_s)
        draw.text((220, y), "Qté", fill="black", font=font_s)
        draw.text((w_ticket-12, y), "Total", fill="black", font=font_s, anchor="rt"); y += 16
        draw.line([(10, y), (w_ticket-10, y)], fill="black", width=1); y += 6

        for nom, qte, pv, tot, unite in details:
            draw.text((12, y), nom[:18], fill="black", font=font_s)
            draw.text((220, y), f"{format_montant_tel_quel(qte)} {unite}", fill="black", font=font_s)
            draw.text((w_ticket-12, y), f"{fmt_full(tot)}", fill="black", font=font_s, anchor="rt"); y += 20

        draw.line([(10, y), (w_ticket-10, y)], fill="black", width=1); y += 10
        draw.text((12, y), "TOTAL NET :", fill="black", font=font_b)
        draw.text((w_ticket-12, y), f"{fmt_full(montant)} FBu", fill="black", font=font_b, anchor="rt"); y += 22

        if float(remise or 0) > 0:
            draw.text((12, y), f"Remise accordée : {fmt_full(remise)} FBu", fill="black", font=font_s); y += 15
        draw.text((12, y), f"Payé : {fmt_full(paye)} FBu  |  Reste : {fmt_full(reste)} FBu", fill="black", font=font_s); y += 22

        if qr_img:
            # CORRECTION 2 (suite) : paste avec une boîte à 4 coordonnées (x1, y1, x2, y2)
            # et non 2 coordonnées, sinon Pillow ne peut pas déterminer la région.
            qr_w, qr_h = qr_img.size
            qr_x = (w_ticket - qr_w) // 2
            qr_y = y
            img.paste(qr_img, (qr_x, qr_y, qr_x + qr_w, qr_y + qr_h))
            y += qr_h + 8

        draw.text((w_ticket//2, y), "MERCI POUR VOTRE VISITE !", fill="black", font=font_s, anchor="mt")

        temp_path = os.path.join(tempfile.gettempdir(), f"ticket_{num}.png")
        img.save(temp_path)
        return temp_path

    def print_direct_58mm(self, vente_id_param):
        try:
            path = self.generer_image_ticket(vente_id_param)
            if sys.platform == "win32":
                os.startfile(path, "print")
            else:
                subprocess.Popen(["lp", "-o", "media=Custom.58x200mm", path])
            messagebox.showinfo("Impression", "Ordre d'impression envoyé à l'imprimante 58mm ✓")
            return True
        except Exception as e:
            messagebox.showerror("Erreur Impression", str(e))
            return False

    def imprimer_ticket_qr_direct(self, vente_id_param=None):
        if vente_id_param is None:
            if not self.table_hist.selection():
                messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner une vente.")
                return
            vente_id_param = self.table_hist.item(self.table_hist.selection()[0])["values"][0]

        try:
            path = self.generer_image_ticket(vente_id_param)
            top = tk.Toplevel(self.winfo_toplevel())
            top.title(f"Aperçu Ticket #{vente_id_param}")
            top.geometry("400x750")
            top.configure(bg="white")
            top.transient(self.winfo_toplevel())

            img = Image.open(path)
            preview = img.resize((360, int(360 * img.height / img.width)))
            photo = ImageTk.PhotoImage(preview)
            lbl_img = tk.Label(top, image=photo, bg="white")
            lbl_img.pack(padx=10, pady=10)
            lbl_img.image = photo

            RoundedButton(top, "IMPRIMER TICKET 58mm", icon="🖨", command=lambda: self.print_direct_58mm(vente_id_param),
                          bg_color=VIVID["emerald"], hover_color=VIVID["emerald_dark"], radius=8, width=240, height=40, bg_parent="white").pack(pady=10)
        except Exception as e:
            messagebox.showerror("Erreur Ticket", str(e))

# Alias multi-import
PageVente = PageVentes

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Caisse de Vente - AdminLTE POS Pro")
    fenetre.geometry("1450x900")
    fenetre.configure(bg=VIVID["bg_app"])
    fenetre.state('zoomed')

    app = PageVentes(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
