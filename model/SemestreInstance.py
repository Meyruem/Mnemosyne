class SemestreInstance:

    def __init__(self, dico):
        self.id_formsemestre = dico["id_formsemestre"]
        self.id_formation = dico["id_formation"]
        self.annee_scolaire = dico["annee_scolaire"]
        self.numero_semestre = dico["numero_semestre"]
        self.date = dico["date"]

        self.modalite = dico.get("modalite")
