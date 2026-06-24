class Etudiant:

    def __init__(self, dico):
        self.id_etudiant = dico["id_etudiant"]

        self.etudid_scodoc = dico.get("etudid_scodoc")
        self.code_nip = dico["code_nip"]
        self.code_ine = dico["code_ine"]
