import sqlite3
from .SemestreInstanceDAOInterface import SemestreInstanceDAOInterface
from .SemestreInstance import SemestreInstance

class SemestreInstanceDAO(SemestreInstanceDAOInterface):

	def __init__(self):
		self.databasename = 'mnemosyne.db'

	def getDbConnection(self):
		conn = sqlite3.connect(self.databasename)
		conn.row_factory = sqlite3.Row
		return conn

	def findAll(self):
		conn = self.getDbConnection()
		try :
			semestres = conn.execute('SELECT * FROM semestre_instance').fetchall()
			semestres_instances = list()
			for semestre in semestres:
				semestres_instances.append(SemestreInstance(dict(semestre)))
			return semestres_instances
		finally :
			conn.close()

	def findById(self, id_formsemestre):
		conn = self.getDbConnection()
		try :
			semestres = conn.execute("SELECT * FROM semestre_instance WHERE id_formsemestre = ?", (str(id_formsemestre),)).fetchone()
			if semestres :
				return SemestreInstance(dict(semestres))
			return None
		finally :
			conn.close()
