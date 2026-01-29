"""
BarTracker - Application Flask principale
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from models import db, Personne, Boisson, Consommation, Presence
from datetime import datetime, timedelta
from sqlalchemy import func, distinct
import uuid
from collections import defaultdict

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bartracker.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
CORS(app)

db.init_app(app)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_session_date(dt=None):
    """
    Retourne la date de session pour un datetime donné.

    Une journée va de midi à midi :
    - 2026-01-28 01:00 → session du 2026-01-27 (après minuit = encore la soirée de la veille)
    - 2026-01-28 13:00 → session du 2026-01-28 (après midi = nouvelle journée)

    On soustrait 12h pour que minuit-midi reste sur la date de la veille.
    """
    if dt is None:
        dt = datetime.utcnow()
    shifted = dt - timedelta(hours=12)
    return shifted.date()


def get_or_create_session_id():
    """
    Retourne le session_id actuel ou en crée un nouveau.

    Une nouvelle session est créée si :
    - Aucune présence n'existe en BDD
    - La date de session actuelle est différente de celle de la dernière présence
      (journée = midi à midi, affectée à la date avant minuit)
    """
    derniere = Presence.query.order_by(Presence.date_arrivee.desc()).first()

    if not derniere:
        return str(uuid.uuid4())

    # Comparer les dates de session (midi à midi)
    session_date_derniere = get_session_date(derniere.date_arrivee)
    session_date_now = get_session_date()

    if session_date_now != session_date_derniere:
        return str(uuid.uuid4())

    return derniere.session_id


def get_current_session_id():
    """Récupère le session_id actuel sans en créer un nouveau."""
    derniere = Presence.query.order_by(Presence.date_arrivee.desc()).first()
    if derniere:
        session_date_derniere = get_session_date(derniere.date_arrivee)
        session_date_now = get_session_date()
        if session_date_now == session_date_derniere:
            return derniere.session_id
    return None


# =============================================================================
# ROUTES - Pages
# =============================================================================

@app.route('/')
def index():
    """Affiche la page d'accueil (Vue SPA)."""
    return render_template('index.html')


# =============================================================================
# ROUTES - Présences
# =============================================================================

@app.route('/api/presence/actuelles', methods=['GET'])
def get_presences_actuelles():
    """Récupère la liste des personnes présentes dans la session actuelle."""
    session_id = get_current_session_id()

    if not session_id:
        return jsonify([])

    presences = Presence.query.filter_by(
        session_id=session_id,
        date_depart=None
    ).all()

    return jsonify([p.to_dict() for p in presences])


@app.route('/api/presence/arrivee', methods=['POST'])
def marquer_present():
    """Marque une personne comme présente."""
    data = request.get_json()

    if not data or 'id_personne' not in data:
        return jsonify({'success': False, 'error': 'id_personne requis'}), 400

    id_personne = data['id_personne']

    # Vérifier que la personne existe
    personne = Personne.query.get(id_personne)
    if not personne:
        return jsonify({'success': False, 'error': 'Personne non trouvée'}), 404

    # Récupérer ou créer le session_id
    session_id = get_or_create_session_id()

    # Vérifier que la personne n'est pas déjà présente
    presence_existante = Presence.query.filter_by(
        id_personne=id_personne,
        session_id=session_id,
        date_depart=None
    ).first()

    if presence_existante:
        return jsonify({'success': False, 'error': 'Personne déjà présente'}), 400

    # Créer la présence
    nouvelle_presence = Presence(
        id_personne=id_personne,
        session_id=session_id
    )
    db.session.add(nouvelle_presence)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'{personne.prenom} est arrivé',
        'session_id': session_id
    }), 201


@app.route('/api/presence/<int:id_personne>', methods=['DELETE'])
def retirer_present(id_personne):
    """Retire une personne des présents et supprime ses consommations de la session."""
    personne = Personne.query.get(id_personne)
    if not personne:
        return jsonify({'success': False, 'error': 'Personne non trouvée'}), 404

    session_id = get_current_session_id()
    if not session_id:
        return jsonify({'success': False, 'error': 'Aucune session active'}), 400

    # Supprimer les présences de cette personne dans la session
    nb_presences = Presence.query.filter_by(
        id_personne=id_personne,
        session_id=session_id
    ).delete()

    if nb_presences == 0:
        return jsonify({'success': False, 'error': 'Personne non présente'}), 400

    # Récupérer les dates de la session pour filtrer les consommations
    premiere_presence = Presence.query.filter_by(session_id=session_id).order_by(
        Presence.date_arrivee.asc()
    ).first()

    nb_consos = 0
    if premiere_presence:
        debut_session = premiere_presence.date_arrivee
        # Supprimer les consommations où cette personne est buveur dans cette session
        nb_consos = Consommation.query.filter(
            Consommation.id_buveur == id_personne,
            Consommation.timestamp >= debut_session
        ).delete()

    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'{personne.prenom} a été retiré(e)',
        'nb_consos_supprimees': nb_consos
    })


