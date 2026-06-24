import sqlite3

from .Scenario import Scenario

class ScenarioDAO:

    def __init__(self):
        self.databasename = 'mnemosyne.db'
        self.ensure_table()

    def getDbConnection(self):
        conn = sqlite3.connect(self.databasename)
        conn.row_factory = sqlite3.Row
        return conn

    def ensure_table(self):
        conn = self.getDbConnection()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scenario (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    formation TEXT NOT NULL,
                    annee TEXT NOT NULL,
                    niveau_source TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def findAll(self):
        conn = self.getDbConnection()
        try:
            rows = conn.execute(
                """
                SELECT id, formation, annee, niveau_source, destination, decision, is_active, created_at
                FROM scenario
                ORDER BY created_at DESC
                """
            ).fetchall()
            return [Scenario(dict(r)) for r in rows]
        finally:
            conn.close()

    def findActiveByFormationAndYear(self, formation, annee):
        conn = self.getDbConnection()
        try:
            rows = conn.execute(
                """
                SELECT id, formation, annee, niveau_source, destination, decision, is_active, created_at
                FROM scenario
                WHERE is_active = 1 AND formation = ? AND annee = ?
                ORDER BY created_at DESC
                """ ,
                (str(formation), str(annee))
            ).fetchall()
            return [Scenario(dict(r)) for r in rows]
        finally:
            conn.close()

    def create(self, formation, annee, niveau_source, destination, decision, is_active=1):
        conn = self.getDbConnection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO scenario (formation, annee, niveau_source, destination, decision, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (str(formation), str(annee), str(niveau_source), str(destination), str(decision), int(is_active))
            )
            conn.commit()
            scenario_id = cur.lastrowid
            row = conn.execute(
                """
                SELECT id, formation, annee, niveau_source, destination, decision, is_active, created_at
                FROM scenario
                WHERE id = ?
                """,
                (scenario_id,)
            ).fetchone()
            return Scenario(dict(row)) if row else None
        finally:
            conn.close()

    def delete(self, scenario_id):
        conn = self.getDbConnection()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM scenario WHERE id = ?", (int(scenario_id),))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()
