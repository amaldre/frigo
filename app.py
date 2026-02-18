"""
Application Streamlit - Inventaire frigo et menu.
Pages : Inventaire, Mes plats, Vérification des ingrédients.
Protection optionnelle par mot de passe (secrets ou variable d'environnement).
"""
import os
import streamlit as st
from datetime import date

import database as db


def get_configured_password():
    """Mot de passe depuis Streamlit secrets (déploiement) ou variable d'environnement INVENTAIRE_PASSWORD."""
    try:
        if hasattr(st, "secrets") and st.secrets.get("password"):
            return st.secrets["password"]
    except Exception:
        pass
    return os.environ.get("INVENTAIRE_PASSWORD") or None


def check_password():
    """Affiche le formulaire de mot de passe et retourne True si l'utilisateur est authentifié."""
    if st.session_state.get("authenticated"):
        return True
    pwd = get_configured_password()
    if not pwd:
        return True  # pas de mot de passe configuré = accès libre
    st.markdown("### Accès protégé")
    with st.form("login"):
        entered = st.text_input("Mot de passe", type="password", placeholder="Entrez le mot de passe")
        if st.form_submit_button("Accéder"):
            if entered == pwd:
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("Mot de passe incorrect.")
    return False

# Connexion SQLite mise en cache
@st.cache_resource
def get_connection():
    conn = db.get_conn()
    db.init_db(conn)
    return conn


def jours_restants(date_peremption, perimable=True):
    if not perimable or date_peremption is None:
        return None
    if isinstance(date_peremption, str):
        date_peremption = date.fromisoformat(date_peremption)
    return (date_peremption - date.today()).days


def badge_priorite(jours):
    """Rouge ≤2, orange 3-7, vert >7."""
    if jours < 0:
        return "🔴 Périmé", "danger"
    if jours <= 2:
        return f"🔴 {jours} j", "danger"
    if jours <= 7:
        return f"🟠 {jours} j", "warning"
    return f"🟢 {jours} j", "success"


# --- Page Inventaire ---
def page_inventaire():
    conn = get_connection()
    st.title("🍽️ Inventaire du frigo")
    st.subheader("Ajouter un aliment ou un article")
    with st.form("ajout_aliment", clear_on_submit=True):
        nom = st.text_input("Nom", placeholder="ex. Lait, Tomates, Papier toilette, Café")
        perimable = st.checkbox("Périmable (date de péremption)", value=True, help="Décocher pour articles non périssables (papier toilette, café, etc.)")
        date_peremption = None
        if perimable:
            date_peremption = st.date_input("Date de péremption", value=date.today())
        quantite = st.text_input("Quantité (optionnel)", placeholder="ex. 1 L, 2 rouleaux")
        if st.form_submit_button("Ajouter"):
            if nom and nom.strip():
                db.add_aliment(conn, nom.strip(), date_peremption, quantite or None, perimable=perimable)
                st.success(f"« {nom.strip()} » ajouté.")
                st.rerun()
            else:
                st.error("Indiquez un nom.")

    st.subheader("À consommer en priorité")
    aliments = db.list_aliments(conn)
    priorite = [a for a in aliments if a.get("perimable", 1) and jours_restants(a["date_peremption"], a.get("perimable", 1)) is not None and jours_restants(a["date_peremption"], a.get("perimable", 1)) <= 5]
    if priorite:
        for a in priorite:
            j = jours_restants(a["date_peremption"], a.get("perimable", 1))
            label, _ = badge_priorite(j)
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.write(f"**{a['nom']}**" + (f" — {a['quantite']}" if a.get("quantite") else ""))
            with col2:
                st.caption(label)
            with col3:
                if st.button("Supprimer", key=f"del_prior_{a['id']}"):
                    db.delete_aliment(conn, a["id"])
                    st.rerun()
    else:
        st.caption("Aucun aliment à consommer dans les 5 prochains jours.")

    st.subheader("Tous les aliments")
    if not aliments:
        st.info("Aucun aliment dans l'inventaire. Ajoutez-en un ci-dessus.")
        return
    for a in aliments:
        perimable = a.get("perimable", 1)
        j = jours_restants(a["date_peremption"], perimable)
        if j is not None:
            label, _ = badge_priorite(j)
        else:
            label = "🟢 Non périssable"
        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
        with col1:
            st.write(f"**{a['nom']}**" + (f" — {a['quantite']}" if a.get("quantite") else ""))
        with col2:
            st.caption(a["date_peremption"] if perimable else "Non périssable")
        with col3:
            st.caption(label)
        with col4:
            if st.button("Supprimer", key=f"del_{a['id']}"):
                db.delete_aliment(conn, a["id"])
                st.rerun()


