import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3, os, sys
from datetime import datetime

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

# PALETTE ADMINLTE COULEURS VIVES & ÉCLATANTES
VIVID = {
    # 1. Bleu AdminLTE
    "blue": "#2563EB",
    "blue_dark": "#1D4ED8",
    # 2. Vert Succès AdminLTE
    "green": "#059669",
    "green_dark": "#047857",
    # 3. Orange / Ambre Alerte
    "orange": "#EA580C",
    "orange_dark": "#C2410C",
    # 4. Violet / Indigo Stats
    "purple": "#7C3AED",
    "purple_dark": "#6D28D9",
    # 5. Rouge Danger
    "red": "#DC2626",
    "red_dark": "#B91C1C",
    # Dark & Neutral
    "dark": "#0F172A",
    "bg_app": "#F1F5F9"
}

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Génère un rectangle à coins arrondis parfaits par interpolation de Bézier"""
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

# ==========================================
# COMPOSANT 1 : VRAIE CARTE ADMINLTE COLORÉE
# ==========================================
class AdminLteSmallBox(tk.Canvas):
    def __init__(self, parent, title, value="0", subtitle="", icon="📦",
                 bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"], height=108, **kwargs):
        super().__init__(parent, height=height, bg=VIVID["bg_app"], highlightthickness=0, bd=0, **kwargs)
        self.title = title
        self.value = value
        self.subtitle = subtitle
        self.icon = icon
        self.bg_color = bg_color
        self.footer_color = footer_color
        self.bind("<Configure>", self._draw)

    def _draw(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1: return
        self.delete("all")

        # 1. Corps coloré vif avec coins arrondis
        draw_rounded_rect(self, 2, 2, w - 3, h - 3, radius=12, fill=self.bg_color, outline="")

        # 2. Bandeau inférieur AdminLTE légèrement plus sombre
        footer_h = 24
        draw_rounded_rect(self, 2, h - footer_h - 2, w - 3, h - 3, radius=12, fill=self.footer_color, outline="")
        self.create_rectangle(2, h - footer_h - 2, w - 3, h - footer_h + 8, fill=self.footer_color, outline="")

        # 3. Texte du bandeau inférieur
        self.create_text(w // 2, h - (footer_h // 2) - 2, text="Détails du catalogue  ›", fill="white", font=("Segoe UI", 7, "bold"))

        # 4. Grand Chiffre Blanc Éclatant
        self.create_text(18, 28, text=str(self.value), fill="white", font=("Segoe UI", 22, "bold"), anchor="w")

        # 5. Titre en blanc
        self.create_text(18, 54, text=self.title.upper(), fill="#F8FAFC", font=("Segoe UI", 8, "bold"), anchor="w")

        # 6. Sous-titre
        self.create_text(18, 68, text=self.subtitle, fill="#E2E8F0", font=("Segoe UI", 7), anchor="w")

        # 7. Grande Icône à droite
        self.create_text(w - 28, 42, text=self.icon, fill="white", font=("Segoe UI Emoji", 26), anchor="center")

    def set_val(self, val):
        self.value = val
        self._draw()

    def set_sub(self, sub):
        self.subtitle = sub
        self._draw()

# ==========================================
# COMPOSANT 2 : CHAMP DE SAISIE ARRONDI
# ==========================================
class RoundedEntry(tk.Frame):
    def __init__(self, parent, bg_parent="white", entry_bg="#F8FAFC",
                 border_color="#CBD5E1", focus_color=VIVID["blue"], radius=10, height=36,
                 font=("Segoe UI", 10), **kwargs):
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
    def focus(self): self.entry.focus()
    def bind(self, *args, **kwargs): self.entry.bind(*args, **kwargs)

# ==========================================
# COMPOSANT 3 : BOUTON SAAS ARRONDI
# ==========================================
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"],
                 fg_color="white", radius=10, height=36, width=130, font=("Segoe UI", 9, "bold"),
                 icon="", bg_parent="#FFFFFF", **kwargs):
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
# CLASSE PRINCIPALE : PAGE CATÉGORIES
# ==========================================
class PageCategories(tk.Frame):
    def __init__(self, parent, on_retour=None, db_path=None):
        super().__init__(parent, bg=VIVID["bg_app"])
        self.parent = parent
        self.on_retour = on_retour
        self.db_path = db_path or DB_PATH

        self.conn = sqlite3.connect(self.db_path)
        self.cur = self.conn.cursor()

        self.verifier_schema()
        self.configurer_styles()
        self.creer_interface()
        self.vider()
        self.charger()

    def verifier_schema(self):
        try:
            self.cur.execute("ALTER TABLE categories ADD COLUMN description TEXT")
            self.conn.commit()
        except: pass
        try:
            self.cur.execute("ALTER TABLE categories ADD COLUMN color TEXT DEFAULT '#2563EB'")
            self.conn.commit()
        except: pass

    def configurer_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except: pass

        style.configure(
            "AdminLTE.Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            rowheight=36,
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
            padding=(8, 10)
        )
        style.map(
            "AdminLTE.Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", "#1D4ED8")]
        )

    def detruire(self):
        try:
            self.conn.close()
        except: pass
        self.destroy()

    def action_retour(self):
        if self.on_retour:
            self.on_retour()

    def creer_interface(self):
        # 1. EN-TÊTE SUPÉRIEUR SLATE AVEC BOUTON RETOUR
        header = tk.Frame(self, bg=VIVID["dark"], height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        h_inner = tk.Frame(header, bg=VIVID["dark"])
        h_inner.pack(fill="both", expand=True, padx=20)

        if self.on_retour:
            btn_retour = RoundedButton(
                h_inner, text="Tableau de bord", icon="←", command=self.action_retour,
                bg_color="#1E293B", hover_color=VIVID["blue"], fg_color="#F8FAFC",
                radius=14, height=36, width=160, bg_parent=VIVID["dark"]
            )
            btn_retour.pack(side="left", pady=14)
            tk.Frame(h_inner, bg="#334155", width=1, height=26).pack(side="left", padx=16, pady=18)

        t_box = tk.Frame(h_inner, bg=VIVID["dark"])
        t_box.pack(side="left", fill="y", pady=12)
        tk.Label(t_box, text="GESTION DES FAMILLES & CATÉGORIES", font=("Segoe UI", 11, "bold"), bg=VIVID["dark"], fg="white").pack(anchor="w")
        tk.Label(t_box, text="Organisation du catalogue • Structure des stocks • Performances", font=("Segoe UI", 8), bg=VIVID["dark"], fg="#94A3B8").pack(anchor="w")

        tk.Label(h_inner, text=f"📅 {datetime.now().strftime('%d/%m/%Y')}", font=("Segoe UI", 9, "bold"), bg=VIVID["dark"], fg="#38BDF8").pack(side="right", padx=10)

        # CONTENEUR PRINCIPAL
        container = tk.Frame(self, bg=VIVID["bg_app"])
        container.pack(fill="both", expand=True, padx=20, pady=12)

        # 2. LES 4 VRAIES SMALL-BOXES ADMINLTE AUX COULEURS VIVES
        kpi_row = tk.Frame(container, bg=VIVID["bg_app"])
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4): kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        # 1. BLEU ROI
        self.box_total = AdminLteSmallBox(
            kpi_row, title="Total Catégories", value="0", subtitle="Familles de produits",
            icon="📁", bg_color=VIVID["blue"], footer_color=VIVID["blue_dark"]
        )
        self.box_total.grid(row=0, column=0, sticky="nsew", padx=4)

        # 2. VERT ÉMERAUDE
        self.box_produits = AdminLteSmallBox(
            kpi_row, title="Articles Liés", value="0", subtitle="Produits en stock",
            icon="📦", bg_color=VIVID["green"], footer_color=VIVID["green_dark"]
        )
        self.box_produits.grid(row=0, column=1, sticky="nsew", padx=4)

        # 3. ORANGE FLAMBOYANT
        self.box_vides = AdminLteSmallBox(
            kpi_row, title="Catégories Vides", value="0", subtitle="À compléter",
            icon="⚠️", bg_color=VIVID["orange"], footer_color=VIVID["orange_dark"]
        )
        self.box_vides.grid(row=0, column=2, sticky="nsew", padx=4)

        # 4. VIOLET IMPÉRIAL
        self.box_moyenne = AdminLteSmallBox(
            kpi_row, title="Articles / Catégorie", value="0.0", subtitle="Densité moyenne",
            icon="📊", bg_color=VIVID["purple"], footer_color=VIVID["purple_dark"]
        )
        self.box_moyenne.grid(row=0, column=3, sticky="nsew", padx=4)

        # 3. FORMULAIRE FICHE CATÉGORIE
        form_card = tk.Frame(container, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        form_card.pack(fill="x", pady=(0, 12))

        f_header = tk.Frame(form_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground="#E2E8F0", highlightthickness=1)
        f_header.pack(fill="x")
        tk.Label(f_header, text="📝 FICHE CATÉGORIE", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg="#0F172A").pack(side="left")
        self.lbl_mode = tk.Label(f_header, text="● Nouvelle Catégorie", font=("Segoe UI", 8, "bold"), bg="#EFF6FF", fg=VIVID["blue"], padx=8, pady=2)
        self.lbl_mode.pack(side="left", padx=10)

        f_body = tk.Frame(form_card, bg="white", padx=16, pady=12)
        f_body.pack(fill="x")
        f_body.grid_columnconfigure(0, weight=1)
        f_body.grid_columnconfigure(1, weight=2)
        f_body.grid_columnconfigure(2, weight=0)

        # Nom
        c1 = tk.Frame(f_body, bg="white")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(c1, text="Nom de la catégorie *", font=("Segoe UI", 8, "bold"), bg="white", fg=VIVID["red"]).pack(anchor="w")
        self.txtNom = RoundedEntry(c1, bg_parent="white", focus_color=VIVID["blue"], radius=8, height=36)
        self.txtNom.pack(fill="x", pady=(2, 0))

        # Description
        c2 = tk.Frame(f_body, bg="white")
        c2.grid(row=0, column=1, sticky="nsew", padx=8)
        tk.Label(c2, text="Description détaillée", font=("Segoe UI", 8), bg="white", fg="#64748B").pack(anchor="w")
        self.txtDesc = RoundedEntry(c2, bg_parent="white", focus_color=VIVID["blue"], radius=8, height=36)
        self.txtDesc.pack(fill="x", pady=(2, 0))

        # Boutons d'action arrondis aux couleurs vives
        btn_box = tk.Frame(f_body, bg="white")
        btn_box.grid(row=0, column=2, sticky="e", padx=(8, 0), pady=(14, 0))

        RoundedButton(btn_box, "Ajouter", icon="＋", command=self.ajouter,
                      bg_color=VIVID["green"], hover_color=VIVID["green_dark"], radius=8, width=105, height=36).pack(side="left", padx=3)

        RoundedButton(btn_box, "Modifier", icon="✎", command=self.modifier,
                      bg_color=VIVID["blue"], hover_color=VIVID["blue_dark"], radius=8, width=105, height=36).pack(side="left", padx=3)

        RoundedButton(btn_box, "Supprimer", icon="🗑", command=self.supprimer,
                      bg_color=VIVID["red"], hover_color=VIVID["red_dark"], radius=8, width=110, height=36).pack(side="left", padx=3)

        RoundedButton(btn_box, "Vider", icon="↺", command=self.vider,
                      bg_color="#E2E8F0", hover_color="#CBD5E1", fg_color="#334155", radius=8, width=80, height=36).pack(side="left", padx=3)

        # 4. TABLEAU DE DONNÉES AVEC RECHERCHE EN DIRECT
        table_card = tk.Frame(container, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        tb = tk.Frame(table_card, bg="#F8FAFC", padx=16, pady=8, highlightbackground="#E2E8F0", highlightthickness=1)
        tb.pack(fill="x")
        tk.Label(tb, text="📋 CATALOGUE DES FAMILLES D'ARTICLES", font=("Segoe UI", 9, "bold"), bg="#F8FAFC", fg="#0F172A").pack(side="left")

        # Recherche arrondie avec icône bleue
        sbox = tk.Frame(tb, bg="#F8FAFC")
        sbox.pack(side="right")
        tk.Label(sbox, text="🔍", bg="#F8FAFC", fg=VIVID["blue"], font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
        self.txtRecherche = RoundedEntry(sbox, bg_parent="#F8FAFC", entry_bg="white", border_color="#BFDBFE",
                                         focus_color=VIVID["blue"], radius=8, height=30, width=26)
        self.txtRecherche.pack(side="left")
        self.txtRecherche.bind("<KeyRelease>", lambda e: self.charger())

        # Grille
        t_frame = tk.Frame(table_card, bg="white")
        t_frame.pack(fill="both", expand=True, padx=12, pady=10)

        colonnes = ("ID", "Nom", "Nb Produits", "Description", "Statut")
        self.table = ttk.Treeview(t_frame, columns=colonnes, show="headings", style="AdminLTE.Treeview", height=12)

        self.table.heading("ID", text="#")
        self.table.heading("Nom", text="NOM DE LA CATÉGORIE")
        self.table.heading("Nb Produits", text="ARTICLES LIÉS")
        self.table.heading("Description", text="DESCRIPTION")
        self.table.heading("Statut", text="ÉTAT")

        self.table.column("ID", width=50, anchor="center")
        self.table.column("Nom", width=250, anchor="w")
        self.table.column("Nb Produits", width=120, anchor="center")
        self.table.column("Description", width=420, anchor="w")
        self.table.column("Statut", width=120, anchor="center")

        self.table.tag_configure("ok", background="#FFFFFF", foreground="#0F172A")
        self.table.tag_configure("vide", background="#FFF7ED", foreground=VIVID["orange"])

        scroll = ttk.Scrollbar(t_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.table.bind("<<TreeviewSelect>>", self.selection)
        self.table.bind("<Double-1>", lambda e: self.txtNom.focus())

    def charger(self):
        self.table.delete(*self.table.get_children())
        mot = f"%{self.txtRecherche.get().strip()}%"

        self.cur.execute("""
            SELECT c.id, c.nom, c.description,
                   (SELECT COUNT(*) FROM produits p WHERE p.categorie = c.id) as nb_prod
            FROM categories c
            WHERE c.nom LIKE ? OR c.description LIKE ?
            ORDER BY c.nom ASC
        """, (mot, mot))

        rows = self.cur.fetchall()
        total_prod = 0
        vides = 0

        for id_, nom, desc, nb in rows:
            nb_p = nb or 0
            total_prod += nb_p
            if nb_p == 0:
                vides += 1
                statut = "⚠ Vide"
                tag = "vide"
            else:
                statut = f"✓ {nb_p} article(s)"
                tag = "ok"

            self.table.insert("", tk.END, values=(
                id_, nom, nb_p, desc or "-", statut
            ), tags=(tag,))

        # Mise à jour des Small-Boxes aux couleurs vives
        nb_cat = len(rows)
        self.box_total.set_val(nb_cat)
        self.box_produits.set_val(total_prod)
        self.box_vides.set_val(vides)

        if vides > 0:
            self.box_vides.set_sub(f"{vides} à réapprovisionner")
        else:
            self.box_vides.set_sub("Toutes utilisées ✓")

        moy = (total_prod / nb_cat) if nb_cat > 0 else 0
        self.box_moyenne.set_val(f"{moy:.1f}")

    def vider(self):
        self.lbl_mode.config(text="● Nouvelle Catégorie", bg="#EFF6FF", fg=VIVID["blue"])
        self.txtNom.delete(0, tk.END)
        self.txtDesc.delete(0, tk.END)
        if self.table.selection():
            self.table.selection_remove(self.table.selection())
        self.txtNom.focus()

    def ajouter(self):
        nom = self.txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Champs requis", "Le nom de la catégorie est obligatoire.")
            self.txtNom.focus()
            return
        if len(nom) < 2:
            messagebox.showwarning("Nom trop court", "Le nom doit comporter au moins 2 caractères.")
            return
        try:
            self.cur.execute("INSERT INTO categories (nom, description) VALUES (?, ?)", (nom, self.txtDesc.get().strip()))
            self.conn.commit()
            self.vider()
            self.charger()
            messagebox.showinfo("Succès", f"La catégorie '{nom}' a été créée avec succès !")
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", f"Une catégorie portant le nom '{nom}' existe déjà.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def selection(self, event):
        if not self.table.selection(): return
        vals = self.table.item(self.table.selection()[0])["values"]
        self.lbl_mode.config(text=f"✎ Édition : #{vals[0]} - {vals[1][:20]}", bg="#FFF7ED", fg=VIVID["orange"])
        self.txtNom.delete(0, tk.END); self.txtNom.insert(0, vals[1])
        self.txtDesc.delete(0, tk.END); self.txtDesc.insert(0, "" if vals[3] == "-" else vals[3])

    def modifier(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection requise", "Veuillez d'abord sélectionner une catégorie dans la liste.")
            return
        id_ = self.table.item(self.table.selection()[0])["values"][0]
        nom = self.txtNom.get().strip()
        if not nom:
            messagebox.showwarning("Champs requis", "Le nom est obligatoire.")
            return
        try:
            self.cur.execute("UPDATE categories SET nom=?, description=? WHERE id=?", (nom, self.txtDesc.get().strip(), id_))
            self.conn.commit()
            self.charger()
            messagebox.showinfo("Succès", "Catégorie mise à jour avec succès.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Doublon", "Une catégorie porte déjà ce nom.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def supprimer(self):
        if not self.table.selection():
            messagebox.showwarning("Sélection requise", "Veuillez sélectionner une catégorie à supprimer.")
            return
        vals = self.table.item(self.table.selection()[0])["values"]
        id_, nom, nb_prod = vals[0], vals[1], vals[2]
        if int(nb_prod or 0) > 0:
            messagebox.showerror("Action impossible", f"Impossible de supprimer '{nom}' :\nCette catégorie contient actuellement {nb_prod} produit(s).\nVeuillez d'abord réassigner ou supprimer ces produits.")
            return
        if not messagebox.askyesno("Confirmation", f"Êtes-vous sûr de vouloir supprimer définitivement la catégorie '{nom}' ?"):
            return
        try:
            self.cur.execute("DELETE FROM categories WHERE id=?", (id_,))
            self.conn.commit()
            self.charger()
            self.vider()
            messagebox.showinfo("Supprimé", "Catégorie supprimée avec succès.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

if __name__ == "__main__":
    fenetre = tk.Tk()
    fenetre.title("Gestion des Catégories - AdminLTE Couleurs Vives")
    fenetre.geometry("1100x700")
    fenetre.configure(bg=VIVID["bg_app"])
    fenetre.state('zoomed')
    app = PageCategories(fenetre)
    app.pack(fill="both", expand=True)

    def on_closing():
        app.detruire()
        fenetre.destroy()
    fenetre.protocol("WM_DELETE_WINDOW", on_closing)
    fenetre.mainloop()
