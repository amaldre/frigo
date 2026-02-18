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
- **Sur Streamlit Community Cloud** : voir la section ci-dessous « Ajouter le mot de passe sur l'app déployée ».

Si aucun mot de passe n'est configuré, l'app reste accessible sans authentification. Une fois connecté, un bouton **Déconnexion** apparaît dans la barre latérale.

### Ajouter le mot de passe sur l'app déployée (Streamlit Cloud)

1. Allez sur **[share.streamlit.io](https://share.streamlit.io)** et connectez-vous.
2. Cliquez sur **votre application** (celle de l'inventaire frigo) dans la liste.
3. En haut à droite, cliquez sur le menu **⋮** (trois points) puis sur **Settings** (Paramètres).
4. Dans le menu de gauche, cliquez sur **Secrets**.
5. Dans la zone de texte, collez exactement ceci (en remplaçant `VotreMotDePasse` par le mot de passe que vous voulez) :

   ```toml
   password = "VotreMotDePasse"
   ```

6. Cliquez sur **Save** (Enregistrer).
7. L'app va se redéployer. À la prochaine visite, une page demandera le mot de passe avant d'accéder à l'inventaire.

**Exemple** : si votre mot de passe est `Frigo2025`, vous devez écrire :

```toml
password = "Frigo2025"
```

Les secrets ne sont **pas** dans votre code ni dans GitHub : ils restent sur les serveurs Streamlit et ne sont visibles que par vous.

## Déploiement (Streamlit Community Cloud)

1. Pousser le projet sur un dépôt Git (GitHub, GitLab, etc.).
2. Sur [share.streamlit.io](https://share.streamlit.io), créer une nouvelle app, renseigner le dépôt et le fichier principal : `app.py`.
3. Pour protéger l'accès : ajouter le secret `password` (voir « Ajouter le mot de passe sur l'app déployée » ci-dessus).
4. Les données sont stockées dans des fichiers CSV (dossier `data/`). Sur Streamlit Cloud, ce dossier est recréé à chaque déploiement : les données ne sont pas persistantes sauf si vous configurez un volume.

## Structure du projet
- `app.py` : point d'entrée Streamlit (sidebar, pages Inventaire / Mes plats / Vérification / Liste de courses).
- `database.py` : stockage CSV (aliments, plats, ingrédients) — compatible déploiement Streamlit Cloud.
- `data/` : fichiers `aliments.csv`, `plats.csv`, `ingredients.csv` (créés automatiquement au premier lancement).
- `requirements.txt` : dépendances Python.
