"""
Couche données SQLite pour l'inventaire frigo et le menu.
Connexion mise en cache via Streamlit pour éviter de recréer la connexion à chaque rerun.
"""
import sqlite3
from datetime import date
from pathlib import Path

# Fichier DB dans le répertoire du projet
DB_PATH = Path(__file__).parent / "inventaire.db"


def get_conn():
    """Retourne une connexion SQLite (à appeler via st.cache_resource dans app.py)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn):
    """Crée les tables aliments, plats, ingredients si elles n'existent pas."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS aliments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            date_peremption DATE NOT NULL,
            quantite TEXT,
            date_ajout DATE DEFAULT CURRENT_DATE,
            perimable INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS plats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plat_id INTEGER NOT NULL,
            nom TEXT NOT NULL,
            quantite_requise TEXT,
            FOREIGN KEY (plat_id) REFERENCES plats(id) ON DELETE CASCADE
        );
    """)
    conn.commit()
    # Migration : ajouter la colonne perimable si elle n'existe pas (bases créées avant)
    try:
        conn.execute("ALTER TABLE aliments ADD COLUMN perimable INTEGER DEFAULT 1")
        conn.commit()
    except sqlite3.OperationalError:
        pass  # colonne déjà présente


# --- CRUD Aliments ---

def add_aliment(conn, nom, date_peremption=None, quantite=None, perimable=True):
    """Ajoute un aliment. date_peremption: date ou str (ignoré si perimable=False)."""
    perimable_int = 1 if perimable else 0
    if perimable and date_peremption is not None:
        if isinstance(date_peremption, str):
            date_peremption = date.fromisoformat(date_peremption)
        dp = date_peremption.isoformat()
    else:
        dp = "9999-12-31"  # sentinelle pour non périssable
    conn.execute(
        "INSERT INTO aliments (nom, date_peremption, quantite, perimable) VALUES (?, ?, ?, ?)",
        (nom.strip(), dp, quantite or "", perimable_int),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def list_aliments(conn, order_by_peremption=True):
    """Liste tous les aliments. Par défaut tri : périssables par date, puis non périssables."""
    cur = conn.execute(
        "SELECT id, nom, date_peremption, quantite, date_ajout, COALESCE(perimable, 1) AS perimable FROM aliments"
    )
    rows = [dict(r) for r in cur.fetchall()]
    if order_by_peremption:
        today = date.today()
        def sort_key(a):
            if not a.get("perimable", 1):
                return (999999, 0)  # non périssables à la fin
            d = date.fromisoformat(a["date_peremption"]) if isinstance(a["date_peremption"], str) else a["date_peremption"]
            return (0, (d - today).days)
        rows.sort(key=sort_key)
    return rows


def delete_aliment(conn, aliment_id):
    """Supprime un aliment par id."""
    conn.execute("DELETE FROM aliments WHERE id = ?", (aliment_id,))
    conn.commit()


def get_aliment_by_id(conn, aliment_id):
    """Retourne un aliment par id ou None."""
    cur = conn.execute(
        "SELECT id, nom, date_peremption, quantite, date_ajout, COALESCE(perimable, 1) AS perimable FROM aliments WHERE id = ?",
        (aliment_id,),
    )
    row = cur.fetchone()
    return dict(row) if row else None


# --- CRUD Plats ---

def add_plat(conn, nom):
    """Ajoute un plat. Retourne l'id du plat créé."""
    conn.execute("INSERT INTO plats (nom) VALUES (?)", (nom.strip(),))
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def list_plats(conn):
    """Liste tous les plats."""
    cur = conn.execute("SELECT id, nom FROM plats ORDER BY nom")
    return [dict(r) for r in cur.fetchall()]


def get_plat(conn, plat_id):
    """Retourne un plat par id ou None."""
    cur = conn.execute("SELECT id, nom FROM plats WHERE id = ?", (plat_id,))
    row = cur.fetchone()
    return dict(row) if row else None


