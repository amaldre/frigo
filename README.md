# Inventaire frigo – Application Streamlit

Application Streamlit pour gérer l'inventaire du frigo (aliments et dates de péremption), visualiser les priorités et gérer un menu personnel avec vérification des ingrédients par rapport au stock.

## Fonctionnalités

- **Inventaire** : ajouter des aliments avec date de péremption et quantité optionnelle, visualiser la liste triée par priorité (à consommer en premier), indicateurs couleur (rouge / orange / vert), suppression.
- **Mes plats** : créer des plats, associer une liste d'ingrédients (nom + quantité optionnelle), modifier ou supprimer plats et ingrédients.
- **Vérification des ingrédients** : pour chaque plat, vérification automatique des ingrédients par rapport à l'inventaire (disponible / manquant / bientôt périmé).

## Installation

```bash
pip install -r requirements.txt
```

## Lancement en local

```bash
streamlit run app.py
```

L'application s'ouvre dans le navigateur (par défaut http://localhost:8501).

## Protection par mot de passe (optionnelle)

Pour restreindre l'accès à l'application (utile en déploiement) :

- **En local** : définir la variable d'environnement `INVENTAIRE_PASSWORD` avec le mot de passe souhaité.
- **Sur Streamlit Community Cloud** : dans les paramètres de l'app (Settings → Secrets), ajouter :

  ```toml
  password = "votre_mot_de_passe"
  ```

Si aucun mot de passe n'est configuré, l'app reste accessible sans authentification. Une fois connecté, un bouton **Déconnexion** apparaît dans la barre latérale.

## Déploiement (Streamlit Community Cloud)

1. Pousser le projet sur un dépôt Git (GitHub, GitLab, etc.).
2. Sur [share.streamlit.io](https://share.streamlit.io), créer une nouvelle app, renseigner le dépôt et le fichier principal : `app.py`.
3. Pour protéger l'accès : ajouter le secret `password` (voir ci-dessus).
4. La base SQLite (`inventaire.db`) est créée dans le conteneur ; pour une persistance entre redéploiements, prévoir un volume ou une base externe (Supabase, PostgreSQL, etc.).

## Structure du projet

- `app.py` : point d'entrée Streamlit (sidebar, pages Inventaire / Mes plats / Vérification).
- `database.py` : connexion SQLite, création des tables, CRUD aliments / plats / ingrédients.
- `requirements.txt` : dépendances Python.
- `inventaire.db` : base SQLite (créée automatiquement au premier lancement).
