from app.model.ParcoursDAO import ParcoursDAO

class ParcoursService:

    def __init__(self):
        self.dao = ParcoursDAO()

    def get_historique_etudiant(self, id_etudiant):

        if not id_etudiant:
            return []
        return self.dao.findByEtudiant(id_etudiant)

    def get_parcours_semestre(self, id_formsemestre):

        tous = self.dao.findAll()

        return [p for p in tous if str(p.id_formsemestre) == str(id_formsemestre)]

    def get_statistiques_promo(self, id_formsemestre):

        parcours_promo = self.get_parcours_semestre(id_formsemestre)
        stats = {}

        for p in parcours_promo:
            decision = p.decision_annee
            if decision:
                stats[decision] = stats.get(decision, 0) + 1

        return stats

    def get_etudiants_par_decision(self, code_decision):

        return self.dao.findByDecision(code_decision)

    def traduire_decision(self, code):

        traductions = {
            "ADM": "Admis",
            "ADJ": "Admis par Jury",
            "ADC": "Admis par Compensation",
            "RED": "Redoublement",
            "NAR": "Non Admis (Réorientation)",
            "DEF": "Défaillant",
            "AJ":  "Ajourné"
        }
        return traductions.get(code, code)
