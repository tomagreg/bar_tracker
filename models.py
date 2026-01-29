from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Personne(db.Model):
    __tablename__ = 'personnes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    prenom = db.Column(db.Text, unique=True, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'prenom': self.prenom
        }


class Boisson(db.Model):
    __tablename__ = 'boissons'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nom = db.Column(db.Text, unique=True, nullable=False)
    type = db.Column(db.Text, nullable=False)  # 'drink' | 'metre'
    categorie = db.Column(db.Text, nullable=True)  # 'biere', 'cocktail', 'cocktail_signature', 'shot', etc.
    prix = db.Column(db.Float)

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'type': self.type,
            'categorie': self.categorie,
            'prix': self.prix
        }


class Consommation(db.Model):
    __tablename__ = 'consommations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    id_buveur = db.Column(db.Integer, db.ForeignKey('personnes.id'), nullable=True)  # NULL pour les mètres
    id_boisson = db.Column(db.Integer, db.ForeignKey('boissons.id'), nullable=False)
    id_payeur = db.Column(db.Integer, db.ForeignKey('personnes.id'), nullable=False)
    est_metre = db.Column(db.Boolean, default=False)
    quantite = db.Column(db.Integer, default=1)
    commande_id = db.Column(db.Text, nullable=False)

    # Relations
    buveur = db.relationship('Personne', foreign_keys=[id_buveur], backref='consommations_bues')
    boisson = db.relationship('Boisson', backref='consommations')
    payeur = db.relationship('Personne', foreign_keys=[id_payeur], backref='consommations_payees')

    __table_args__ = (
        db.Index('idx_commande_id', 'commande_id'),
        db.Index('idx_timestamp', 'timestamp'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'id_buveur': self.id_buveur,
            'buveur': self.buveur.prenom if self.buveur else None,
            'id_boisson': self.id_boisson,
            'boisson': self.boisson.nom if self.boisson else None,
            'id_payeur': self.id_payeur,
            'payeur': self.payeur.prenom if self.payeur else None,
            'est_metre': self.est_metre,
            'quantite': self.quantite,
            'commande_id': self.commande_id
        }


class Presence(db.Model):
    __tablename__ = 'presences'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_personne = db.Column(db.Integer, db.ForeignKey('personnes.id'), nullable=False)
    date_arrivee = db.Column(db.DateTime, default=datetime.utcnow)
    date_depart = db.Column(db.DateTime, nullable=True)  # NULL = encore présent
    session_id = db.Column(db.Text, nullable=False)

    # Relation
    personne = db.relationship('Personne', backref='presences')

    __table_args__ = (
        db.Index('idx_session_id', 'session_id'),
        db.Index('idx_date_arrivee', 'date_arrivee'),
    )

    def to_dict(self):
        return {
            'id': self.personne.id,  # On retourne l'id de la personne, pas de la présence
            'prenom': self.personne.prenom,
            'heure_arrivee': self.date_arrivee.isoformat() if self.date_arrivee else None
        }
