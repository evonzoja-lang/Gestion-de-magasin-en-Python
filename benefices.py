import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sys, os, sqlite3, calendar
from datetime import datetime, timedelta

try:
    import protection
    protection.proteger()
except:
    pass

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
DB_PATH = os.path.join(BASE_DIR, "gestion_benefices.db")

# ========================================================
# COULEURS ADMINLTE (palette classique AdminLTE v2)
# Les mêmes couleurs que le tableau de bord : small-boxes
# colorées, en-tête bleu, bordures grises, fond #ECF0F5.
# ========================================================
ADMINLTE = {
    "blue": "#3C8DBC",       # Bleu principal AdminLTE
    "blue_dark": "#367FA9",  # Bleu foncé (pied de carte / survol)
    "green": "#00A65A",      # Vert succès
    "green_dark": "#008D4C",
    "red": "#DD4B39",        # Rouge danger (PDF, pertes)
    "red_dark": "#D33724",
    "yellow": "#F39C12",     # Jaune avertissement
    "yellow_dark": "#DB8B0B",
    "aqua": "#00C0EF",
    "aqua_dark": "#00A0D1",
    "purple": "#605CA8",     # Violet
    "purple_dark": "#555299",
    "navy": "#001F3F",
    "teal": "#39CCCC",
    "orange": "#FF851B",
    "maroon": "#D81B60",
    "black": "#111111",
    "gray": "#D2D6DE",       # Gris des bordures AdminLTE
    "gray_dark": "#B8C0CC",
    "body_bg": "#ECF0F5",    # Fond de page AdminLTE
    "sidebar": "#222D32",
}

# Anciens noms conservés pour compatibilité, valeurs = palette AdminLTE
VIVID = {
    "emerald": ADMINLTE["green"],
    "emerald_hover": ADMINLTE["green_dark"],
    "blue": ADMINLTE["blue"],
    "blue_hover": ADMINLTE["blue_dark"],
    "violet": ADMINLTE["purple"],
    "violet_hover": ADMINLTE["purple_dark"],
    "amber": ADMINLTE["yellow"],
    "amber_hover": ADMINLTE["yellow_dark"],
    "red": ADMINLTE["red"],
    "dark": ADMINLTE["sidebar"],
}

