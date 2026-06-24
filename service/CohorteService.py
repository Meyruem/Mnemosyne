import sqlite3
from model.FormationDAO import FormationDAO
from model.SemestreInstanceDAO import SemestreInstanceDAO
from model.ParcoursDAO import ParcoursDAO

class CohorteService:

    def __init__(self):
        self.databasename = 'mnemosyne.db'
        self.formation_dao = FormationDAO()
        self.semestre_dao = SemestreInstanceDAO()
        self.parcours_dao = ParcoursDAO()

    def getDbConnection(self):
        conn = sqlite3.connect(self.databasename)
        conn.row_factory = sqlite3.Row
        return conn

    def get_liste_formations(self):

        formations = self.formation_dao.findAll()

        resultat = []
        for formation in formations:
            resultat.append({
                'id': formation.id_formation,
                'acronyme': formation.acronyme,
                'titre': formation.titre
            })

        return resultat

    def get_liste_annees(self):

        conn = self.getDbConnection()
        try:
            cursor = conn.execute(
                'SELECT DISTINCT annee_scolaire FROM SEMESTRE_INSTANCE ORDER BY annee_scolaire'
            )
            annees = [row['annee_scolaire'] for row in cursor.fetchall()]
            return annees
        finally:
            conn.close()

    def get_donnees_cohorte(self, annee, formation_acronyme):

        conn = self.getDbConnection()
        try:

            cursor = conn.execute(
                'SELECT id_formation FROM FORMATION WHERE acronyme = ?',
                (formation_acronyme,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            id_formation = row['id_formation']

            query_semestres = """
                SELECT id_formsemestre
                FROM SEMESTRE_INSTANCE
                WHERE id_formation = ?
                AND annee_scolaire = ?
                ORDER BY numero_semestre
                LIMIT 1
            """
            cursor = conn.execute(query_semestres, (id_formation, annee))
            row = cursor.fetchone()

            if not row:
                return None

            premier_semestre = row['id_formsemestre']

            query_etudiants = """
                SELECT DISTINCT id_etudiant
                FROM PARCOURS
                WHERE id_formsemestre = ?
            """
            cursor = conn.execute(query_etudiants, (premier_semestre,))
            etudiants_cohorte = [row['id_etudiant'] for row in cursor.fetchall()]

            stats = {
                'ADM': 0,
                'PASD': 0,
                'RED': 0,
                'NAR': 0,
                'ADJ': 0,
                'DEM': 0,
                'total': len(etudiants_cohorte)
            }

            for etudiant_id in etudiants_cohorte:
                query_decision = """
                    SELECT decision_annee
                    FROM PARCOURS
                    WHERE id_etudiant = ?
                    AND id_formsemestre = ?
                    LIMIT 1
                """

                cursor = conn.execute(query_decision, [etudiant_id, premier_semestre])
                row = cursor.fetchone()

                if row and row['decision_annee']:
                    decision = row['decision_annee']
                    if decision in stats:
                        stats[decision] += 1

            nodes = [
                f"BUT1 {formation_acronyme}",
                f"BUT2 {formation_acronyme}",
                "Redoublants",
                "Abandons"
            ]

            links = [
                {
                    'source': f"BUT1 {formation_acronyme}",
                    'target': f"BUT2 {formation_acronyme}",
                    'value': stats['ADM'] + stats['PASD'] + stats['ADJ']
                },
                {
                    'source': f"BUT1 {formation_acronyme}",
                    'target': "Redoublants",
                    'value': stats['RED']
                },
                {
                    'source': f"BUT1 {formation_acronyme}",
                    'target': "Abandons",
                    'value': stats['NAR'] + stats['DEM']
                }
            ]

            links = [link for link in links if link['value'] > 0]

            return {
                'annee': annee,
                'formation': formation_acronyme,
                'titre': f"Cohorte BUT1 {formation_acronyme} {annee}/{annee+1}",
                'nodes': nodes,
                'links': links,
                'stats': stats
            }

        finally:
            conn.close()

    def get_api_cohorte(self, annee, formation_acronyme):

        donnees = self.get_donnees_cohorte(annee, formation_acronyme)

        if not donnees:
            return {
                'error': 'Aucune donnée trouvée',
                'annee': annee,
                'formation': formation_acronyme
            }

        return {
            'nodes': donnees['nodes'],
            'links': donnees['links'],
            'stats': donnees['stats'],
            'annee': donnees['annee'],
            'formation': donnees['formation']
        }

    def get_donnees_cohorte_filtrees(self, annee, formation_acronyme, filtre):

        donnees = self.get_donnees_cohorte(annee, formation_acronyme)

        if donnees:
            donnees['titre'] = f"Cohorte BUT1 {formation_acronyme} {annee}/{annee+1} - Filtre: {filtre}"
            donnees['filtre'] = filtre

        return donnees

    def get_donnees_iut_complet(self, annee):

        formations = self.get_liste_formations()

        tous_les_liens = []
        stats_globales = {
            'total': 0,
            'ADM': 0,
            'RED': 0,
            'NAR': 0
        }

        for formation in formations:
            donnees = self.get_donnees_cohorte(annee, formation['acronyme'])
            if donnees:
                tous_les_liens.extend(donnees['links'])
                for key in stats_globales:
                    if key in donnees['stats']:
                        stats_globales[key] += donnees['stats'][key]

        return {
            'annee': annee,
            'titre': f"Ensemble de l'IUT - Année {annee}/{annee+1}",
            'links': tous_les_liens,
            'stats': stats_globales
        }

    def get_details_etudiant(self, etudiant_id):

        parcours_list = self.parcours_dao.findByEtudiant(etudiant_id)

        if not parcours_list:
            return None

        conn = self.getDbConnection()
        try:
            parcours_details = []

            for parcours in parcours_list:
                query = """
                    SELECT s.annee_scolaire, s.numero_semestre, f.acronyme
                    FROM SEMESTRE_INSTANCE s
                    JOIN FORMATION f ON s.id_formation = f.id_formation
                    WHERE s.id_formsemestre = ?
                """
                cursor = conn.execute(query, (parcours.id_formsemestre,))
                row = cursor.fetchone()

                if row:
                    parcours_details.append({
                        'annee': row['annee_scolaire'],
                        'formation': row['acronyme'],
                        'semestre': f"BUT{row['numero_semestre']}",
                        'decision_annee': parcours.decision_annee,
                        'decision_semestre': parcours.decision_semestre,
                        'etat': parcours.etat_inscription
                    })

            return {
                'id': etudiant_id,
                'parcours': sorted(parcours_details, key=lambda x: (x['annee'], x['semestre']))
            }

        finally:
            conn.close()
