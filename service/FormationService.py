from app.model.FormationDAO import FormationDAO

class FormationService:

    def __init__(self):
        self.dao = FormationDAO()

    def get_all_formations(self):

        return self.dao.findAll()

    def get_formation_by_id(self, id_formation):

        if not id_formation:
            return None
        return self.dao.findById(id_formation)

    def get_formation_by_acronyme(self, acronyme):

        if not acronyme:
            return None

        return self.dao.findByAcronyme(acronyme)

    def get_formations_by_departement(self, id_departement):

        toutes_formations = self.dao.findAll()

        return [f for f in toutes_formations if f.id_departement == id_departement]

    def get_dict_formations(self):

        formations = self.dao.findAll()
        return {f.id_formation: f.titre for f in formations}
