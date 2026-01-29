/**
 * BarTracker - Application Vue.js
 * Tracking de consommations pour groupe d'amis
 */

const { createApp } = Vue;

createApp({
    data() {
        return {
            // Navigation
            currentView: 'accueil', // 'accueil' | 'logs' | 'stats'

            // Données
            presents: [],
            personnes: [],
            boissons: [],
            consommations: [],

            // Flow DRINK
            drinkStep: 0,
            drinkBuveurs: [],
            drinkSelections: {},
            drinkCurrentIndex: 0,
            drinkPayeur: null,
            drinkCategorie: null,  // Catégorie sélectionnée

            // Flow SHOTS
            shotsStep: 0,
            shotsTypeBoisson: null,
            shotsPayeur: null,

            // Édition
            editingCommande: null,

            // Stats
            stats: [],
            statsLoading: false,

            // Retrait présent
            personneARetirer: null,

            // UI
            showModalAjouter: false,
            showModalNouvellePersonne: false,
            showModalDrink: false,
            showModalShots: false,
            showModalEdit: false,
            showModalConfirmDelete: false,
            showModalRetirerPresent: false,
            nouveauPrenom: ''
        };
    },

    computed: {
        /**
         * Liste des personnes qui ne sont pas encore présentes
         */
        personnesNonPresentes() {
            const presentsIds = this.presents.map(p => p.id);
            return this.personnes.filter(p => !presentsIds.includes(p.id));
        },

        /**
         * Boissons de type 'drink' uniquement
         */
        drinkBoissons() {
            return this.boissons.filter(b => b.type === 'drink');
        },

        /**
         * Boissons de type 'metre' uniquement
         */
        metreBoissons() {
            return this.boissons.filter(b => b.type === 'metre');
        }
    },

    methods: {
        // =====================================================================
        // CHARGEMENT DES DONNÉES
        // =====================================================================

        /**
         * Charge la liste des présents depuis l'API
         */
        async loadPresents() {
            try {
                const response = await fetch('/api/presence/actuelles');
                const data = await response.json();
                this.presents = data;
            } catch (error) {
                console.error('Erreur chargement présents:', error);
                this.showToast('Erreur de chargement des présents', 'danger');
            }
        },

        /**
         * Charge la liste de toutes les personnes
         */
        async loadPersonnes() {
            try {
                const response = await fetch('/api/personnes');
                this.personnes = await response.json();
            } catch (error) {
                console.error('Erreur chargement personnes:', error);
                this.showToast('Erreur de chargement des personnes', 'danger');
            }
        },

        /**
         * Charge la liste des boissons
         */
        async loadBoissons() {
            try {
                const response = await fetch('/api/boissons');
                this.boissons = await response.json();
            } catch (error) {
                console.error('Erreur chargement boissons:', error);
                this.showToast('Erreur de chargement des boissons', 'danger');
            }
        },

        /**
         * Charge l'historique des consommations
         */
        async loadConsommations() {
            try {
                const response = await fetch('/api/consommations');
                this.consommations = await response.json();
            } catch (error) {
                console.error('Erreur chargement consommations:', error);
                this.showToast('Erreur de chargement de l\'historique', 'danger');
            }
        },

        // =====================================================================
        // NAVIGATION
        // =====================================================================

        /**
         * Change de vue et charge les données si nécessaire
         */
        changeView(view) {
            this.currentView = view;
            if (view === 'logs') {
                this.loadConsommations();
            } else if (view === 'stats') {
                this.loadStats();
            }
        },

        // =====================================================================
        // PRÉSENCES
        // =====================================================================

        /**
         * Marque une personne comme présente
         */
        async marquerPresent(idPersonne) {
            try {
                const response = await fetch('/api/presence/arrivee', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id_personne: idPersonne })
                });
                const data = await response.json();

                if (data.success) {
                    this.showToast(data.message, 'success');
                    this.showModalAjouter = false;
                    await this.loadPresents();
                } else {
                    this.showToast(data.error, 'danger');
                }
            } catch (error) {
                console.error('Erreur marquage présent:', error);
                this.showToast('Erreur réseau', 'danger');
            }
        },

        /**
         * Crée une nouvelle personne et la marque présente
         */
        async creerNouvellePersonne() {
            if (!this.nouveauPrenom.trim()) return;

            try {
                // Créer la personne
                const response1 = await fetch('/api/personnes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ prenom: this.nouveauPrenom.trim() })
                });
                const personne = await response1.json();

                if (!personne.id) {
                    this.showToast(personne.error || 'Erreur création personne', 'danger');
                    return;
                }

                // Marquer présent
                const response2 = await fetch('/api/presence/arrivee', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id_personne: personne.id })
                });
                const data = await response2.json();

                this.showToast(`${this.nouveauPrenom} ajouté et présent !`, 'success');
                this.nouveauPrenom = '';
                this.showModalNouvellePersonne = false;
                await this.loadPersonnes();
                await this.loadPresents();

            } catch (error) {
                console.error('Erreur création personne:', error);
                this.showToast('Erreur réseau', 'danger');
            }
        },

        /**
         * Ouvre le modal de confirmation pour retirer un présent
         */
        confirmerRetirerPresent(personne) {
            this.personneARetirer = personne;
            this.showModalRetirerPresent = true;
        },

        /**
         * Retire une personne des présents (supprime sa session)
         */
        async retirerPresent() {
            if (!this.personneARetirer) return;

            try {
                const response = await fetch(`/api/presence/${this.personneARetirer.id}`, {
                    method: 'DELETE'
                });
                const data = await response.json();

                if (data.success) {
                    let msg = data.message;
                    if (data.nb_consos_supprimees > 0) {
                        msg += ` (${data.nb_consos_supprimees} conso(s) supprimée(s))`;
                    }
                    this.showToast(msg, 'success');
                    this.showModalRetirerPresent = false;
                    this.personneARetirer = null;
                    await this.loadPresents();
                } else {
                    this.showToast(data.error, 'danger');
                }
            } catch (error) {
                console.error('Erreur retrait présent:', error);
                this.showToast('Erreur réseau', 'danger');
            }
        },

        // =====================================================================
        // FLOW DRINK
        // =====================================================================

        /**
         * Ouvre le flow DRINK
         */
        openDrinkFlow() {
            this.drinkStep = 1;
            this.drinkBuveurs = [];
            this.drinkSelections = {};
            this.drinkCurrentIndex = 0;
            this.drinkPayeur = null;
            this.drinkCategorie = null;
            this.showModalDrink = true;
        },

        /**
         * Ferme le flow DRINK
         */
        closeDrinkFlow() {
            this.showModalDrink = false;
            this.drinkStep = 0;
        },

        /**
         * Retourne le nom du buveur courant
         */
        getCurrentBuveurName() {
            const id = this.drinkBuveurs[this.drinkCurrentIndex];
            return this.getPersonneById(id)?.prenom || '';
        },

        /**
         * Trouve une personne par son ID
         */
        getPersonneById(id) {
            return this.presents.find(p => p.id === id) ||
                   this.personnes.find(p => p.id === id);
        },

        /**
         * Trouve une boisson par son ID
         */
        getBoissonById(id) {
            return this.boissons.find(b => b.id === id);
        },

        /**
         * Retourne le nom du mètre sélectionné (pour le template)
         */
        getSelectedMetreName() {
            const boisson = this.getBoissonById(this.shotsTypeBoisson);
            return boisson ? boisson.nom : '';
        },

        /**
         * Retourne les boissons d'une catégorie (gère biere_demi/biere_pinte)
         */
        getBoissonsByCategorie(categorie) {
            if (categorie === 'biere_demi') {
                return this.boissons.filter(b => b.categorie === 'biere' && b.nom.includes('(demi)'));
            }
            if (categorie === 'biere_pinte') {
                return this.boissons.filter(b => b.categorie === 'biere' && b.nom.includes('(pinte)'));
            }
            return this.boissons.filter(b => b.categorie === categorie && b.type === 'drink');
        },

        /**
         * Retourne le label d'une catégorie
         */
        getCategorieLabel(categorie) {
            const labels = {
                'biere': 'Bières',
                'biere_demi': 'Bières Demi',
                'biere_pinte': 'Bières Pinte',
                'cocktail': 'Cocktails',
                'cocktail_signature': 'Signatures',
                'shot': 'Shots'
            };
            return labels[categorie] || categorie;
        },

        /**
         * Retourne les bières filtrées par format (demi/pinte)
         */
        getBieresByFormat(format) {
            return this.boissons.filter(b => b.categorie === 'biere' && b.nom.includes(format));
        },

        /**
         * Sélectionne une catégorie
         */
        selectCategorie(categorie) {
            this.drinkCategorie = categorie;
            this.drinkStep = 2.5;
        },

        /**
         * Sélectionne une boisson pour le buveur courant
         */
        selectBoisson(idBoisson) {
            const idBuveur = this.drinkBuveurs[this.drinkCurrentIndex];
            this.drinkSelections[idBuveur] = idBoisson;

            this.drinkCurrentIndex++;
            this.drinkCategorie = null;

            // Si tous les buveurs ont choisi, passer à l'étape 3 (payeur)
            if (this.drinkCurrentIndex >= this.drinkBuveurs.length) {
                this.drinkStep = 3;
            } else {
                // Sinon, revenir à l'étape 2 (catégories) pour le buveur suivant
                this.drinkStep = 2;
            }
        },

        /**
         * Applique la même boisson à tous les buveurs restants
         */
        drinkPareilPourTous() {
            const dernierIdBuveur = this.drinkBuveurs[this.drinkCurrentIndex - 1];
            const derniereBoisson = this.drinkSelections[dernierIdBuveur];

            // Appliquer à tous les restants
            for (let i = this.drinkCurrentIndex; i < this.drinkBuveurs.length; i++) {
                this.drinkSelections[this.drinkBuveurs[i]] = derniereBoisson;
            }

            // Passer directement à l'étape 3
            this.drinkStep = 3;
        },

        /**
         * Retourne au buveur précédent ou à l'étape 1
         */
        drinkRetourBuveur() {
            if (this.drinkCurrentIndex > 0) {
                this.drinkCurrentIndex--;
                // Supprimer la sélection du buveur actuel
                const idBuveur = this.drinkBuveurs[this.drinkCurrentIndex];
                delete this.drinkSelections[idBuveur];
                // Revenir à la sélection de catégorie pour ce buveur
                this.drinkStep = 2;
            } else {
                // Retour à l'étape 1
                this.drinkStep = 1;
            }
        },

        /**
         * Retourne de l'étape payeur à l'étape catégories
         */
        drinkRetourPayeur() {
            // Revenir au dernier buveur, étape catégorie
            this.drinkCurrentIndex = this.drinkBuveurs.length - 1;
            const idBuveur = this.drinkBuveurs[this.drinkCurrentIndex];
            delete this.drinkSelections[idBuveur];
            this.drinkStep = 2;
        },

        /**
         * Valide et envoie la commande DRINK
         */
        async validerDrink() {
            const payload = {
                consommations: [],
                id_payeur: this.drinkPayeur,
                est_metre: false
            };

            // Construire le tableau de consommations
            for (const [idBuveur, idBoisson] of Object.entries(this.drinkSelections)) {
                payload.consommations.push({
                    id_buveur: parseInt(idBuveur),
                    id_boisson: idBoisson
                });
            }

            try {
                const response = await fetch('/api/consommation', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await response.json();

                if (data.success) {
                    this.showToast(`${payload.consommations.length} boisson(s) ajoutée(s) !`, 'success');
                    this.closeDrinkFlow();
                } else {
                    this.showToast(data.error, 'danger');
                }
            } catch (error) {
                console.error('Erreur validation drink:', error);
                this.showToast('Erreur réseau', 'danger');
            }
        },

        // =====================================================================
        // FLOW SHOTS
        // =====================================================================

        /**
         * Ouvre le flow SHOTS
         */
        openShotsFlow() {
            this.shotsStep = 1;
            this.shotsTypeBoisson = null;
            this.shotsPayeur = null;
            this.showModalShots = true;
        },

        /**
         * Ferme le flow SHOTS
         */
        closeShotsFlow() {
            this.showModalShots = false;
            this.shotsStep = 0;
        },

        /**
         * Sélectionne le type de mètre
         */
        selectMetreType(idBoisson) {
            this.shotsTypeBoisson = idBoisson;
            this.shotsStep = 2;
        },

        /**
         * Valide et envoie la commande SHOTS
         */
        async validerShots() {
            const payload = {
                consommations: [{
                    id_buveur: null,
                    id_boisson: this.shotsTypeBoisson
                }],
                id_payeur: this.shotsPayeur,
                est_metre: true
            };

            try {
                const response = await fetch('/api/consommation', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await response.json();

                if (data.success) {
                    this.showToast('Mètre de shots ajouté !', 'success');
                    this.closeShotsFlow();
                } else {
                    this.showToast(data.error, 'danger');
                }
            } catch (error) {
                console.error('Erreur validation shots:', error);
                this.showToast('Erreur réseau', 'danger');
            }
        },

        // =====================================================================
        // ÉDITION
        // =====================================================================

        /**
         * Ouvre le modal d'édition pour une commande
         */
        openEditModal(commande) {
            // Cloner la commande pour édition
            this.editingCommande = JSON.parse(JSON.stringify(commande));

            // Ajouter les champs _edit pour le v-model
            this.editingCommande.lignes.forEach(ligne => {
                ligne.id_buveur_edit = ligne.id_buveur;
                ligne.id_boisson_edit = ligne.id_boisson;
            });

            // Payeur commun (prendre celui de la première ligne)
            this.editingCommande.id_payeur_edit = this.editingCommande.lignes[0].id_payeur;

            this.showModalEdit = true;
        },

        /**
         * Sauvegarde les modifications d'une commande
         */
        async sauvegarderEdition() {
            try {
                // Mettre à jour chaque ligne
                for (const ligne of this.editingCommande.lignes) {
                    await fetch(`/api/consommation/${ligne.id}`, {
                        method: 'PATCH',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            id_buveur: ligne.id_buveur_edit,
                            id_boisson: ligne.id_boisson_edit,
                            id_payeur: this.editingCommande.id_payeur_edit
                        })
                    });
                }

                this.showToast('Modifications sauvegardées', 'success');
                this.showModalEdit = false;
                await this.loadConsommations();

            } catch (error) {
                console.error('Erreur sauvegarde édition:', error);
                this.showToast('Erreur de sauvegarde', 'danger');
            }
        },

        // =====================================================================
        // SUPPRESSION
        // =====================================================================

        /**
         * Confirme et supprime la dernière commande
         */
        async confirmerSuppression() {
            try {
                const response = await fetch('/api/consommation/derniere', {
                    method: 'DELETE'
                });
                const data = await response.json();

                if (data.success) {
                    this.showToast(`${data.nb_supprimees} ligne(s) supprimée(s)`, 'success');
                    this.showModalConfirmDelete = false;
                    await this.loadConsommations();
                } else {
                    this.showToast(data.error, 'danger');
                }
            } catch (error) {
                console.error('Erreur suppression:', error);
                this.showToast('Erreur de suppression', 'danger');
            }
        },

        // =====================================================================
        // STATISTIQUES
        // =====================================================================

        /**
         * Charge les statistiques de toutes les personnes
         */
        async loadStats() {
            this.statsLoading = true;
            try {
                const response = await fetch('/api/stats/all');
                this.stats = await response.json();
            } catch (error) {
                console.error('Erreur chargement stats:', error);
                this.showToast('Erreur de chargement des statistiques', 'danger');
            } finally {
                this.statsLoading = false;
            }
        },

        /**
         * Formate une date ISO en format lisible (JJ/MM/AAAA)
         */
        formatDate(isoString) {
            if (!isoString) return 'Jamais';
            const date = new Date(isoString);
            return date.toLocaleDateString('fr-FR', {
                day: '2-digit',
                month: '2-digit',
                year: 'numeric'
            });
        },

        // =====================================================================
        // UTILITAIRES
        // =====================================================================

        /**
         * Formate un timestamp en heure locale
         */
        formatTime(timestamp) {
            if (!timestamp) return '';
            const date = new Date(timestamp);
            return date.toLocaleTimeString('fr-FR', {
                hour: '2-digit',
                minute: '2-digit'
            });
        },

        /**
         * Affiche un toast Bootstrap
         */
        showToast(message, type = 'success') {
            const toastContainer = document.querySelector('.toast-container');
            const toastEl = document.createElement('div');
            toastEl.className = `toast align-items-center text-bg-${type} border-0`;
            toastEl.setAttribute('role', 'alert');
            toastEl.innerHTML = `
                <div class="d-flex">
                    <div class="toast-body">
                        <i class="bi bi-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto"
                            data-bs-dismiss="toast"></button>
                </div>
            `;
            toastContainer.appendChild(toastEl);
            const toast = new bootstrap.Toast(toastEl, { delay: 3000 });
            toast.show();

            // Supprimer après disparition
            toastEl.addEventListener('hidden.bs.toast', () => {
                toastEl.remove();
            });
        }
    },

    /**
     * Hook mounted - Chargement initial des données
     */
    mounted() {
        this.loadPresents();
        this.loadPersonnes();
        this.loadBoissons();
    }
}).mount('#app');