# --- Page Mes plats ---
def page_plats():
    conn = get_connection()
    st.title("📋 Mes plats (menu)")
    plats = db.list_plats(conn)

    st.subheader("Ajouter un plat")
    with st.form("ajout_plat", clear_on_submit=True):
        nom_plat = st.text_input("Nom du plat", placeholder="ex. Salade César")
        if st.form_submit_button("Créer le plat"):
            if nom_plat and nom_plat.strip():
                plat_id = db.add_plat(conn, nom_plat.strip())
                st.success(f"Plat « {nom_plat.strip()} » créé. Vous pouvez ajouter des ingrédients ci-dessous.")
                st.session_state["edit_plat_id"] = plat_id
                st.rerun()
            else:
                st.error("Indiquez un nom de plat.")

    st.subheader("Liste des plats")
    if not plats:
        st.info("Aucun plat. Créez-en un ci-dessus.")
        return
    for p in plats:
        with st.expander(f"**{p['nom']}**", expanded=(st.session_state.get("edit_plat_id") == p["id"])):
            ing_list = db.list_ingredients_for_plat(conn, p["id"])
            if ing_list:
                parts = []
                for i in ing_list:
                    s = i["nom"]
                    if i.get("quantite_requise"):
                        s += f" ({i['quantite_requise']})"
                    parts.append(s)
                st.caption("Ingrédients : " + ", ".join(parts))
            else:
                st.caption("Aucun ingrédient.")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Modifier les ingrédients", key=f"edit_{p['id']}"):
                    st.session_state["edit_plat_id"] = p["id"]
                    st.rerun()
            with col2:
                if st.button("Supprimer le plat", key=f"del_plat_{p['id']}"):
                    db.delete_plat(conn, p["id"])
                    if st.session_state.get("edit_plat_id") == p["id"]:
                        del st.session_state["edit_plat_id"]
                    st.rerun()

            if st.session_state.get("edit_plat_id") == p["id"]:
                st.markdown("---")
                st.caption("Modifier les ingrédients (un par ligne : « nom » ou « nom, quantité »)")
                parts_cur = []
                for i in ing_list:
                    s = i["nom"]
                    if i.get("quantite_requise"):
                        s += f", {i['quantite_requise']}"
                    parts_cur.append(s)
                current = "\n".join(parts_cur)
                new_ing = st.text_area("Ingrédients", value=current, key=f"ing_area_{p['id']}", height=120)
                if st.button("Enregistrer les ingrédients", key=f"save_ing_{p['id']}"):
                    lines = [line.strip() for line in new_ing.splitlines() if line.strip()]
                    ingredients = []
                    for line in lines:
                        if "," in line:
                            nom, qty = line.split(",", 1)
                            ingredients.append({"nom": nom.strip(), "quantite_requise": qty.strip()})
                        else:
                            ingredients.append({"nom": line.strip(), "quantite_requise": ""})
                    db.set_ingredients_for_plat(conn, p["id"], ingredients)
                    st.success("Ingrédients enregistrés.")
                    st.rerun()


