"""
Couche données CSV pour l'inventaire frigo et le menu.
Compatible Streamlit Cloud (pas de SQLite). Les données sont dans le dossier data/.
Si le dossier du projet n'est pas inscriptible (ex. Cloud), utilisation de /tmp.
"""
import csv
import tempfile
from datetime import date
from pathlib import Path

def _get_data_dir():
    base = Path(__file__).parent / "data"
    try:
        base.mkdir(parents=True, exist_ok=True)
        (base / ".write_test").write_text("")
        (base / ".write_test").unlink(missing_ok=True)
        return base
    except (OSError, PermissionError):
        base = Path(tempfile.gettempdir()) / "inventaire_frigo"
        base.mkdir(parents=True, exist_ok=True)
        return base

DATA_DIR = _get_data_dir()
ALIMENTS_CSV = DATA_DIR / "aliments.csv"
PLATS_CSV = DATA_DIR / "plats.csv"
INGREDIENTS_CSV = DATA_DIR / "ingredients.csv"

ALIMENTS_HEADER = ["id", "nom", "date_peremption", "quantite", "date_ajout", "perimable"]
PLATS_HEADER = ["id", "nom"]
INGREDIENTS_HEADER = ["id", "plat_id", "nom", "quantite_requise"]


def get_conn():
    """Retourne le chemin du dossier data (compatibilité avec l'interface utilisée par app.py)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR


def init_db(conn):
    """Crée les fichiers CSV avec en-têtes s'ils n'existent pas."""
    for path, header in [
        (ALIMENTS_CSV, ALIMENTS_HEADER),
        (PLATS_CSV, PLATS_HEADER),
        (INGREDIENTS_CSV, INGREDIENTS_HEADER),
    ]:
        if not path.exists():
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(header)


def _read_csv(path, header):
    """Lit un CSV et retourne une liste de dicts. Les clés sont les noms de colonnes."""
    if not path.exists():
        return []
    rows = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, fieldnames=header)
        next(reader, None)  # skip header
        for r in reader:
            if r.get(header[0]) or r.get(header[1]):  # au moins id ou premier champ utile
                rows.append(r)
    return rows


def _write_csv(path, header, rows):
    """Écrit une liste de dicts dans un CSV."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def _next_id(rows, key="id"):
    """Retourne le prochain id (max + 1). rows = liste de dicts avec clé key (entier ou str)."""
    if not rows:
        return 1
    ids = []
    for r in rows:
        v = r.get(key)
        if v is not None and v != "":
            ids.append(int(v) if isinstance(v, str) and v.isdigit() else int(v))
    return max(ids) + 1 if ids else 1


def _row_to_aliment(r):
    d = dict(r)
    if "id" in d and d["id"] != "":
        d["id"] = int(d["id"]) if str(d["id"]).isdigit() else d["id"]
    if "perimable" in d:
        d["perimable"] = 1 if str(d.get("perimable", "1")).strip() in ("1", "True", "true") else 0
    return d


def _row_to_plat(r):
    d = dict(r)
    if "id" in d and d["id"] != "":
        d["id"] = int(d["id"]) if str(d["id"]).isdigit() else d["id"]
    return d


def _row_to_ingredient(r):
    d = dict(r)
    if "id" in d and d["id"] != "":
        d["id"] = int(d["id"]) if str(d["id"]).isdigit() else d["id"]
    if "plat_id" in d and d["plat_id"] != "":
        d["plat_id"] = int(d["plat_id"]) if str(d["plat_id"]).isdigit() else d["plat_id"]
    return d


# --- CRUD Aliments ---

def add_aliment(conn, nom, date_peremption=None, quantite=None, perimable=True):
    perimable_int = 1 if perimable else 0
    if perimable and date_peremption is not None:
        if isinstance(date_peremption, str):
            date_peremption = date.fromisoformat(date_peremption)
        dp = date_peremption.isoformat()
    else:
        dp = "9999-12-31"
    today = date.today().isoformat()
    rows = _read_csv(ALIMENTS_CSV, ALIMENTS_HEADER)
    new_id = _next_id(rows)
    row = {
        "id": new_id,
        "nom": nom.strip(),
        "date_peremption": dp,
        "quantite": quantite or "",
        "date_ajout": today,
        "perimable": perimable_int,
    }
    rows.append(row)
    _write_csv(ALIMENTS_CSV, ALIMENTS_HEADER, rows)
    return new_id


def list_aliments(conn, order_by_peremption=True):
    rows = [_row_to_aliment(r) for r in _read_csv(ALIMENTS_CSV, ALIMENTS_HEADER)]
    if order_by_peremption:
        today = date.today()
        def sort_key(a):
            if not a.get("perimable", 1):
                return (999999, 0)
            d = a["date_peremption"]
            if isinstance(d, str):
                d = date.fromisoformat(d)
            return (0, (d - today).days)
        rows.sort(key=sort_key)
    return rows


