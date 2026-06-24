import sqlite3
import bcrypt
import os
from .UtilisateurDAOInterface import UtilisateurDAOInterface
from .Utilisateur import Utilisateur

class UtilisateurDAO(UtilisateurDAOInterface):

    def __init__(self):
        self.databasename = 'mnemosyne.db'

        db_path = os.path.abspath(self.databasename)
        print(f"DB PATH: {db_path}")
        print(f"DB EXISTS: {os.path.exists(db_path)}")

    def _generatePwdHash(self, password):

        return bcrypt.hashpw(str(password).encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def getDbConnection(self):
        conn = sqlite3.connect(self.databasename)
        conn.row_factory = sqlite3.Row
        return conn

    def verifyUser(self, username, password):

        conn = self.getDbConnection()
        try :
            user = conn.execute("SELECT * FROM utilisateur WHERE username = ? ", (str(username),)).fetchone()
            if user :

                try:
                    mot_de_passe_ok = bcrypt.checkpw(str(password).encode('utf-8'),
                                                     str(user["password"]).encode('utf-8'))
                except (ValueError, TypeError):
                    mot_de_passe_ok = False

                if mot_de_passe_ok:
                    return Utilisateur(dict(user))

            return None

        finally :
            conn.close()

    def userExists(self, username):

        conn = self.getDbConnection()
        try:
            cursor = conn.execute("SELECT 1 FROM utilisateur WHERE username = ? LIMIT 1", (str(username),))
            exists = cursor.fetchone() is not None
            print(f"USER EXISTS CHECK: {username} -> {exists}")
            return exists
        except Exception as e:
            print(f"Erreur userExists: {e}")
            return False
        finally:
            conn.close()

    def createUser(self, username, password, role='admin'):

        print(f"=== CREATE USER START ===")
        print(f"Username: {username}")
        print(f"Role: {role}")

        if self.userExists(username):
            print(f"❌ Username {username} existe déjà")
            return {'exists': True, 'error': 'Le nom d\'utilisateur existe déjà'}

        conn = self.getDbConnection()
        password_hashed = self._generatePwdHash(password)

        try :
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO utilisateur (username, password, role, created_at)
                VALUES (?, ?, ?, datetime('now'))
            """, (str(username), str(password_hashed), str(role)))
            conn.commit()
            print(f"✅ Utilisateur {username} inséré en base")

            created_user = self.verifyUser(username, password)
            if created_user:
                print(f"✅ Utilisateur {username} vérifié et créé")
                return {'success': True, 'user': created_user}
            else:
                print(f"❌ Erreur vérification après création")
                return {'success': False, 'error': 'Erreur lors de la vérification après création'}

        except sqlite3.IntegrityError as e:
            print(f"❌ Erreur intégrité SQLite: {e}")
            if 'UNIQUE' in str(e):
                return {'exists': True, 'error': 'Le nom d\'utilisateur existe déjà'}
            else:
                return {'success': False, 'error': f'Erreur contrainte: {str(e)}'}
        except Exception as e:
            print(f"❌ Erreur création utilisateur: {e}")
            return {'success': False, 'error': f'Erreur technique: {str(e)}'}
        finally :
            conn.close()
            print(f"=== CREATE USER END ===")

    def createUserWithRole(self, username, password, role='admin'):

        return self.createUser(username, password, role)

    def getAllUsers(self):

        conn = self.getDbConnection()
        try:
            cursor = conn.execute("""
                SELECT id, username, role, created_at
                FROM utilisateur
                ORDER BY created_at DESC
            """)
            users = []
            for row in cursor.fetchall():
                user_dict = dict(row)
                users.append(user_dict)
            return users
        except Exception as e:
            print(f"Erreur getAllUsers: {e}")
            return []
        finally:
            conn.close()

    def deleteUser(self, user_id):

        conn = self.getDbConnection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM utilisateur WHERE id = ?", (user_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Erreur deleteUser: {e}")
            return False
        finally:
            conn.close()
