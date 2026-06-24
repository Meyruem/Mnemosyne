import sqlite3
from app import app
from app.model import EtudiantDAOInterface
from app.model import Etudiant

class EtudiantDAO(EtudiantDAOInterface):

	def __init__(self):
		self.databasename = app.root_path + '/mnemosyne.db'

	def getDbConnection(self):
		conn = sqlite3.connect(self.databasename)
		conn.row_factory = sqlite3.Row
		return conn

	def findAll(self):
		conn = self.getDbConnection()
		try :
			etudiants = conn.execute('SELECT * FROM etudiant').fetchall()
			etudiants_instances = list()
			for etudiant in etudiants:
				etudiants_instances.append(Etudiant(dict(etudiant)))
			return etudiants_instances
		finally :
			conn.close()

	def findById(self, id_etudiant):
		conn = self.getDbConnection()
		try :
			etudiants = conn.execute("SELECT * FROM etudiant WHERE id_etudiant = ?", (str(id_etudiant),)).fetchone()
			if etudiants :
				return Etudiant(dict(etudiants))
			return None
		finally :
			conn.close()
