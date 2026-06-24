from app.model.DepartementDAO import DepartementDAO

class DepartementService:

    def __init__(self):
        self.dao = DepartementDAO()

    def get_all_departements(self):

        return self.dao.findAll()

    def get_departement_by_acronyme(self, acronyme):

        if not acronyme:
            return None
        return self.dao.findByAcronyme(acronyme)

    def get_departement_by_id(self, id_departement):

        return self.dao.findById(id_departement)
