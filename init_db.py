"""
Script d'initialisation de la base de donnees BarTracker.
Cree les tables et insere les donnees initiales.
"""

from app import app
from models import db, Personne, Boisson


def init_database():
    """Initialise la base de donnees avec les donnees par defaut."""
    with app.app_context():
        # Supprimer et recreer toutes les tables
        db.drop_all()
        db.create_all()

        # Insérer les personnes
        personnes = [
            'Toma',
            'Gab',
            'Victord',
            'Saturne',
            'Harnold',
            'Elenalcool',
            'Samiiii',
            'Caro',
            'Halykse',
            'Hartur',
            'Colline',
            'Oceane',
            'Oyona',
            'Athe',
            'Linie',
            'Liza',
            'Mattis',
            'SamSam',
            'Pablito',
            'Jullie',
            'Nath',
            'Ugo'
        ]

        for prenom in personnes:
            personne = Personne(prenom=prenom)
            db.session.add(personne)

        # Insérer les boissons
        # Format: (nom, type, categorie, prix)
        boissons = [
            # === BIERES (catégorie unique, demi/pinte dans le nom) ===
            # Demi
            ('Classique (demi)', 'drink', 'biere', 3.00),
            ('Monaco (demi)', 'drink', 'biere', 4.00),
            ('IPA (demi)', 'drink', 'biere', 4.50),
            ('Chouffe (demi)', 'drink', 'biere', 4.50),
            # Pinte
            ('Classique (pinte)', 'drink', 'biere', 3.50),
            ('Monaco (pinte)', 'drink', 'biere', 4.50),
            ('IPA (pinte)', 'drink', 'biere', 6.50),
            ('Chouffe (pinte)', 'drink', 'biere', 7.00),
            ('Guinness (pinte)', 'drink', 'biere', 7.00),

            # === COCKTAILS (5€) ===
            ('Mojito', 'drink', 'cocktail', 5.00),
            ('Mojito Framboise', 'drink', 'cocktail', 5.00),
            ('Caipirinha', 'drink', 'cocktail', 5.00),
            ('Caipirinha Framboise', 'drink', 'cocktail', 5.00),
            ('Spritz Aperol', 'drink', 'cocktail', 5.00),
            ('Spritz Campari', 'drink', 'cocktail', 5.00),
            ('Cosmopolitain', 'drink', 'cocktail', 5.00),
            ('Moscow Mule', 'drink', 'cocktail', 5.00),
            ('Jamaican Mule', 'drink', 'cocktail', 5.00),
            ('London Mule', 'drink', 'cocktail', 5.00),
            ('Gin Tonic', 'drink', 'cocktail', 5.00),
            ('Vodka Redbull', 'drink', 'cocktail', 5.00),
            ('Jaeger Bomb', 'drink', 'cocktail', 6.00),
            ('Cocktail du Chef', 'drink', 'cocktail', 5.00),

            # === COCKTAILS SIGNATURES (8€) ===
            ('Medusa', 'drink', 'cocktail_signature', 8.00),
            ('Poseidon', 'drink', 'cocktail_signature', 8.00),
            ('Under Pressure', 'drink', 'cocktail_signature', 8.00),
            ('Daphne', 'drink', 'cocktail_signature', 8.00),

            # === SHOTS ===
            ('Shot Vodka Sirop', 'drink', 'shot', 2.00),
            ('Shot Rhum Arrange', 'drink', 'shot', 3.50),
            ('Shot Alcool Pur', 'drink', 'shot', 3.00),
            ('Shot Tequila', 'drink', 'shot', 4.00),

            # === METRES (type 'metre') ===
            ('Metre shots classique', 'metre', 'metre', 10.00),
            ('Metre shots rhum arrange', 'metre', 'metre', 30.00),
        ]

        for nom, type_boisson, categorie, prix in boissons:
            boisson = Boisson(nom=nom, type=type_boisson, categorie=categorie, prix=prix)
            db.session.add(boisson)

        db.session.commit()

        print("[OK] Base de donnees initialisee avec succes !")
        print(f"   - {len(personnes)} personnes creees")
        print(f"   - {len(boissons)} boissons creees")


if __name__ == '__main__':
    init_database()