# =============================================================================
# ROUTES - Personnes
# =============================================================================

@app.route('/api/personnes', methods=['GET'])
def get_personnes():
    """Récupère la liste de toutes les personnes."""
    personnes = Personne.query.order_by(Personne.prenom).all()
    return jsonify([p.to_dict() for p in personnes])


@app.route('/api/personnes', methods=['POST'])
def create_personne():
    """Crée une nouvelle personne."""
    data = request.get_json()

    if not data or not data.get('prenom', '').strip():
        return jsonify({'success': False, 'error': 'Prénom requis'}), 400

    prenom = data['prenom'].strip()

    # Vérifier l'unicité
    existante = Personne.query.filter_by(prenom=prenom).first()
    if existante:
        return jsonify({'success': False, 'error': 'Prénom déjà existant'}), 400

    nouvelle_personne = Personne(prenom=prenom)
    db.session.add(nouvelle_personne)
    db.session.commit()

    return jsonify(nouvelle_personne.to_dict()), 201


# =============================================================================
# ROUTES - Boissons
# =============================================================================

@app.route('/api/boissons', methods=['GET'])
def get_boissons():
    """Récupère la liste des boissons, optionnellement filtrée par type."""
    type_filter = request.args.get('type')

    query = Boisson.query

    if type_filter:
        query = query.filter_by(type=type_filter)

    boissons = query.order_by(Boisson.id).all()
    return jsonify([b.to_dict() for b in boissons])


@app.route('/api/boissons', methods=['POST'])
def create_boisson():
    """Crée une nouvelle boisson."""
    data = request.get_json()

    if not data or not data.get('nom', '').strip():
        return jsonify({'success': False, 'error': 'Nom requis'}), 400

    nom = data['nom'].strip()
    type_boisson = data.get('type', 'drink')
    prix = data.get('prix', 0)

    if type_boisson not in ['drink', 'metre']:
        return jsonify({'success': False, 'error': 'Type doit être drink ou metre'}), 400

    if prix < 0:
        return jsonify({'success': False, 'error': 'Prix doit être positif'}), 400

    # Vérifier l'unicité
    existante = Boisson.query.filter_by(nom=nom).first()
    if existante:
        return jsonify({'success': False, 'error': 'Boisson déjà existante'}), 400

    nouvelle_boisson = Boisson(nom=nom, type=type_boisson, prix=prix)
    db.session.add(nouvelle_boisson)
    db.session.commit()

    return jsonify(nouvelle_boisson.to_dict()), 201


# =============================================================================
# ROUTES - Consommations
# =============================================================================

@app.route('/api/consommation', methods=['POST'])
def create_consommation():
    """Crée une ou plusieurs consommations."""
    data = request.get_json()

    if not data:
        return jsonify({'success': False, 'error': 'Données requises'}), 400

    consommations_data = data.get('consommations', [])
    id_payeur = data.get('id_payeur')
    est_metre = data.get('est_metre', False)

    # Validations
    if not consommations_data:
        return jsonify({'success': False, 'error': 'Au moins une consommation requise'}), 400

    if not id_payeur:
        return jsonify({'success': False, 'error': 'id_payeur requis'}), 400

    # Vérifier que le payeur existe
    payeur = Personne.query.get(id_payeur)
    if not payeur:
        return jsonify({'success': False, 'error': 'Payeur non trouvé'}), 404

    # Récupérer les présents actuels
    session_id = get_current_session_id()
    presents_ids = []
    if session_id:
        presences = Presence.query.filter_by(session_id=session_id, date_depart=None).all()
        presents_ids = [p.id_personne for p in presences]

    # Validations spécifiques mètre
    if est_metre:
        if len(consommations_data) != 1:
            return jsonify({'success': False, 'error': 'Un mètre = une seule ligne'}), 400
        if consommations_data[0].get('id_buveur') is not None:
            return jsonify({'success': False, 'error': 'id_buveur doit être null pour un mètre'}), 400
    else:
        # Validations pour drinks normaux
        for conso in consommations_data:
            id_buveur = conso.get('id_buveur')
            if id_buveur is None:
                return jsonify({'success': False, 'error': 'id_buveur requis pour les drinks'}), 400
            if id_buveur not in presents_ids:
                return jsonify({'success': False, 'error': f'id_buveur {id_buveur} n\'est pas présent'}), 400

    # Vérifier que toutes les boissons existent
    for conso in consommations_data:
        id_boisson = conso.get('id_boisson')
        if not id_boisson:
            return jsonify({'success': False, 'error': 'id_boisson requis'}), 400
        boisson = Boisson.query.get(id_boisson)
        if not boisson:
            return jsonify({'success': False, 'error': f'Boisson {id_boisson} non trouvée'}), 404

    # Générer le commande_id
    commande_id = str(uuid.uuid4())

    # Créer les consommations
    for conso in consommations_data:
        nouvelle_conso = Consommation(
            id_buveur=conso.get('id_buveur'),
            id_boisson=conso['id_boisson'],
            id_payeur=id_payeur,
            est_metre=est_metre,
            quantite=1,
            commande_id=commande_id
        )
        db.session.add(nouvelle_conso)

    db.session.commit()

    return jsonify({
        'success': True,
        'commande_id': commande_id,
        'nb_lignes': len(consommations_data)
    }), 201


