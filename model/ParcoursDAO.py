import sqlite3
from .ParcoursDAOInterface import ParcoursDAOInterface
from .Parcours import Parcours

class ParcoursDAO(ParcoursDAOInterface):

	def __init__(self):
		self.databasename = 'mnemosyne.db'

	def getDbConnection(self):
		conn = sqlite3.connect(self.databasename)
		conn.row_factory = sqlite3.Row
		return conn

	def findAll(self):
		conn = self.getDbConnection()
		try :
			parcours = conn.execute('SELECT * FROM parcours').fetchall()
			parcours_instances = list()
			for parcour in parcours:
				parcours_instances.append(Parcours(dict(parcour)))
			return parcours_instances
		finally :
			conn.close()

	def findByEtudiantEtSemestre(self, id_etudiant, id_formsemestre):
		conn = self.getDbConnection()
		try :
			parcours = conn.execute("SELECT * FROM parcours WHERE id_etudiant = ? AND id_formsemestre = ?", (str(id_etudiant), str(id_formsemestre),)).fetchone()
			if parcours :
				return Parcours(dict(parcours))
			return None
		finally :
			conn.close()

	def findByEtudiant(self, id_etudiant):
		conn = self.getDbConnection()
		try :
			parcours = conn.execute("SELECT * FROM parcours WHERE id_etudiant = ?", (str(id_etudiant),))
			parcours_instances = list()
			for parcour in parcours:
				parcours_instances.append(Parcours(dict(parcour)))
			return parcours_instances
		finally :
			conn.close()

	def findByDecision(self, decision_annee):
		conn = self.getDbConnection()
		try :
			parcours = conn.execute("SELECT * FROM parcours WHERE decision_annee = ?", (str(decision_annee),))
			parcours_instances = list()
			for parcour in parcours:
				parcours_instances.append(Parcours(dict(parcour)))
			return parcours_instances
		finally :
			conn.close()