def update_plat(conn, plat_id, nom):
    """Met à jour le nom d'un plat."""
    conn.execute("UPDATE plats SET nom = ? WHERE id = ?", (nom.strip(), plat_id))
    conn.commit()


def delete_plat(conn, plat_id):
    """Supprime un plat et ses ingrédients (CASCADE)."""
    conn.execute("DELETE FROM ingredients WHERE plat_id = ?", (plat_id,))
    conn.execute("DELETE FROM plats WHERE id = ?", (plat_id,))
    conn.commit()


# --- CRUD Ingrédients ---

def add_ingredient(conn, plat_id, nom, quantite_requise=None):
    """Ajoute un ingrédient à un plat."""
    conn.execute(
        "INSERT INTO ingredients (plat_id, nom, quantite_requise) VALUES (?, ?, ?)",
        (plat_id, nom.strip(), quantite_requise or ""),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def list_ingredients_for_plat(conn, plat_id):
    """Liste les ingrédients d'un plat."""
    cur = conn.execute(
        "SELECT id, plat_id, nom, quantite_requise FROM ingredients WHERE plat_id = ? ORDER BY nom",
        (plat_id,),
    )
    return [dict(r) for r in cur.fetchall()]


def delete_ingredient(conn, ingredient_id):
    """Supprime un ingrédient par id."""
    conn.execute("DELETE FROM ingredients WHERE id = ?", (ingredient_id,))
    conn.commit()


def set_ingredients_for_plat(conn, plat_id, ingredients):
    """
    Remplace la liste des ingrédients d'un plat.
    ingredients: liste de dicts {"nom": str, "quantite_requise": str (optionnel)}
    """
    conn.execute("DELETE FROM ingredients WHERE plat_id = ?", (plat_id,))
    for ing in ingredients:
        nom = (ing.get("nom") or "").strip()
        if nom:
            add_ingredient(conn, plat_id, nom, ing.get("quantite_requise"))
    conn.commit()


# --- Vérification ingrédients vs inventaire ---

def find_matching_aliments(conn, nom_ingredient):
    """
    Retourne les aliments dont le nom correspond (insensible à la casse).
    Chaque entrée inclut les infos aliment + jours_restants (None si non périssable).
    """
    cur = conn.execute(
        "SELECT id, nom, date_peremption, quantite, COALESCE(perimable, 1) AS perimable FROM aliments WHERE LOWER(TRIM(nom)) = LOWER(?)",
        (nom_ingredient.strip(),),
    )
    rows = cur.fetchall()
    today = date.today()
    result = []
    for r in rows:
        d = dict(r)
        if not d.get("perimable", 1):
            d["jours_restants"] = None  # non périssable = toujours dispo
        else:
            dp = d["date_peremption"]
            if isinstance(dp, str):
                dp = date.fromisoformat(dp)
            d["jours_restants"] = (dp - today).days
        result.append(d)
    return result


def get_ingredients_manquants(conn):
    """
    Agrège tous les ingrédients des plats et indique lesquels sont manquants
    (absents de l'inventaire ou uniquement périmés).
    Retourne une liste de dicts: nom, quantites (liste de quantite_requise), plats (noms des plats).
    """
    plats = list_plats(conn)
    manquants = {}  # nom_lower -> {nom, quantites: [], plats: []}
    for p in plats:
        for ing in list_ingredients_for_plat(conn, p["id"]):
            nom = (ing.get("nom") or "").strip()
            if not nom:
                continue
            key = nom.lower()
            match = find_matching_aliments(conn, nom)
            # Manquant si pas de match ou seulement des aliments périmés (jours_restants < 0)
            utilisable = [m for m in match if m.get("jours_restants") is None or m["jours_restants"] >= 0]
            if not utilisable:
                if key not in manquants:
                    manquants[key] = {"nom": nom, "quantites": [], "plats": []}
                manquants[key]["plats"].append(p["nom"])
                if ing.get("quantite_requise"):
                    manquants[key]["quantites"].append(ing["quantite_requise"])
    return list(manquants.values())