def delete_aliment(conn, aliment_id):
    rows = _read_csv(ALIMENTS_CSV, ALIMENTS_HEADER)
    aid = int(aliment_id)
    rows = [r for r in rows if int(r.get("id", 0)) != aid]
    _write_csv(ALIMENTS_CSV, ALIMENTS_HEADER, rows)


def get_aliment_by_id(conn, aliment_id):
    rows = [_row_to_aliment(r) for r in _read_csv(ALIMENTS_CSV, ALIMENTS_HEADER)]
    aid = int(aliment_id)
    for r in rows:
        if r.get("id") == aid:
            return r
    return None


# --- CRUD Plats ---

def add_plat(conn, nom):
    rows = _read_csv(PLATS_CSV, PLATS_HEADER)
    new_id = _next_id(rows)
    rows.append({"id": new_id, "nom": nom.strip()})
    _write_csv(PLATS_CSV, PLATS_HEADER, rows)
    return new_id


def list_plats(conn):
    rows = [_row_to_plat(r) for r in _read_csv(PLATS_CSV, PLATS_HEADER)]
    rows.sort(key=lambda x: (x.get("nom") or "").lower())
    return rows


def get_plat(conn, plat_id):
    rows = [_row_to_plat(r) for r in _read_csv(PLATS_CSV, PLATS_HEADER)]
    pid = int(plat_id)
    for r in rows:
        if r.get("id") == pid:
            return r
    return None


def update_plat(conn, plat_id, nom):
    rows = _read_csv(PLATS_CSV, PLATS_HEADER)
    pid = int(plat_id)
    for r in rows:
        if r.get("id") == pid:
            r["nom"] = nom.strip()
            break
    _write_csv(PLATS_CSV, PLATS_HEADER, rows)


def delete_plat(conn, plat_id):
    pid = int(plat_id)
    plats = [r for r in _read_csv(PLATS_CSV, PLATS_HEADER) if int(r.get("id", 0)) != pid]
    _write_csv(PLATS_CSV, PLATS_HEADER, plats)
    ingredients = [r for r in _read_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER) if int(r.get("plat_id", 0)) != pid]
    _write_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER, ingredients)


# --- CRUD Ingrédients ---

def add_ingredient(conn, plat_id, nom, quantite_requise=None):
    rows = _read_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER)
    new_id = _next_id(rows)
    rows.append({
        "id": new_id,
        "plat_id": int(plat_id),
        "nom": nom.strip(),
        "quantite_requise": quantite_requise or "",
    })
    _write_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER, rows)
    return new_id


def list_ingredients_for_plat(conn, plat_id):
    rows = [_row_to_ingredient(r) for r in _read_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER)]
    pid = int(plat_id)
    rows = [r for r in rows if r.get("plat_id") == pid]
    rows.sort(key=lambda x: (x.get("nom") or "").lower())
    return rows


def delete_ingredient(conn, ingredient_id):
    rows = _read_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER)
    iid = int(ingredient_id)
    rows = [r for r in rows if int(r.get("id", 0)) != iid]
    _write_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER, rows)


def set_ingredients_for_plat(conn, plat_id, ingredients):
    all_rows = _read_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER)
    pid = int(plat_id)
    rows = [r for r in all_rows if int(r.get("plat_id", 0)) != pid]
    next_id = _next_id(all_rows)
    for ing in ingredients:
        nom = (ing.get("nom") or "").strip()
        if nom:
            rows.append({
                "id": next_id,
                "plat_id": pid,
                "nom": nom,
                "quantite_requise": ing.get("quantite_requise") or "",
            })
            next_id += 1
    _write_csv(INGREDIENTS_CSV, INGREDIENTS_HEADER, rows)


# --- Vérification ingrédients vs inventaire ---

def find_matching_aliments(conn, nom_ingredient):
    nom_ingredient = nom_ingredient.strip().lower()
    rows = [_row_to_aliment(r) for r in _read_csv(ALIMENTS_CSV, ALIMENTS_HEADER)]
    today = date.today()
    result = []
    for r in rows:
        if (r.get("nom") or "").strip().lower() != nom_ingredient:
            continue
        d = dict(r)
        if not d.get("perimable", 1):
            d["jours_restants"] = None
        else:
            dp = d.get("date_peremption")
            if isinstance(dp, str):
                dp = date.fromisoformat(dp)
            d["jours_restants"] = (dp - today).days
        result.append(d)
    return result


def get_ingredients_manquants(conn):
    plats = list_plats(conn)
    manquants = {}
    for p in plats:
        for ing in list_ingredients_for_plat(conn, p["id"]):
            nom = (ing.get("nom") or "").strip()
            if not nom:
                continue
            key = nom.lower()
            match = find_matching_aliments(conn, nom)
            utilisable = [m for m in match if m.get("jours_restants") is None or m["jours_restants"] >= 0]
            if not utilisable:
                if key not in manquants:
                    manquants[key] = {"nom": nom, "quantites": [], "plats": []}
                manquants[key]["plats"].append(p["nom"])
                if ing.get("quantite_requise"):
                    manquants[key]["quantites"].append(ing["quantite_requise"])
    return list(manquants.values())
