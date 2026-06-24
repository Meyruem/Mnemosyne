from app.model.SemestreInstanceDAO import SemestreInstanceDAO
from operator import attrgetter

class SemestreInstanceService:

    def __init__(self):
        self.dao = SemestreInstanceDAO()

    def get_all_semestres(self):

        return self.dao.findAll()

    def get_semestre_by_id(self, id_formsemestre):

        if not id_formsemestre:
            return None
        return self.dao.findById(id_formsemestre)

    def get_semestres_by_formation_et_annee(self, id_formation, annee_scolaire):

        tous_semestres = self.dao.findAll()

        resultats = []

        for s in tous_semestres:

            if s.id_formation == id_formation and str(s.annee_scolaire) == str(annee_scolaire):
                resultats.append(s)

        resultats.sort(key=attrgetter('numero_semestre'))

        return resultats

    def get_annees_disponibles(self):

        semestres = self.dao.findAll()
        annees = set(s.annee_scolaire for s in semestres)
        return sorted(list(annees), reverse=True)

    def get_semestres_pairs(self, id_formation, annee_scolaire):

        semestres = self.get_semestres_by_formation_et_annee(id_formation, annee_scolaire)
        return [s for s in semestres if s.numero_semestre % 2 == 0]
