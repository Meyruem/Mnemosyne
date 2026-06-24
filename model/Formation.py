class Formation:

    def __init__(self, dico):
        self.id_formation = dico["id_formation"]
        self.acronyme = dico["acronyme"]
        self.titre = dico["titre"]
        self.id_departement = dico["id_departement"]

        self.annee_but = dico.get("annee_but")
