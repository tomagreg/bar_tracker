# BarTracker

Application web mobile-first pour tracker les consommations lors de soirees au bar entre amis.

## Fonctionnalites

- **Gestion des presences** : Marquer qui est present ce soir
- **DRINK** : Enregistrer des consommations individuelles de boissons
- **SHOTS** : Enregistrer des metres de shots (10 shots)
- **Logs** : Consulter et modifier l'historique des commandes
- **Edition** : Modifier les buveurs, boissons et payeurs
- **Annulation** : Supprimer la derniere commande

## Stack technique

- **Backend** : Flask + SQLAlchemy + SQLite
- **Frontend** : Vue 3 + Bootstrap 5

## Installation

1. Cloner le repo :
```bash
git clone <url-du-repo>
cd BarTracker
```

2. Creer un environnement virtuel :
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. Installer les dependances :
```bash
pip install -r requirements.txt
```

4. Initialiser la base de donnees :
```bash
python init_db.py
```

5. Lancer l'application :
```bash
python app.py
```

6. Ouvrir http://localhost:5000 dans un navigateur

## Utilisation

### Page d'accueil

1. **Ajouter quelqu'un** : Cliquer sur le bouton pour marquer une personne comme presente
2. **DRINK** : Enregistrer des boissons pour une ou plusieurs personnes
   - Selectionner les buveurs
   - Choisir la boisson pour chaque personne (ou "Pareil pour tous")
   - Selectionner le payeur
3. **SHOTS** : Enregistrer un metre de shots
   - Choisir le type (classique ou rhum arrange)
   - Selectionner le payeur

### Page Logs

- Voir l'historique de toutes les commandes de la soiree
- Cliquer sur l'icone crayon pour modifier une commande
- Cliquer sur "Annuler derniere commande" pour supprimer

## Personnalisation

### Modifier les personnes initiales

Editer le fichier `init_db.py` et modifier la liste `personnes` :

```python
personnes = [
    'Prenom1',
    'Prenom2',
    'Prenom3',
    # ...
]
```

### Modifier les boissons

Editer le fichier `init_db.py` et modifier la liste `boissons` :

```python
boissons = [
    ('Nom boisson', 'drink', 3.50),  # type 'drink' pour boissons normales
    ('Metre special', 'metre', 25.00),  # type 'metre' pour metres de shots
]
```

Puis relancer `python init_db.py` pour reinitialiser la base de donnees.

## Architecture

```
bartracker/
|-- app.py              # Application Flask principale et routes API
|-- models.py           # Modeles SQLAlchemy (4 tables)
|-- init_db.py          # Script d'initialisation de la BDD
|-- requirements.txt    # Dependances Python
|-- bartracker.db       # Base de donnees SQLite (genere)
|
|-- static/
|   |-- css/
|   |   |-- custom.css  # Styles CSS personnalises
|   |-- js/
|       |-- app.js      # Application Vue.js
|
|-- templates/
    |-- index.html      # Template HTML (SPA Vue + Bootstrap)
```

## API Routes

| Methode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/personnes` | Liste des personnes |
| POST | `/api/personnes` | Creer une personne |
| GET | `/api/boissons` | Liste des boissons (filtre par type) |
| GET | `/api/presence/actuelles` | Personnes presentes ce soir |
| POST | `/api/presence/arrivee` | Marquer une personne presente |
| GET | `/api/consommations` | Historique des commandes |
| POST | `/api/consommation` | Creer une commande |
| PATCH | `/api/consommation/<id>` | Modifier une consommation |
| DELETE | `/api/consommation/derniere` | Supprimer derniere commande |

## Sessions

Une nouvelle session (soiree) est automatiquement creee si :
- Aucune presence n'existe en BDD
- La derniere presence date de plus de 6 heures

## License

MIT
