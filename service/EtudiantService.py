from app.model.EtudiantDAO import EtudiantDAO

class EtudiantService:

    def __init__(self):
        self.dao = EtudiantDAO()

    def get_all_etudiants(self):

        return self.dao.findAll()

    def get_etudiant_by_id(self, id_etudiant):

        if not id_etudiant:
            return None

        return self.dao.findById(id_etudiant)

    def count_etudiants(self):

        liste = self.dao.findAll()
        return len(liste)

    def get_etudiant_INE(self, id_etudiant):

        etudiant = self.dao.findById(id_etudiant)
        if etudiant:

            return f"INE de l'étudiant: {etudiant.code_ine})"
        return "Étudiant inconnu"