@app.route('/api/consommations', methods=['GET'])
def get_consommations():
    """Récupère l'historique des consommations groupées par commande."""
    session_id_param = request.args.get('session_id')

    if session_id_param:
        session_id = session_id_param
    else:
        session_id = get_current_session_id()

    if not session_id:
        return jsonify([])

    # Récupérer les dates de la session
    premiere_presence = Presence.query.filter_by(session_id=session_id).order_by(Presence.date_arrivee.asc()).first()

    if not premiere_presence:
        return jsonify([])

    debut_session = premiere_presence.date_arrivee

    # Récupérer les consommations depuis le début de la session
    consommations = Consommation.query.filter(
        Consommation.timestamp >= debut_session
    ).order_by(Consommation.timestamp.desc()).all()

    # Grouper par commande_id
    commandes_dict = defaultdict(list)
    for conso in consommations:
        commandes_dict[conso.commande_id].append(conso)

    # Construire la réponse
    result = []
    for commande_id, lignes in commandes_dict.items():
        # Prendre le timestamp de la première ligne
        timestamp = lignes[0].timestamp
        est_metre = lignes[0].est_metre

        commande = {
            'commande_id': commande_id,
            'timestamp': timestamp.isoformat() if timestamp else None,
            'est_metre': est_metre,
            'lignes': [{
                'id': ligne.id,
                'buveur': ligne.buveur.prenom if ligne.buveur else None,
                'boisson': ligne.boisson.nom if ligne.boisson else None,
                'payeur': ligne.payeur.prenom if ligne.payeur else None,
                'id_buveur': ligne.id_buveur,
                'id_boisson': ligne.id_boisson,
                'id_payeur': ligne.id_payeur
            } for ligne in lignes]
        }
        result.append(commande)

    # Trier par timestamp décroissant
    result.sort(key=lambda x: x['timestamp'] or '', reverse=True)

    return jsonify(result)


@app.route('/api/consommation/<int:id>', methods=['PATCH'])
def update_consommation(id):
    """Modifie une consommation existante."""
    conso = Consommation.query.get(id)

    if not conso:
        return jsonify({'success': False, 'error': 'Consommation non trouvée'}), 404

    data = request.get_json()

    if not data:
        return jsonify({'success': False, 'error': 'Données requises'}), 400

    # Récupérer les présents actuels pour validation
    session_id = get_current_session_id()
    presents_ids = []
    if session_id:
        presences = Presence.query.filter_by(session_id=session_id, date_depart=None).all()
        presents_ids = [p.id_personne for p in presences]

    # Mettre à jour id_buveur
    if 'id_buveur' in data:
        id_buveur = data['id_buveur']
        if id_buveur is not None:
            if id_buveur not in presents_ids:
                return jsonify({'success': False, 'error': f'id_buveur {id_buveur} n\'est pas présent'}), 400
            personne = Personne.query.get(id_buveur)
            if not personne:
                return jsonify({'success': False, 'error': 'Buveur non trouvé'}), 404
        conso.id_buveur = id_buveur

    # Mettre à jour id_boisson
    if 'id_boisson' in data:
        id_boisson = data['id_boisson']
        boisson = Boisson.query.get(id_boisson)
        if not boisson:
            return jsonify({'success': False, 'error': 'Boisson non trouvée'}), 404
        conso.id_boisson = id_boisson

    # Mettre à jour id_payeur (pour toute la commande)
    if 'id_payeur' in data:
        id_payeur = data['id_payeur']
        payeur = Personne.query.get(id_payeur)
        if not payeur:
            return jsonify({'success': False, 'error': 'Payeur non trouvé'}), 404

        # Mettre à jour TOUTES les lignes de la même commande
        Consommation.query.filter_by(commande_id=conso.commande_id).update({'id_payeur': id_payeur})

    db.session.commit()

    return jsonify({'success': True})


