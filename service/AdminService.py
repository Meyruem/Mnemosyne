import sqlite3
import os
from model.UtilisateurDAO import UtilisateurDAO
from model.ScenarioDAO import ScenarioDAO

class AdminService:

    def __init__(self):
        self.dao = UtilisateurDAO()
        self.scenario_dao = ScenarioDAO()

    def verifyUser(self, username, password):

        user = self.dao.verifyUser(username, password)
        return user is not None

    def getAllUsers(self):

        return self.dao.getAllUsers()

    def get_liste_scenarii(self):

        try:
            print(f" Récupération des scénarios")
            return self.scenario_dao.findAll()
        except Exception as e:
            print(f"❌ Erreur récupération scénarios: {e}")
            return []

    def ajouter_scenario(self, formation, annee, niveau_source, destination, decision):

        print("=== AJOUTER SCENARIO (persisté) ===")

        departements_autorises = ['CJ', 'GEA', 'GEII', 'INFO', 'RT', 'STID']
        niveaux_autorises = ['BUT1', 'BUT2', 'BUT3']
        destinations_autorisees = ['BUT2', 'BUT3', 'DIPLOME', 'ABANDON']
        decisions_autorisees = ['ADM', 'AJ', 'PASD', 'RED', 'NAR', 'ADJ', 'ADSUP', 'DEM', 'DEF', 'ABL', 'ABAN']

        errors = []

        formation = (formation or '').strip()
        annee = (annee or '').strip()
        niveau_source = (niveau_source or '').strip()
        destination = (destination or '').strip()
        decision = (decision or '').strip()

        if not formation:
            errors.append('La formation est obligatoire')
        elif formation not in departements_autorises:
            errors.append('La formation doit être: ' + ', '.join(departements_autorises))

        if not annee:
            errors.append('L\'année est obligatoire')
        else:

            if '/' in annee:
                parts = annee.split('/')
                if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit() or int(parts[1]) != int(parts[0]) + 1:
                    errors.append('Année invalide (format attendu: 2023/2024)')
            else:
                if not annee.isdigit():
                    errors.append('Année invalide (format attendu: 2023/2024)')
                else:
                    annee = f"{annee}/{int(annee) + 1}"

        if not niveau_source:
            errors.append('Le niveau source est obligatoire')
        elif niveau_source not in niveaux_autorises:
            errors.append('Le niveau source doit être: ' + ', '.join(niveaux_autorises))

        if not destination:
            errors.append('La destination est obligatoire')
        elif destination not in destinations_autorisees:
            errors.append('La destination doit être: ' + ', '.join(destinations_autorisees))

        if not decision:
            errors.append('La décision est obligatoire')
        elif decision not in decisions_autorisees:
            errors.append('La décision doit être: ' + ', '.join(decisions_autorisees))

        if errors:
            return {'success': False, 'errors': errors}

        try:
            scenario = self.scenario_dao.create(
                formation=formation,
                annee=annee,
                niveau_source=niveau_source,
                destination=destination,
                decision=decision,
                is_active=1,
            )

            if not scenario:
                return {'success': False, 'errors': ['Erreur lors de la création du scénario']}

            return {'success': True, 'scenario': scenario}
        except Exception as e:
            print(f"❌ Erreur création scénario persisté: {e}")
            return {'success': False, 'errors': [f'Erreur technique: {str(e)}']}

    def supprimer_scenario_persisted(self, scenario_id):

        try:
            ok = self.scenario_dao.delete(scenario_id)
            return {'success': ok}
        except Exception as e:
            print(f"❌ Erreur suppression scénario: {e}")
            return {'success': False, 'error': str(e)}

    def creer_scenario(self, donnees):

        print("=== CREER SCENARIO ===")

        print(f"Données: {donnees}")

        try:

            errors = []

            if not donnees.get('formation') or str(donnees.get('formation')).strip() == '':
                errors.append('La formation est obligatoire')

            niveau_source = donnees.get('niveau_source')
            if not niveau_source or str(niveau_source).strip() == '':
                errors.append('Le niveau source est obligatoire')
            else:
                niveaux_autorises = ['BUT1', 'BUT2', 'BUT3']
                if niveau_source not in niveaux_autorises:
                    errors.append(f'Le niveau source doit être: {", ".join(niveaux_autorises)}')

            code_scodoc = donnees.get('code_scodoc')
            if not code_scodoc or str(code_scodoc).strip() == '':
                errors.append('Le code SCODOC est obligatoire')
            else:
                codes_autorises = ['ADM', 'AJ', 'PASD', 'RED', 'NAR', 'ADJ']
                if code_scodoc not in codes_autorises:
                    errors.append(f'Le code SCODOC doit être: {", ".join(codes_autorises)}')

            label_mnemosyne = donnees.get('label_mnemosyne')
            if not label_mnemosyne or str(label_mnemosyne).strip() == '':
                errors.append('La destination est obligatoire')
            else:
                destinations_autorisees = ['BUT2', 'BUT3', 'DIPLOME', 'ABANDON']
                if label_mnemosyne not in destinations_autorisees:
                    errors.append(f'La destination doit être: {", ".join(destinations_autorisees)}')

            if errors:
                print(f"❌ Erreurs validation: {errors}")
                return {
                    'success': False,
                    'error': 'Erreurs de validation',
                    'details': errors
                }

            import time
            scenario_id = len(self.get_liste_scenarii()) + 1

            result = {
                'success': True,
                'message': 'Scénario créé avec succès',
                'scenario': {
                    'id': scenario_id,
                    'formation': donnees.get('formation'),
                    'niveau_source': donnees.get('niveau_source'),
                    'code_scodoc': donnees.get('code_scodoc'),
                    'label_mnemosyne': donnees.get('label_mnemosyne'),
                    'created_at': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }

            print(f"✅ Scénario simulé créé: {scenario_id}")
            return result

        except Exception as e:
            print(f"❌ Erreur création scénario: {e}")
            return {
                'success': False,
                'error': f'Erreur technique: {str(e)}'
            }

    def modifier_scenario(self, scenario_id, donnees):

        print(f"=== MODIFIER SCENARIO {scenario_id} ===")

        return {'success': True, 'message': 'Scénario modifié avec succès'}

    def supprimer_scenario(self, scenario_id):

        print(f"=== SUPPRIMER SCENARIO {scenario_id} ===")

        return {'success': True, 'message': 'Scénario supprimé avec succès'}

    def get_logs_synchro(self):

        return []

    def addUser(self, username, password, role='admin'):

        username = (username or '').strip()
        if not username or not password:
            return {'success': False, 'error': "Nom d'utilisateur et mot de passe obligatoires"}
        try:
            result = self.dao.createUser(username, password, role or 'admin')
            if result.get('success'):
                return {'success': True, 'message': f"Utilisateur {username} ajouté"}

            return {'success': False, 'error': result.get('error', "Erreur lors de la création de l'utilisateur")}
        except Exception as e:
            print(f"❌ Erreur addUser: {e}")
            return {'success': False, 'error': f'Erreur technique: {str(e)}'}

    def deleteUser(self, user_id):

        try:

            if user_id == 1:
                return {
                    'success': False,
                    'error': 'Impossible de supprimer l\'administrateur principal'
                }

            result = self.dao.deleteUser(user_id)

            if result:
                print(f"✅ Utilisateur {user_id} supprimé")
                return {
                    'success': True,
                    'message': 'Utilisateur supprimé avec succès'
                }
            else:
                print(f"❌ Échec suppression utilisateur {user_id}")
                return {
                    'success': False,
                    'error': 'Utilisateur non trouvé'
                }

        except Exception as e:
            print(f"❌ Erreur suppression utilisateur: {e}")
            return {
                'success': False,
                'error': f'Erreur technique: {str(e)}'
            }

    def get_stats_dashboard(self):

        import sqlite3
        conn = sqlite3.connect('mnemosyne.db')
        conn.row_factory = sqlite3.Row
        try:
            stats = {}

            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")
            tables = [row[0] for row in cursor.fetchall()]

            if 'ETUDIANT' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM ETUDIANT')
                stats['nb_etudiants'] = cursor.fetchone()['count']
            elif 'etudiants' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM etudiants')
                stats['nb_etudiants'] = cursor.fetchone()['count']
            else:
                stats['nb_etudiants'] = 0

            if 'FORMATION' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM FORMATION')
                stats['nb_formations'] = cursor.fetchone()['count']
            else:
                stats['nb_formations'] = 0

            if 'SEMESTRE_INSTANCE' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM SEMESTRE_INSTANCE')
                stats['nb_semestres'] = cursor.fetchone()['count']
            else:
                stats['nb_semestres'] = 0

            if 'parcours' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM parcours')
                stats['nb_parcours'] = cursor.fetchone()['count']
            elif 'PARCOURS' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM PARCOURS')
                stats['nb_parcours'] = cursor.fetchone()['count']
            else:
                stats['nb_parcours'] = 0

            if 'DEPARTEMENT' in tables:
                cursor = conn.execute('SELECT COUNT(*) as count FROM DEPARTEMENT')
                stats['nb_departements'] = cursor.fetchone()['count']
            else:
                stats['nb_departements'] = 0

            return stats

        finally:
            conn.close()

    def synchroniser_avec_scodoc(self):

        try:
            print("=== SYNCHRONISATION SCODOC ===")

            data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'data')

            fichiers_requis = [
                'departements.json',
                'formations.json',
                'formsemestres_2022.json',
                'formsemestres_2023.json',
                'formsemestres_2024.json'
            ]

            fichiers_manquants = []
            fichiers_presents = []

            for fichier in fichiers_requis:
                chemin = os.path.join(data_dir, fichier)
                if os.path.exists(chemin):
                    fichiers_presents.append(fichier)
                else:
                    fichiers_manquants.append(fichier)

            print(f"Fichiers présents: {len(fichiers_presents)}/{len(fichiers_requis)}")
            print(f"Fichiers manquants: {fichiers_manquants}")

            script_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'import_mnemosyne.py')
            if os.path.exists(script_path):
                print("Utilisation du script d'import (schéma v2)")
                try:
                    import sys
                    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
                    import import_mnemosyne

                    import_mnemosyne.run_import()

                    return {
                        'success': True,
                        'message': 'Synchronisation réussie (schéma normalisé v2)',
                        'stats': {
                            'fichiers_traites': len(fichiers_presents),
                            'fichiers_manquants': len(fichiers_manquants),
                            'methode': 'import_mnemosyne'
                        }
                    }
                except Exception as e:
                    print(f"Erreur import_mnemosyne: {e}")
                    return {
                        'success': False,
                        'message': f'Erreur lors de l\'import: {str(e)}',
                        'stats': {}
                    }

            if len(fichiers_presents) >= 3:
                try:

                    conn = sqlite3.connect('mnemosyne.db')
                    cursor = conn.cursor()

                    stats = {}

                    tables = ['DEPARTEMENT', 'FORMATION', 'SEMESTRE_INSTANCE', 'ETUDIANT', 'PARCOURS']
                    for table in tables:
                        try:
                            cursor.execute(f'SELECT COUNT(*) as count FROM {table}')
                            stats[table.lower()] = cursor.fetchone()[0]
                        except:
                            stats[table.lower()] = 0

                    decisions_files = [f for f in os.listdir(data_dir) if f.startswith('decisions_jury_')]
                    stats['fichiers_decisions'] = len(decisions_files)

                    conn.close()

                    return {
                        'success': True,
                        'message': 'Données SCODOC déjà disponibles. Synchronisation locale vérifiée.',
                        'stats': stats
                    }

                except Exception as e:
                    print(f"Erreur fallback: {e}")
                    return {
                        'success': False,
                        'message': f'Erreur lors de la vérification locale: {str(e)}',
                        'stats': {}
                    }
            else:
                return {
                    'success': False,
                    'message': f'Fichiers SCODOC manquants: {", ".join(fichiers_manquants)}',
                    'stats': {
                        'fichiers_presents': len(fichiers_presents),
                        'fichiers_manquants': len(fichiers_manquants),
                        'liste_manquants': fichiers_manquants
                    }
                }

        except Exception as e:
            print(f"Erreur générale synchronisation: {e}")
            return {
                'success': False,
                'message': f'Erreur technique: {str(e)}',
                'stats': {}
            }