# --- Page Vérification des ingrédients ---
def page_verification():
    conn = get_connection()
    st.title("✅ Vérification des ingrédients")
    plats = db.list_plats(conn)
    if not plats:
        st.info("Aucun plat. Créez des plats dans l'onglet « Mes plats ».")
        return
    plat_choisi = st.selectbox(
        "Choisir un plat (ou tout afficher)",
        ["Tous les plats"] + [p["nom"] for p in plats],
    )
    to_show = plats if plat_choisi == "Tous les plats" else [p for p in plats if p["nom"] == plat_choisi]
    for p in to_show:
        st.subheader(p["nom"])
        ingredients = db.list_ingredients_for_plat(conn, p["id"])
        if not ingredients:
            st.caption("Aucun ingrédient défini.")
            continue
        ok, manquant, bientot = 0, 0, 0
        for ing in ingredients:
            match = db.find_matching_aliments(conn, ing["nom"])
            qty = ing.get("quantite_requise") or ""
            if not match:
                st.markdown(f"- ❌ **{ing['nom']}**" + (f" ({qty})" if qty else "") + " — *manquant*")
                manquant += 1
            else:
                # Préférer un aliment non périssable ou le plus frais
                best = min(match, key=lambda x: (x["jours_restants"] if x.get("jours_restants") is not None else 999999))
                j = best["jours_restants"]
                if j is None:
                    st.markdown(f"- ✅ **{ing['nom']}**" + (f" ({qty})" if qty else "") + " — *disponible (non périssable)*")
                    ok += 1
                elif j < 0:
                    st.markdown(f"- ⚠️ **{ing['nom']}**" + (f" ({qty})" if qty else "") + f" — *périmé (inventaire)*")
                    bientot += 1
                elif j <= 2:
                    st.markdown(f"- 🟠 **{ing['nom']}**" + (f" ({qty})" if qty else "") + f" — *disponible, à consommer sous {j} j*")
                    ok += 1
                    bientot += 1
                else:
                    st.markdown(f"- ✅ **{ing['nom']}**" + (f" ({qty})" if qty else "") + " — *disponible*")
                    ok += 1
        st.caption(f"Résumé : {ok} disponible(s), {manquant} manquant(s), {bientot} à consommer bientôt / périmé.")
        st.markdown("---")


# --- Page Liste de courses ---
def page_liste_courses():
    conn = get_connection()
    st.title("🛒 Liste de courses")
    st.caption("Ingrédients manquants pour vos plats (à acheter). Les quantités indiquées viennent des recettes.")
    manquants = db.get_ingredients_manquants(conn)
    if not manquants:
        st.success("Rien à acheter : tous les ingrédients de vos plats sont dans l’inventaire (ou encore utilisables).")
        return
    for m in manquants:
        nom = m["nom"]
        plats = m.get("plats", [])
        quantites = m.get("quantites", [])
        details = []
        if quantites:
            details.append(", ".join(quantites))
        if plats:
            details.append("pour : " + ", ".join(plats))
        st.markdown(f"- **{nom}**" + (" — " + " | ".join(details) if details else ""))


# --- Navigation ---
def main():
    st.set_page_config(page_title="Inventaire frigo", page_icon="🍽️", layout="wide")
    if not check_password():
        return
    st.sidebar.title("🍽️ Inventaire frigo")
    if get_configured_password():
        if st.sidebar.button("Déconnexion"):
            del st.session_state["authenticated"]
            st.rerun()
    page = st.sidebar.radio(
        "Navigation",
        ["Inventaire", "Mes plats", "Vérification des ingrédients", "Liste de courses"],
        label_visibility="collapsed",
    )
    if page == "Inventaire":
        page_inventaire()
    elif page == "Mes plats":
        page_plats()
    elif page == "Vérification des ingrédients":
        page_verification()
    else:
        page_liste_courses()


if __name__ == "__main__":
    main()
