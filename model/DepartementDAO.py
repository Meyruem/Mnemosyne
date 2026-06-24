import sqlite3
from app import app
from app.model import DepartementDAOInterface
from app.model import Departement

class DepartementDAO(DepartementDAOInterface):

	def __init__(self):
		self.databasename = app.root_path + '/mnemosyne.db'

	def getDbConnection(self):
		conn = sqlite3.connect(self.databasename)
		conn.row_factory = sqlite3.Row
		return conn

	def findAll(self):
		conn = self.getDbConnection()
		try :
			departements = conn.execute('SELECT * FROM departement').fetchall()
			departements_instances = list()
			for departement in departements:
				departements_instances.append(Departement(dict(departement)))
			return departements_instances
		finally :
			conn.close()

	def findById(self, id_departement):
		conn = self.getDbConnection()
		try :
			departement = conn.execute("SELECT * FROM departement WHERE id_departement = ?", (str(id_departement),)).fetchone()
			if departement :
				return Departement(dict(departement))
			return None
		finally :
			conn.close()

	def findByAcronyme(self, acronyme):
		conn = self.getDbConnection()
		try :
			departement = conn.execute("SELECT * FROM departement WHERE acronyme = ?", (str(acronyme),)).fetchone()
			if departement :
				return Departement(dict(departement))
			return None
		finally :
			conn.close()
