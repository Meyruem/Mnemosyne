class Utilisateur:

    def __init__(self, dico):
        self.id_utilisateur = dico["id"]
        self.username = dico["username"]
        self.password = dico["password"]
        self.role = dico.get("role", "admin")
        self.created_at = dico.get("created_at", "")