@app.route('/api/consommation/derniere', methods=['DELETE'])
def delete_derniere_consommation():
    """Supprime la dernière commande complète."""
    # Récupérer la dernière consommation
    derniere = Consommation.query.order_by(Consommation.timestamp.desc()).first()

    if not derniere:
        return jsonify({'success': False, 'error': 'Aucune commande à supprimer'}), 404

    commande_id = derniere.commande_id

    # Supprimer toutes les lignes avec ce commande_id
    nb_supprimees = Consommation.query.filter_by(commande_id=commande_id).delete()

    db.session.commit()

    return jsonify({
        'success': True,
        'commande_id': commande_id,
        'nb_supprimees': nb_supprimees
    })


# =============================================================================
# ROUTES - Statistiques
# =============================================================================

def calculate_streak(id_personne):
    """
    Calcule le streak (nombre de semaines consécutives avec au moins une présence).

    On part de la semaine actuelle et on remonte semaine par semaine.
    Si la personne était présente au moins 1 fois dans la semaine, le streak continue.
    Sinon, on s'arrête.
    """
    today = datetime.utcnow().date()
    # Lundi de la semaine courante
    current_monday = today - timedelta(days=today.weekday())
    streak = 0

    while True:
        week_start = datetime.combine(current_monday, datetime.min.time())
        week_end = datetime.combine(current_monday + timedelta(days=7), datetime.min.time())

        presence = Presence.query.filter(
            Presence.id_personne == id_personne,
            Presence.date_arrivee >= week_start,
            Presence.date_arrivee < week_end
        ).first()

        if presence:
            streak += 1
            current_monday -= timedelta(days=7)
        else:
            break

    return streak


@app.route('/api/stats/all', methods=['GET'])
def get_stats_all():
    """Récupère les statistiques de toutes les personnes."""
    personnes = Personne.query.order_by(Personne.prenom).all()
    result = []

    for p in personnes:
        # Nombre de présences (sessions distinctes)
        nb_presences = db.session.query(
            func.count(distinct(Presence.session_id))
        ).filter(Presence.id_personne == p.id).scalar() or 0

        # Nombre de verres bus (consommations non-mètre)
        nb_verres = db.session.query(
            func.count(Consommation.id)
        ).filter(
            Consommation.id_buveur == p.id,
            Consommation.est_metre == False
        ).scalar() or 0

        # Top 5 boissons (non-mètre)
        top_boissons_raw = db.session.query(
            Boisson.nom,
            func.count(Consommation.id).label('count')
        ).join(
            Consommation, Consommation.id_boisson == Boisson.id
        ).filter(
            Consommation.id_buveur == p.id,
            Consommation.est_metre == False
        ).group_by(Boisson.nom).order_by(
            func.count(Consommation.id).desc()
        ).limit(5).all()

        top_boissons = [{'nom': row[0], 'count': row[1]} for row in top_boissons_raw]

        # Verres reçus (payés par quelqu'un d'autre)
        verres_recus = db.session.query(
            func.count(Consommation.id)
        ).filter(
            Consommation.id_buveur == p.id,
            Consommation.id_payeur != p.id,
            Consommation.est_metre == False
        ).scalar() or 0

        # Verres offerts (payés pour quelqu'un d'autre)
        verres_offerts = db.session.query(
            func.count(Consommation.id)
        ).filter(
            Consommation.id_payeur == p.id,
            Consommation.id_buveur != p.id,
            Consommation.est_metre == False
        ).scalar() or 0

        # Mètres payés
        metres_payes = db.session.query(
            func.count(Consommation.id)
        ).filter(
            Consommation.id_payeur == p.id,
            Consommation.est_metre == True
        ).scalar() or 0

        # Dernière venue
        derniere_presence = Presence.query.filter_by(
            id_personne=p.id
        ).order_by(Presence.date_arrivee.desc()).first()

        derniere_venue = derniere_presence.date_arrivee.isoformat() if derniere_presence else None

        # Streak
        streak = calculate_streak(p.id) if nb_presences > 0 else 0

        result.append({
            'id': p.id,
            'prenom': p.prenom,
            'nb_presences': nb_presences,
            'nb_verres': nb_verres,
            'top_boissons': top_boissons,
            'verres_recus': verres_recus,
            'verres_offerts': verres_offerts,
            'metres_payes': metres_payes,
            'derniere_venue': derniere_venue,
            'streak': streak
        })

    # Trier par nb_presences décroissant, puis par prénom alphabétique
    result.sort(key=lambda x: (-x['nb_presences'], x['prenom'].lower()))

    return jsonify(result)


# =============================================================================
# MAIN
# =============================================================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
