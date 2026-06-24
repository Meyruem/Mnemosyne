class Scenario:

    def __init__(self, dico):
        self.id = dico.get("id")
        self.formation = dico.get("formation")
        self.annee = dico.get("annee")
        self.niveau_source = dico.get("niveau_source")
        self.destination = dico.get("destination")
        self.decision = dico.get("decision")
        self.is_active = dico.get("is_active", 1)
        self.created_at = dico.get("created_at", "")
