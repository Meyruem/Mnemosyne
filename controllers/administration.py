from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from functools import wraps
from service.AdminService import AdminService

administration_bp = Blueprint('administration', __name__)
admin_service = AdminService()

def admin_requis(fonction):

    @wraps(fonction)
    def fonction_decoree(*args, **kwargs):
        if not session.get('est_admin'):
            flash('Accès refusé : vous devez être administrateur.', 'error')
            return redirect(url_for('administration.login'))
        return fonction(*args, **kwargs)
    return fonction_decoree

@administration_bp.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        print(f"=== TENTATIVE CONNEXION ===")
        print(f"Username: {username}")
        print(f"Password: {'*' * len(password) if password else 'empty'}")

        if not username or not password:
            flash('Veuillez remplir tous les champs.', 'error')
            return render_template('login.html')

        try:
            user = admin_service.dao.verifyUser(username, password)

            if user:

                role = getattr(user, 'role', 'admin')
                is_admin = role.lower() in ['admin', 'administrateur']

                session['est_admin'] = is_admin
                session['nom_utilisateur'] = username
                session['role'] = role
                session.permanent = True

                print(f"✅ Connexion réussie: {username}, role: {role}, admin: {is_admin}")
                flash(f'Connexion réussie ! Bienvenue {username}.', 'success')
                return redirect(url_for('administration.dashboard'))
            else:

                print(f"❌ Échec connexion pour {username}")
                flash('Mot de passe incorrect.', 'error')

        except Exception as e:
            print(f"❌ Erreur lors de la connexion: {e}")
            flash('Identifiant incorrect.', 'error')

    return render_template('login.html')

@administration_bp.route('/logout')
def logout():

    session.clear()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('index'))

@administration_bp.route('/dashboard')
@admin_requis
def dashboard():

    stats = admin_service.get_stats_dashboard()
    users = admin_service.getAllUsers()
    scenarios = admin_service.get_liste_scenarii()
    return render_template('admin.html', stats=stats, users=users, scenarios=scenarios)

@administration_bp.route('/synchroniser', methods=['POST'])
@admin_requis
def synchroniser():

    try:

        print("=== DIAGNOSTIC SYNCHRONISATION ===")
        print(f"admin_service.__class__: {admin_service.__class__}")
        print(f"admin_service.__class__.__module__: {admin_service.__class__.__module__}")
        print(f"hasattr(admin_service, 'synchroniser_avec_scodoc'): {hasattr(admin_service, 'synchroniser_avec_scodoc')}")

        resultat = admin_service.synchroniser_avec_scodoc()
        print(f"Résultat synchronisation: {resultat}")

        if resultat.get('success'):
            flash(resultat.get('message', 'Synchronisation terminée avec succès !'), 'success')
        else:
            flash(resultat.get('message', 'Erreur lors de la synchronisation'), 'error')
    except Exception as e:
        print(f"Exception synchronisation: {e}")
        flash(f'Erreur lors de la synchronisation: {str(e)}', 'error')

    return redirect(url_for('administration.dashboard'))

@administration_bp.route('/scenarios/ajouter', methods=['POST'])
@admin_requis
def ajouter_scenario():

    formation = request.form.get('formation')
    annee = request.form.get('annee')
    niveau_source = request.form.get('niveau_source')
    destination = request.form.get('destination')
    decision = request.form.get('decision')

    result = admin_service.ajouter_scenario(
        formation=formation,
        annee=annee,
        niveau_source=niveau_source,
        destination=destination,
        decision=decision,
    )

    if result.get('success'):
        flash('Scénario ajouté ✅', 'success')
    else:
        for err in result.get('errors', ['Erreur lors de la création du scénario']):
            flash(err, 'error')

    return redirect(url_for('administration.dashboard'))

@administration_bp.route('/scenarios/<int:scenario_id>/supprimer', methods=['POST'])
@admin_requis
def supprimer_scenario(scenario_id):

    result = admin_service.supprimer_scenario_persisted(scenario_id)
    if result.get('success'):
        flash('Scénario supprimé ✅', 'success')
    else:
        flash(result.get('error', 'Erreur lors de la suppression du scénario'), 'error')
    return redirect(url_for('administration.dashboard'))

@administration_bp.route('/users/ajouter', methods=['POST'])
@admin_requis
def add_user():

    username = (request.form.get('username') or '').strip()
    password = request.form.get('password') or ''
    role = request.form.get('role') or 'admin'

    result = admin_service.addUser(username, password, role)
    if result.get('success'):
        flash(result.get('message', 'Utilisateur ajouté ✅'), 'success')
    else:
        flash(result.get('error', 'Erreur lors de la création de l\'utilisateur'), 'error')

    return redirect(url_for('administration.dashboard'))

@administration_bp.route('/users/<int:user_id>/supprimer', methods=['POST'])
@admin_requis
def delete_user(user_id):

    result = admin_service.deleteUser(user_id)
    if result.get('success'):
        flash(result.get('message', 'Utilisateur supprimé ✅'), 'success')
    else:
        flash(result.get('error', 'Erreur lors de la suppression'), 'error')
    return redirect(url_for('administration.dashboard'))

@administration_bp.route('/logs')
@admin_requis
def logs():

    logs = admin_service.get_logs_synchro()
    return render_template('administration/logs.html', logs=logs)