def fmt_num(val):
    try:
        v = float(val or 0)
        return f"{int(v):,}".replace(",", " ") if v == int(v) else f"{v:,.2f}".replace(",", " ")
    except:
        return "0"

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Dessine un rectangle à coins arrondis par interpolation de Bézier"""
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

# ========================================================
# GÉNÉRATEUR PDF — 100 % BIBLIOTHÈQUE STANDARD
# Aucune dépendance externe : il fonctionne aussi dans
# l'exe compilé, sans installer reportlab ou autre.
# Génère un vrai PDF (Helvetica, WinAnsi pour les accents),
# en paysage A4, paginé, avec en-tête, total et pied de page.
# ========================================================
def _pdf_texte(s):
    """Échappe les caractères spéciaux PDF et encode en latin-1 (WinAnsi)."""
    s = str(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return s.encode("latin-1", "replace").decode("latin-1")

def generer_pdf_benefices(chemin, lignes, periode, total, nb_ops, marge_moy):
    """Écrit le PDF des bénéfices filtrés.
    lignes : liste de tuples déjà formatés
             (date, facture, produit, qte, p_achat, p_vente, marge_u, benefice)
    """
    W, H = 842, 595  # A4 paysage en points
    marge = 36
    lignes_par_page = 28
    pages = [lignes[i:i + lignes_par_page] for i in range(0, max(1, len(lignes)), lignes_par_page)] or [[]]

    contenus = []
    for idx_page, page in enumerate(pages):
        ops = []

        def txt(x, y, s, taille=9, gras=False, align="left"):
            s2 = _pdf_texte(s)
            if align == "right":
                x = x - len(str(s)) * taille * 0.55
            elif align == "center":
                x = x - len(str(s)) * taille * 0.55 / 2
            ops.append(f"0 g BT /{'F2' if gras else 'F1'} {taille} Tf {x:.1f} {y:.1f} Td ({s2}) Tj ET")

        def ligne_h(x1, x2, y):
            ops.append(f"{x1:.1f} {y:.1f} m {x2:.1f} {y:.1f} l S")

        def rect(x, y, w, h, gris):
            ops.append(f"{gris} g {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f")

        y = H - 44
        txt(marge, y, "ANALYSE FINANCIÈRE & BÉNÉFICES", 15, True)
        y -= 16
        txt(marge, y, f"Période : {periode}", 10)
        y -= 14
        txt(marge, y, f"Total bénéfice : {total} FBu   •   {nb_ops} opération(s)   •   Marge moyenne : {marge_moy} FBu", 10)
        y -= 10
        ligne_h(marge, W - marge, y)
        y -= 16
        # En-têtes des colonnes
        txt(36, y, "Date", 9, True)
        txt(110, y, "N° Facture", 9, True)
        txt(205, y, "Produit", 9, True)
        txt(505, y, "Qté", 9, True, "right")
        txt(570, y, "P. Achat", 9, True, "right")
        txt(640, y, "P. Vente", 9, True, "right")
        txt(710, y, "Marge U.", 9, True, "right")
        txt(800, y, "Bénéfice", 9, True, "right")
        y -= 6
        ligne_h(marge, W - marge, y)
        for k, r in enumerate(page):
            y -= 16
            # Toutes les lignes restent en noir sur fond blanc (pas de fond gris).
            date, facture, produit, qte, pa, pv, mu, ben = r
            txt(36, y, str(date)[:10], 9)
            txt(110, y, str(facture)[:20], 9)
            txt(205, y, str(produit)[:42], 9)
            txt(505, y, str(qte), 9, align="right")
            txt(570, y, str(pa), 9, align="right")
            txt(640, y, str(pv), 9, align="right")
            txt(710, y, str(mu), 9, align="right")
            txt(800, y, str(ben), 9, align="right")
        # Pied de page
        txt(marge, 26, f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')} — Gestion de Magasin Pro", 8)
        txt(W - marge, 26, f"Page {idx_page + 1} / {len(pages)}", 8, align="right")
        contenus.append("\n".join(ops))

    # Assemblage du fichier PDF : objets + table xref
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
    with open(chemin, "wb") as f:
        f.write(out)

# ========================================================
# GÉNÉRATEUR EXCEL (.xlsx) — 100 % BIBLIOTHÈQUE STANDARD
# Vrai fichier .xlsx (format OOXML) construit avec zipfile :
# Excel et LibreOffice l'ouvrent sans avertissement, sans
# installer openpyxl ni rien d'autre.
# ========================================================
def _xlsx_texte(s):
    import xml.sax.saxutils as _xu
    return _xu.escape(str(s))

def _xlsx_nombre(texte):
    """'1 500' / '2 500,50' -> 1500.0 / 2500.5 pour Excel."""
    try:
        v = float(str(texte).replace(" ", "").replace("\u00a0", "").replace(",", "."))
        return int(v) if v == int(v) else v  # 1500 au lieu de 1500.0 dans Excel
    except Exception:
        return 0

def _xlsx_cellule(col, ligne, valeur, style=0, est_nombre=False):
    ref = f"{col}{ligne}"
    if est_nombre:
        return f'<c r="{ref}" s="{style}"><v>{valeur}</v></c>'
    return (f'<c r="{ref}" s="{style}" t="inlineStr">'
            f"<is><t>{_xlsx_texte(valeur)}</t></is></c>")

def generer_excel_benefices(chemin, lignes, periode, total, nb_ops, marge_moy):
    """Écrit le fichier Excel des bénéfices filtrés.
    lignes : mêmes tuples que le PDF (valeurs déjà formatées en texte)
    """
    import zipfile
    cols = "ABCDEFGH"
    lignes_xml = []

    def ranger(n, cellules):
        lignes_xml.append(f'<row r="{n}">' + "".join(cellules) + "</row>")

    ranger(1, [_xlsx_cellule("A", 1, "ANALYSE FINANCIÈRE & BÉNÉFICES", style=1)])
    ranger(2, [_xlsx_cellule("A", 2, f"Période : {periode}", style=0)])
    ranger(3, [_xlsx_cellule("A", 3, f"Total bénéfice : {total} FBu   •   {nb_ops} opération(s)   •   Marge moyenne : {marge_moy} FBu", style=0)])
    ranger(4, [])
    headers = ["Date", "N° Facture", "Produit", "Qté", "P. Achat", "P. Vente", "Marge U.", "Bénéfice"]
    ranger(5, [_xlsx_cellule(c, 5, h, style=2) for c, h in zip(cols, headers)])
    n = 6
    for r in lignes:
        date, facture, produit, qte, pa, pv, mu, ben = r
        ranger(n, [
            _xlsx_cellule("A", n, str(date)[:10]),
            _xlsx_cellule("B", n, str(facture)[:30]),
            _xlsx_cellule("C", n, str(produit)),
            _xlsx_cellule("D", n, _xlsx_nombre(qte), est_nombre=True),
            _xlsx_cellule("E", n, _xlsx_nombre(pa), est_nombre=True),
            _xlsx_cellule("F", n, _xlsx_nombre(pv), est_nombre=True),
            _xlsx_cellule("G", n, _xlsx_nombre(mu), est_nombre=True),
            _xlsx_cellule("H", n, _xlsx_nombre(ben), est_nombre=True),
        ])
        n += 1
    ranger(n, [])
    ranger(n + 1, [_xlsx_cellule("A", n + 1, "TOTAL", style=1),
                   _xlsx_cellule("H", n + 1, _xlsx_nombre(total), style=1, est_nombre=True)])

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
        '<sheets><sheet name="Bénéfices" sheetId="1" r:id="rId1"/></sheets></workbook>')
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
        '<cols><col min="1" max="1" width="13" customWidth="1"/>'
        '<col min="2" max="2" width="16" customWidth="1"/>'
        '<col min="3" max="3" width="45" customWidth="1"/>'
        '<col min="4" max="4" width="8" customWidth="1"/>'
        '<col min="5" max="5" width="13" customWidth="1"/>'
        '<col min="6" max="6" width="13" customWidth="1"/>'
        '<col min="7" max="7" width="13" customWidth="1"/>'
        '<col min="8" max="8" width="15" customWidth="1"/></cols>'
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
# WIDGET 1 : CHAMP DE SAISIE À BORDS ARRONDIS
# ==========================================
class RoundedEntry(tk.Frame):
    def __init__(self, parent, bg_parent="white", entry_bg="#F8FAFC",
                 border_color="#CBD5E1", focus_color=VIVID["emerald"], radius=10, height=36,
                 font=("Segoe UI", 9), **kwargs):
        super().__init__(parent, bg=bg_parent)
        self.border_color = border_color
        self.focus_color = focus_color
        self.entry_bg = entry_bg
        self.radius = radius
        self.h = height

        self.canvas = tk.Canvas(self, bg=bg_parent, height=self.h, highlightthickness=0, bd=0)
        self.canvas.pack(fill="x", expand=True)

        self.entry = tk.Entry(self.canvas, bg=entry_bg, fg="#0F172A", relief="flat", bd=0,
                              font=font, insertbackground=focus_color, **kwargs)
        self.rect_id = None

        self.canvas.bind("<Configure>", self._redraw)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def _redraw(self, event=None):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w <= 1 or h <= 1: return
        self.canvas.delete("all")
        self.rect_id = draw_rounded_rect(self.canvas, 2, 2, w - 3, h - 3,
                                         radius=self.radius, fill=self.entry_bg,
                                         outline=self.border_color, width=1)
        self.canvas.create_window(12, h // 2, window=self.entry, anchor="w", width=max(10, w - 24))

    def _on_focus_in(self, e):
        if self.rect_id:
            self.canvas.itemconfig(self.rect_id, outline=self.focus_color, width=2)

    def _on_focus_out(self, e):
        if self.rect_id:
            self.canvas.itemconfig(self.rect_id, outline=self.border_color, width=1)

    def get(self): return self.entry.get()
    def delete(self, *args): self.entry.delete(*args)
    def insert(self, *args): self.entry.insert(*args)
    def config(self, *args, **kwargs): self.entry.config(*args, **kwargs)
    def bind(self, *args, **kwargs): self.entry.bind(*args, **kwargs)

# ==========================================
# WIDGET 2 : BOUTON ADMINLTE À BORDS ARRONDIS
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, bg_color=VIVID["emerald"], hover_color=VIVID["emerald_hover"],
                 fg_color="white", radius=10, height=36, width=140, font=("Segoe UI", 9, "bold"),
                 icon="", bg_parent="#ECF0F5", **kwargs):
        super().__init__(parent, width=width, height=height, bg=bg_parent, highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.icon = icon
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.fg_color = fg_color
        self.radius = radius
        self.font = font
        self.rect = None

        self.bind("<Configure>", self._draw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", lambda e: self.command() if self.command else None)

    def _draw(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1: return
        self.delete("all")
        self.rect = draw_rounded_rect(self, 2, 2, w - 3, h - 3, radius=self.radius, fill=self.bg_color, outline="")
        full_text = f"{self.icon} {self.text}".strip()
        self.create_text(w // 2, h // 2, text=full_text, fill=self.fg_color, font=self.font)

    def _on_enter(self, e):
        if self.rect: self.itemconfig(self.rect, fill=self.hover_color)

    def _on_leave(self, e):
        if self.rect: self.itemconfig(self.rect, fill=self.bg_color)

# ==========================================
# CLASSE PRINCIPALE : PAGE BÉNÉFICES
# ==========================================
class PageBenefices(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=ADMINLTE["body_bg"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()
        self.all_rows = []
        self.filtrees = []      # lignes de la période choisie (pour l'export PDF)
        self.total_filtre = 0   # bénéfice total de la période choisie
        self._delai_filtre = None  # pour le recalcul automatique en tapant les dates

        self.configurer_styles()
        self.creer_interface()
        self.charger_toutes_donnees()
        self.appliquer_filtres()

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except:
            pass

        style.configure(
            "Finance.Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            rowheight=32,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9),
            borderwidth=0
        )
        style.configure(
            "Finance.Treeview.Heading",
            background=ADMINLTE["blue"],  # en-tête AdminLTE bleu
            foreground="#FFFFFF",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(8, 9)
        )
        style.map(
            "Finance.Treeview",
            background=[("selected", "#D9EDF7")],
            foreground=[("selected", "#0F172A")]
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

    def parse_date(self, s):
        if not s: return None
        s = str(s).strip()
        for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
            try: return datetime.strptime(s[:10], fmt)
            except: pass
        return None

    def creer_interface(self):
        # 1. HEADER ADMINLTE BLEU AVEC BOUTON RETOUR
        header = tk.Frame(self, bg=ADMINLTE["blue"], height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        h_inner = tk.Frame(header, bg=ADMINLTE["blue"])
        h_inner.pack(fill="both", expand=True, padx=20)

        if self.on_retour:
            btn_retour = RoundedButton(
                h_inner, text="Tableau de bord", icon="←", command=self.action_retour,
                bg_color=ADMINLTE["blue_dark"], hover_color="#2E6A8F", fg_color="#F1F5F9",
                radius=14, height=36, width=160, bg_parent=ADMINLTE["blue"]
            )
            btn_retour.pack(side="left", pady=14)
            tk.Frame(h_inner, bg="#5B9AC5", width=1, height=26).pack(side="left", padx=16, pady=18)

        t_box = tk.Frame(h_inner, bg=ADMINLTE["blue"])
        t_box.pack(side="left", fill="y", pady=12)
        tk.Label(t_box, text="ANALYSE FINANCIÈRE & BÉNÉFICES", font=("Segoe UI", 11, "bold"), bg=ADMINLTE["blue"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Rentabilité nette • Marges unitaires • Performances par période", font=("Segoe UI", 8), bg=ADMINLTE["blue"], fg="#D9EDF7").pack(anchor="w")

        # CONTENEUR PRINCIPAL (fond AdminLTE #ECF0F5)
        container = tk.Frame(self, bg=ADMINLTE["body_bg"])
        container.pack(fill="both", expand=True, padx=20, pady=12)

        # 2. CARTES KPI STYLE SMALL-BOX ADMINLTE (fond plein + pied foncé)
        kpi_row = tk.Frame(container, bg=ADMINLTE["body_bg"])
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        def creer_carte_kpi(col, titre, sub, icon, key):
            # key -> (couleur AdminLTE, version foncée pour le pied de carte)
            couleurs = {
                "emerald": (ADMINLTE["green"], ADMINLTE["green_dark"]),
                "blue": (ADMINLTE["blue"], ADMINLTE["blue_dark"]),
                "violet": (ADMINLTE["purple"], ADMINLTE["purple_dark"]),
                "amber": (ADMINLTE["yellow"], ADMINLTE["yellow_dark"]),
            }
            bg_c, footer_c = couleurs[key]
            card = tk.Frame(kpi_row, bg=bg_c)
            card.grid(row=0, column=col, sticky="nsew", padx=6)

            # Icône en filigrane (teinte foncée) en haut à droite, comme AdminLTE
            lbl_icon = tk.Label(card, text=icon, font=("Segoe UI Emoji", 30), bg=bg_c, fg=footer_c)
            lbl_icon.place(relx=0.94, rely=0.30, anchor="center")

            body = tk.Frame(card, bg=bg_c)
            body.pack(fill="both", expand=True, padx=12, pady=(8, 4))
            lbl_val = tk.Label(body, text="0 FBu", font=("Segoe UI", 17, "bold"), bg=bg_c, fg="white")
            lbl_val.pack(anchor="w")
            tk.Label(body, text=titre.upper(), font=("Segoe UI", 8, "bold"), bg=bg_c, fg="white").pack(anchor="w")
            lbl_sub = tk.Label(body, text=sub, font=("Segoe UI", 7), bg=bg_c, fg="#F1F5F9")
            lbl_sub.pack(anchor="w", pady=(0, 4))

            footer = tk.Frame(card, bg=footer_c)
            footer.pack(fill="x")
            tk.Label(footer, text="Plus d'infos  ›", font=("Segoe UI", 7, "bold"), bg=footer_c, fg="white").pack(pady=3)
            return lbl_val, lbl_sub

        self.lblTotalBenef, self.subTotal = creer_carte_kpi(0, "Bénéfice Sélectionné", "Total de la période filtrée", "📈", "emerald")
        self.lblBenefJour, self.subJour = creer_carte_kpi(1, "Bénéfice Aujourd'hui", "Ventes du jour", "💵", "blue")
        self.lblBenefMois, self.subMois = creer_carte_kpi(2, "Bénéfice du Mois", f"Mois en cours", "📅", "violet")
        self.lblMarge, self.subMarge = creer_carte_kpi(3, "Marge Commerciale Moy.", "Moyenne / produit vendu", "💹", "amber")

        # 3. BARRE DE FILTRES ADMINLTE (bordure grise #D2D6DE)
        filter_card = tk.Frame(container, bg="white", highlightbackground=ADMINLTE["gray"], highlightthickness=1)
        filter_card.pack(fill="x", pady=(0, 10))

        f_inner = tk.Frame(filter_card, bg="white", padx=16, pady=10)
        f_inner.pack(fill="x")

        # Filtre Date Début
        tk.Label(f_inner, text="Du :", font=("Segoe UI", 9, "bold"), bg="white", fg="#475569").pack(side="left")
        self.txtDateDebut = RoundedEntry(f_inner, bg_parent="white", radius=8, height=32, width=12)
        self.txtDateDebut.pack(side="left", padx=4)
        self.txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        self.txtDateDebut.bind("<KeyRelease>", self._filtrer_apres_delai)

        tk.Button(f_inner, text="📅", font=("Segoe UI", 8), bg="#F1F5F9", fg="#334155", bd=0, padx=6, pady=4,
                  cursor="hand2", command=lambda: self.ouvrir_calendrier(self.txtDateDebut)).pack(side="left", padx=(0, 10))

        # Filtre Date Fin
        tk.Label(f_inner, text="Au :", font=("Segoe UI", 9, "bold"), bg="white", fg="#475569").pack(side="left")
        self.txtDateFin = RoundedEntry(f_inner, bg_parent="white", radius=8, height=32, width=12)
        self.txtDateFin.pack(side="left", padx=4)
        self.txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        self.txtDateFin.bind("<KeyRelease>", self._filtrer_apres_delai)

        tk.Button(f_inner, text="📅", font=("Segoe UI", 8), bg="#F1F5F9", fg="#334155", bd=0, padx=6, pady=4,
                  cursor="hand2", command=lambda: self.ouvrir_calendrier(self.txtDateFin)).pack(side="left", padx=(0, 15))

        # Recherche Produit
        tk.Label(f_inner, text="🔍 Produit :", font=("Segoe UI", 9, "bold"), bg="white", fg="#475569").pack(side="left")
        self.txtRecherche = RoundedEntry(f_inner, bg_parent="white", radius=8, height=32, width=22)
        self.txtRecherche.pack(side="left", padx=6)
        self.txtRecherche.bind("<KeyRelease>", lambda e: self.appliquer_filtres())

        # Boutons Filtres Rapides (couleurs AdminLTE)
        RoundedButton(f_inner, "Aujourd'hui", icon="⚡", command=self.filtre_aujourdhui,
                      bg_color=ADMINLTE["blue"], hover_color=ADMINLTE["blue_dark"], fg_color="white",
                      radius=8, height=32, width=110, bg_parent="white").pack(side="left", padx=4)

        RoundedButton(f_inner, "30 Jours", icon="📅", command=self.reset_filtres,
                      bg_color=ADMINLTE["gray"], hover_color=ADMINLTE["gray_dark"], fg_color="#444444",
                      radius=8, height=32, width=95, bg_parent="white").pack(side="left", padx=4)

        # Bouton Recalculer Global (vert AdminLTE)
        RoundedButton(f_inner, "Recalculer", icon="⚙", command=self.recalculer_benefices,
                      bg_color=ADMINLTE["green"], hover_color=ADMINLTE["green_dark"],
                      radius=8, height=32, width=120, bg_parent="white").pack(side="right")


        # 4. TABLEAU DE DONNÉES FINANCIER
        table_card = tk.Frame(container, bg="white", highlightbackground=ADMINLTE["gray"], highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        t_head = tk.Frame(table_card, bg=ADMINLTE["body_bg"], padx=14, pady=8, highlightbackground=ADMINLTE["gray"], highlightthickness=1)
        t_head.pack(fill="x")
        tk.Label(t_head, text="📋 HISTORIQUE DES VENTES & PROFITS GÉNÉRÉS", font=("Segoe UI", 9, "bold"), bg=ADMINLTE["body_bg"], fg="#0F172A").pack(side="left")

        # Exports de la période choisie : ICI, au-dessus du tableau, toujours
        # visibles. (Dans la barre de filtres, ils pouvaient être coupés
        # sur les petits écrans car la barre déborde.)
        RoundedButton(t_head, "Exporter Excel", icon="📊", command=self.exporter_excel,
                      bg_color=ADMINLTE["green"], hover_color=ADMINLTE["green_dark"],
                      radius=8, height=30, width=140, bg_parent=ADMINLTE["body_bg"]).pack(side="right")
        RoundedButton(t_head, "Exporter PDF", icon="📄", command=self.exporter_pdf,
                      bg_color=ADMINLTE["red"], hover_color=ADMINLTE["red_dark"],
                      radius=8, height=30, width=130, bg_parent=ADMINLTE["body_bg"]).pack(side="right", padx=(0, 6))

        table_frame = tk.Frame(table_card, bg="white")
        table_frame.pack(fill="both", expand=True, padx=12, pady=10)

        colonnes = ("ID", "Date", "N° Facture", "Article / Produit", "Qté", "P. Achat", "P. Vente", "Marge U.", "Bénéfice Total")
        self.table = ttk.Treeview(table_frame, columns=colonnes, show="headings", style="Finance.Treeview", height=14)

        for c in colonnes:
            self.table.heading(c, text=c, command=lambda col=c: self.trier_colonne(col, False))

        self.table.column("ID", width=50, anchor="center")
        self.table.column("Date", width=100, anchor="center")
        self.table.column("N° Facture", width=130, anchor="w")
        self.table.column("Article / Produit", width=250, anchor="w")
        self.table.column("Qté", width=70, anchor="center")
        self.table.column("P. Achat", width=100, anchor="e")
        self.table.column("P. Vente", width=100, anchor="e")
        self.table.column("Marge U.", width=105, anchor="e")
        self.table.column("Bénéfice Total", width=125, anchor="e")

        # Lignes stylisées (perte = fond rouge clair AdminLTE)
        self.table.tag_configure("positif", background="#FFFFFF", foreground="#0F172A")
        self.table.tag_configure("perte", background="#F2DEDE", foreground=ADMINLTE["red"])

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.table.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        # 5. BARRE DE TOTAL AUTOMATIQUE PAR PÉRIODE (sous le tableau)
        #    Elle se recalcule toute seule à chaque changement de période :
        #    calendrier, frappe dans les dates, boutons rapides, recherche.
        pied = tk.Frame(table_card, bg=ADMINLTE["green"])
        pied.pack(fill="x")
        gauche = tk.Frame(pied, bg=ADMINLTE["green"])
        gauche.pack(side="left", padx=14, pady=8)
        tk.Label(gauche, text="BÉNÉFICE TOTAL DE LA PÉRIODE", font=("Segoe UI", 8, "bold"),
                 bg=ADMINLTE["green"], fg="#D9F2E3").pack(anchor="w")
        self.lblTotalPeriode = tk.Label(gauche, text="0 FBu", font=("Segoe UI", 16, "bold"),
                                        bg=ADMINLTE["green"], fg="white")
        self.lblTotalPeriode.pack(anchor="w")
        droite = tk.Frame(pied, bg=ADMINLTE["green"])
        droite.pack(side="right", padx=14, pady=8)
        self.lblPeriodeChoisie = tk.Label(droite, text="", font=("Segoe UI", 8, "bold"),
                                          bg=ADMINLTE["green"], fg="white", justify="right")
        self.lblPeriodeChoisie.pack(anchor="e")
        self.lblDetailPeriode = tk.Label(droite, text="", font=("Segoe UI", 8),
                                         bg=ADMINLTE["green"], fg="white", justify="right")
        self.lblDetailPeriode.pack(anchor="e")

    def ouvrir_calendrier(self, entry_cible):
        top_cal = tk.Toplevel(self)
        top_cal.title("Calendrier")
        top_cal.geometry("320x350")
        top_cal.configure(bg="white")
        top_cal.grab_set()

        now = datetime.now()
        annee, mois = now.year, now.month

        frame_ctrl = tk.Frame(top_cal, bg="white")
        frame_ctrl.pack(fill="x", padx=10, pady=10)
        lbl_mois = tk.Label(frame_ctrl, text="", font=("Segoe UI", 11, "bold"), bg="white")
        lbl_mois.pack(side="left")
        frame_cal = tk.Frame(top_cal, bg="white")
        frame_cal.pack(padx=10, pady=10)

        def dessiner(y, m):
            for w in frame_cal.winfo_children(): w.destroy()
            lbl_mois.config(text=f"{calendar.month_name[m]} {y}")
            for i, j in enumerate(["Lu","Ma","Me","Je","Ve","Sa","Di"]):
                tk.Label(frame_cal, text=j, font=("Segoe UI", 8, "bold"), bg="white", fg="#64748B", width=4).grid(row=0, column=i)
            for r, sem in enumerate(calendar.monthcalendar(y, m), 1):
                for c, jour in enumerate(sem):
                    if jour == 0:
                        tk.Label(frame_cal, text="", bg="white", width=4).grid(row=r, column=c)
                    else:
                        b = tk.Button(frame_cal, text=str(jour), width=4, bd=0, bg="white", font=("Segoe UI", 9),
                                      command=lambda j=jour, yy=y, mm=m: choisir(yy, mm, j))
                        if y == now.year and m == now.month and jour == now.day:
                            b.config(bg=VIVID["emerald"], fg="white")
                        b.grid(row=r, column=c, padx=1, pady=1)

        def choisir(y, m, d):
            entry_cible.delete(0, tk.END)
            entry_cible.insert(0, f"{d:02d}-{m:02d}-{y}")
            top_cal.destroy()
            self.appliquer_filtres()

        def prec():
            nonlocal annee, mois; mois -= 1
            if mois < 1: mois = 12; annee -= 1
            dessiner(annee, mois)

        def suiv():
            nonlocal annee, mois; mois += 1
            if mois > 12: mois = 1; annee += 1
            dessiner(annee, mois)

        tk.Button(frame_ctrl, text="<", bd=0, bg=ADMINLTE["gray"], command=prec).pack(side="left", padx=5)
        tk.Button(frame_ctrl, text=">", bd=0, bg=ADMINLTE["gray"], command=suiv).pack(side="left")
        tk.Button(frame_ctrl, text="Aujourd'hui", bg=VIVID["emerald"], fg="white", bd=0, font=("Segoe UI", 8, "bold"),
                  command=lambda: choisir(now.year, now.month, now.day)).pack(side="right")
        dessiner(annee, mois)

    def charger_toutes_donnees(self):
        try:
            self.cur.execute("""
                SELECT b.id, b.date_calcul, v.numero_facture, p.nom, b.quantite,
                       b.prix_achat, b.prix_vente, (b.prix_vente - b.prix_achat), b.benefice
                FROM benefices b
                LEFT JOIN ventes v ON b.vente_id = v.id
                LEFT JOIN produits p ON b.produit_id = p.id
                ORDER BY b.id DESC
            """)
            # PAS de LIMIT ici : l'export doit couvrir TOUTE la sélection.
            # Avec LIMIT 500, seules les 500 dernières lignes étaient
            # chargées, donc l'export ratait le reste de la période.
            self.all_rows = self.cur.fetchall()
        except:
            self.all_rows = []

    def _filtrer_apres_delai(self, event=None):
        """Recalcule le total 600 ms après la dernière frappe dans une date,
        pour ne pas filtrer à chaque caractère tapé."""
        if self._delai_filtre:
            try:
                self.after_cancel(self._delai_filtre)
            except Exception:
                pass
        self._delai_filtre = self.after(600, self.appliquer_filtres)

    def appliquer_filtres(self):
        self.table.delete(*self.table.get_children())
        d_debut = self.parse_date(self.txtDateDebut.get().strip())
        d_fin = self.parse_date(self.txtDateFin.get().strip())
        recherche = self.txtRecherche.get().strip().lower()

        filtrées = []
        for r in self.all_rows:
            dt = self.parse_date(str(r[1]))
            if d_debut and d_fin and dt:
                if not (d_debut.replace(hour=0, minute=0, second=0) <= dt <= d_fin.replace(hour=23, minute=59, second=59)):
                    continue
            if recherche and recherche not in str(r[3]).lower():
                continue
            filtrées.append(r)

        # Mémorisé pour l'export PDF : exactement ce que l'écran affiche
        self.filtrees = filtrées

        total = 0
        for r in filtrées:
            ben = float(r[8] or 0)
            tag = "positif" if ben >= 0 else "perte"
            self.table.insert("", tk.END, values=(
                r[0], r[1], r[2], r[3], f"{float(r[4] or 0):g}",
                fmt_num(r[5]), fmt_num(r[6]), fmt_num(r[7]), fmt_num(r[8])
            ), tags=(tag,))
            total += ben

        # Totaux automatiques de la période choisie
        total_ventes = sum(float(r[6] or 0) * float(r[4] or 0) for r in filtrées)
        total_achats = sum(float(r[5] or 0) * float(r[4] or 0) for r in filtrées)
        marge_moy = (sum(float(r[7] or 0) for r in filtrées) / len(filtrées)) if filtrées else 0
        self.total_filtre = total
        self.lblTotalBenef.config(text=f"{fmt_num(total)} FBu")
        self.subTotal.config(text=f"{len(filtrées)} opérations enregistrées")
        # Barre de total sous le tableau : toujours à jour avec la période
        self.lblTotalPeriode.config(text=f"{fmt_num(total)} FBu")
        self.lblPeriodeChoisie.config(
            text=f"Période : du {self.txtDateDebut.get().strip()} au {self.txtDateFin.get().strip()}")
        self.lblDetailPeriode.config(
            text=(f"Total ventes : {fmt_num(total_ventes)} FBu  •  Total achats : {fmt_num(total_achats)} FBu\n"
                  f"{len(filtrées)} opération(s)  •  Marge moyenne : {fmt_num(marge_moy)} FBu"))
        self.charger_resume_global()

    def _donnees_export(self):
        """Lignes + période + marge moyenne pour les exports (PDF / Excel).
        C'est exactement ce que l'écran affiche : période Du / Au + recherche produit."""
        periode = f"du {self.txtDateDebut.get().strip()} au {self.txtDateFin.get().strip()}"
        recherche = self.txtRecherche.get().strip()
        if recherche:
            periode += f"  •  Produit : {recherche}"
        lignes = [(str(r[1])[:10], str(r[2] or ""), str(r[3] or ""),
                   f"{float(r[4] or 0):g}", fmt_num(r[5]), fmt_num(r[6]),
                   fmt_num(r[7]), fmt_num(r[8])) for r in self.filtrees]
        marge_moy = (sum(float(r[7] or 0) for r in self.filtrees) / len(self.filtrees)) if self.filtrees else 0
        return lignes, periode, marge_moy

    def _nom_fichier_export(self, extension):
        return ("benefices_" + self.txtDateDebut.get().strip().replace("/", "-").replace(" ", "")
                + "_au_" + self.txtDateFin.get().strip().replace("/", "-").replace(" ", "") + extension)

    def exporter_pdf(self):
        """Exporte en PDF exactement la période choisie (Du / Au + recherche produit)."""
        # On recalcule les filtres juste avant d'exporter : l'export contient
        # alors EXACTEMENT ce que le tableau affiche à cet instant.
        self.appliquer_filtres()
        if not getattr(self, "filtrees", None):
            messagebox.showwarning("Export PDF", "Aucune donnée à exporter pour la période choisie.")
            return
        lignes, periode, marge_moy = self._donnees_export()
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer le PDF des bénéfices",
            defaultextension=".pdf",
            filetypes=[("Fichiers PDF", "*.pdf")],
            initialfile=self._nom_fichier_export(".pdf"))
        if not chemin:
            return
        try:
            generer_pdf_benefices(chemin, lignes, periode,
                                  fmt_num(self.total_filtre), len(lignes), fmt_num(marge_moy))
            messagebox.showinfo("Export PDF", f"PDF exporté avec succès :\n{os.path.basename(chemin)}\n{len(lignes)} ligne(s) exportée(s) sur la période choisie.")
        except Exception as e:
            messagebox.showerror("Export PDF", f"Impossible de créer le PDF :\n{e}")

    def exporter_excel(self):
        """Exporte en Excel (.xlsx) exactement la période choisie (Du / Au + recherche produit)."""
        # On recalcule les filtres juste avant d'exporter : l'export contient
        # alors EXACTEMENT ce que le tableau affiche à cet instant.
        self.appliquer_filtres()
        if not getattr(self, "filtrees", None):
            messagebox.showwarning("Export Excel", "Aucune donnée à exporter pour la période choisie.")
            return
        lignes, periode, marge_moy = self._donnees_export()
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer le fichier Excel des bénéfices",
            defaultextension=".xlsx",
            filetypes=[("Fichiers Excel", "*.xlsx")],
            initialfile=self._nom_fichier_export(".xlsx"))
        if not chemin:
            return
        try:
            generer_excel_benefices(chemin, lignes, periode,
                                    fmt_num(self.total_filtre), len(lignes), fmt_num(marge_moy))
            messagebox.showinfo("Export Excel", f"Fichier Excel exporté avec succès :\n{os.path.basename(chemin)}\n{len(lignes)} ligne(s) exportée(s) sur la période choisie.")
        except Exception as e:
            messagebox.showerror("Export Excel", f"Impossible de créer le fichier Excel :\n{e}")

    def charger_resume_global(self):
        try:
            today_str = datetime.now().strftime("%d-%m-%Y")
            today_dt = self.parse_date(today_str)
            self.cur.execute("SELECT date_calcul, benefice FROM benefices")
            rows = self.cur.fetchall()
            total_jour = 0
            total_mois = 0

            for ds, ben in rows:
                dt = self.parse_date(str(ds))
                b = float(ben or 0)
                if dt and today_dt and dt.date() == today_dt.date():
                    total_jour += b
                if dt and today_dt and dt.month == today_dt.month and dt.year == today_dt.year:
                    total_mois += b

            self.cur.execute("SELECT AVG(prix_vente - prix_achat) FROM benefices")
            marge = self.cur.fetchone()[0] or 0

            self.lblBenefJour.config(text=f"{fmt_num(total_jour)} FBu")
            self.subJour.config(text=f"{today_str}")

            self.lblBenefMois.config(text=f"{fmt_num(total_mois)} FBu")
            self.subMois.config(text=f"Mois {datetime.now().strftime('%m/%Y')}")

            self.lblMarge.config(text=f"{fmt_num(marge)} FBu")
            self.subMarge.config(text="Moyenne nette / article")
        except Exception as e:
            print("Erreur résumé global:", e)

    def reset_filtres(self):
        self.txtDateDebut.delete(0, tk.END)
        self.txtDateDebut.insert(0, (datetime.now() - timedelta(days=30)).strftime("%d-%m-%Y"))
        self.txtDateFin.delete(0, tk.END)
        self.txtDateFin.insert(0, datetime.now().strftime("%d-%m-%Y"))
        self.txtRecherche.delete(0, tk.END)
        self.appliquer_filtres()

    def filtre_aujourdhui(self):
        today = datetime.now().strftime("%d-%m-%Y")
        self.txtDateDebut.delete(0, tk.END); self.txtDateDebut.insert(0, today)
        self.txtDateFin.delete(0, tk.END); self.txtDateFin.insert(0, today)
        self.appliquer_filtres()

    def trier_colonne(self, col, reverse):
        data = [(self.table.set(k, col), k) for k in self.table.get_children('')]
        try:
            data.sort(key=lambda t: float(str(t[0]).replace(' ', '').replace('\u202f', '') or 0), reverse=reverse)
        except:
            data.sort(key=lambda t: str(t[0]).lower(), reverse=reverse)
        for idx, (val, k) in enumerate(data):
            self.table.move(k, '', idx)
        self.table.heading(col, command=lambda: self.trier_colonne(col, not reverse))

    def recalculer_benefices(self):
        if not messagebox.askyesno("Recalculer les bénéfices", "Êtes-vous sûr de vouloir synchroniser et recalculer tous les bénéfices depuis les détails des ventes ?"):
            return
        try:
            self.cur.execute("DELETE FROM benefices")
            self.cur.execute("""
                INSERT INTO benefices (vente_id, produit_id, prix_achat, prix_vente, quantite, benefice, date_calcul)
                SELECT dv.vente_id, dv.produit_id, dv.prix_achat, dv.prix_vente, dv.quantite, dv.total - (dv.prix_achat * dv.quantite), v.date_vente
                FROM detail_vente dv JOIN ventes v ON dv.vente_id = v.id
            """)
            self.conn.commit()
            messagebox.showinfo("Succès", "Tous les bénéfices ont été recalculés avec succès !")
            self.charger_toutes_donnees()
            self.appliquer_filtres()
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur", f"Erreur de calcul : {e}")

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Gestion des Bénéfices - Design AdminLTE")
    fenetre.geometry("1400x900")
    fenetre.configure(bg=ADMINLTE["body_bg"])
    fenetre.state('zoomed')
    app = PageBenefices(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
