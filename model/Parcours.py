class Parcours:

    def __init__(self, dico):
        self.id_formsemestre = dico["id_formsemestre"]
        self.id_etudiant = dico["id_etudiant"]
        self.decision_annee = dico["decision_annee"]
        self.etat_inscription = dico["etat_inscription"]
        self.decision_semestre = dico["decision_semestre"]
