import sqlite3
from .FormationDAOInterface import FormationDAOInterface
from .Formation import Formation

class FormationDAO(FormationDAOInterface):

	def __init__(self):
		self.databasename = 'mnemosyne.db'

	def getDbConnection(self):
		conn = sqlite3.connect(self.databasename)
		conn.row_factory = sqlite3.Row
		return conn

	def findAll(self):
		conn = self.getDbConnection()
		try :
			formations = conn.execute('SELECT * FROM formation').fetchall()
			formations_instances = list()
			for formation in formations:
				formations_instances.append(Formation(dict(formation)))
			return formations_instances
		finally :
			conn.close()

	def findById(self, id_formation):
		conn = self.getDbConnection()
		try :
			formations = conn.execute("SELECT * FROM formation WHERE id_formation = ?", (str(id_formation),)).fetchone()
			if formations :
				return Formation(dict(formations))
			return None
		finally :
			conn.close()

	def findByAcronyme(self, acronyme):
		conn = self.getDbConnection()
		try :
			formations = conn.execute("SELECT * FROM formation WHERE acronyme = ?", (str(acronyme),)).fetchone()
			if formations :
				return Formation(dict(formations))
			return None
		finally :
			conn.close()
